"""What happens to messages, payments and the banknote check, decided in code: read-back, dictation,
yes or no, the PIN step, the camera step and stop.

The model only says which task, and who and how much. There is no tool it can call to send or pay:
that happens only after the whole read-back has played and the user's next whole utterance is an
explicit yes. For a payment the microphone is then off while a demo PIN is typed, and the page
reports only "submitted" or "cancelled": the digits never leave it.
See docs/SYSTEM_DESIGN.md sections 3, 7 and 8.
"""

import asyncio
import logging
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from closing import closing_for
from language import Language
from lines import line
from tools.banknote import read_result
from tools.confirm import classify_answer
from tools.messages import MessageStore, is_scam, without_links
from tools.payees import MAX_RUPEES, MIN_RUPEES, PayeeList, whole_amount
from tools.stop import is_stop
from tools.text import normalise

logger = logging.getLogger("agent.flow")

ANSWER_TIMEOUT_S = 30.0
PIN_TIMEOUT_S = 70.0  # a little longer than the page waits, so the page normally answers first
CAMERA_TIMEOUT_S = 35.0
MAX_UNCLEAR = 1  # asked once more, then cancelled
MAX_REREADS = 2

_NUMBER = re.compile(r"\d+(?:,\d+)*(?:\.\d+)?")


@dataclass
class Dictation:
    contact: str


@dataclass
class Confirmation:
    contact: str  # who the reply or the money goes to
    text: str = ""  # a reply
    amount: int | None = None  # a payment
    speech: Any = None  # the read-back being played
    unclear: int = 0
    rereads: int = 0

    @property
    def heard(self) -> bool:
        return self.speech is not None and self.speech.done() and not self.speech.interrupted


@dataclass(eq=False)
class PinEntry:
    payee: str
    amount: int


@dataclass(eq=False)
class CameraCheck:
    pass


Pending = Dictation | Confirmation | PinEntry | CameraCheck
# Steps that a new request or a stray word must not interrupt. Only "stop" ends them from here.
LOCKED = (PinEntry, CameraCheck)

_NOTE_LINES = {"uncertain": "note_unsure", "error": "note_error", "denied": "camera_denied", "cancelled": "cancelled"}


async def _no_pin_screen(_: dict) -> str:
    return "cancelled"


async def _no_camera() -> None:
    return None


class ConversationFlow:
    def __init__(
        self,
        store: MessageStore,
        *,
        say: Callable[[str], Any],
        language: Callable[[], Language],
        push: Callable[[str, dict], Any],
        end: Callable[[], Any],
        payees: PayeeList | None = None,
        set_dictating: Callable[[bool], Any] = lambda _: None,
        set_mic: Callable[[bool], Any] = lambda _: None,
        open_pin: Callable[[dict], Awaitable[str | None]] = _no_pin_screen,
        capture_note: Callable[[], Awaitable[str | None]] = _no_camera,
        resume_idle: Callable[[], Any] = lambda: None,
        timeout_s: float = ANSWER_TIMEOUT_S,
    ) -> None:
        self.store = store
        self.payees = payees or PayeeList.load()
        self._say = say
        self._language = language
        self._push = push
        self._end = end
        self._set_dictating = set_dictating
        self._set_mic = set_mic
        self._open_pin = open_pin
        self._capture_note = capture_note
        self._resume_idle = resume_idle
        self.timeout_s = timeout_s
        self._pending: Pending | None = None  # one at a time
        self._timer: asyncio.TimerHandle | None = None
        self._step_task: asyncio.Task | None = None  # the PIN or camera step
        self.stopped = False
        # True from a send, payment or cancel until the user says something other than yes or no
        self._just_resolved = False

    @property
    def busy(self) -> bool:
        """True while an answer, a dictation, a PIN or a camera picture is being waited for."""
        return self._pending is not None

    @property
    def dictating(self) -> bool:
        return isinstance(self._pending, Dictation)

    @property
    def entering_pin(self) -> bool:
        return isinstance(self._pending, PinEntry)

    @property
    def locked(self) -> bool:
        return isinstance(self._pending, LOCKED)

    def takes(self, text: str) -> bool:
        """True if code, not the model, deals with this turn."""
        return (
            self.stopped
            or self.busy
            or is_stop(text)
            or (self._just_resolved and classify_answer(text) != "unclear")
        )

    # ---- what the model may ask for ------------------------------------------------------------

    def read_latest(self, contact: str) -> str | None:
        """Say the newest message as written. A returned string is for the model to answer from."""
        if self.stopped or self.locked:
            return None
        name = self.store.find(contact)
        if name is None:
            return self._unknown("contact", contact, self.store.names)
        self._set_pending(None)
        message = self.store.latest(name)
        spoken = line("message", self._language(), contact=name, text=without_links(message))
        if is_scam(message):
            spoken = f"{line('scam_warning', self._language())} {spoken}"
        self._show(name)
        self._say(spoken)
        return None

    def start_reply(self, contact: str, text: str = "", heard: str = "") -> str | None:
        """Begin a reply. `text` is used only if it is word for word in `heard`, what the user said."""
        if self.stopped or self.locked:
            return None
        name = self.store.find(contact)
        if name is None:
            return self._unknown("contact", contact, self.store.names)
        words = normalise(text)
        if words and f" {words} " in f" {normalise(heard)} ":
            self._confirm_reply(name, text.strip())
        else:
            self._set_pending(Dictation(name))
            self._show(name)
            self._speak_and_wait(line("ask_reply", self._language(), contact=name))
        return None

    def start_payment(self, payee: str, amount: object, heard: str = "") -> str | None:
        """Begin a practice payment: check who and how much, then read both back."""
        if self.stopped or self.locked:
            return None
        name = self.payees.find(payee)
        if name is None:
            return self._unknown("payee", payee, self.payees.names)
        rupees = whole_amount(amount)
        if rupees is None:
            return (
                f"The amount is missing or not allowed. It must be whole rupees from {MIN_RUPEES} to "
                f"{MAX_RUPEES}. Ask the user how much. Never choose it yourself."
            )
        # If the user's words held a number, the amount has to be one of those numbers.
        numbers = [float(n.replace(",", "")) for n in _NUMBER.findall(heard)]
        if numbers and rupees not in numbers:
            return "That amount is not the one the user said. Ask the user to say the amount again."
        pending = Confirmation(name, amount=rupees)
        self._set_pending(pending)
        self._show_payment(name, rupees, "waiting")
        self._read_back(pending)
        return None

    def identify_note(self) -> str | None:
        """Say that the camera is coming on, then ask the page for one picture and its result."""
        if self.stopped or self.locked:
            return None
        pending = CameraCheck()
        self._set_pending(pending)
        announcement = self._say(line("camera_on", self._language()))

        def open_camera(_: Any) -> None:
            if self._pending is pending:
                self._step_task = asyncio.get_running_loop().create_task(self._camera_step(pending))

        announcement.add_done_callback(open_camera)
        return None

    def finish(self) -> None:
        """The user says they are done: goodbye, then the call ends."""
        if self.stopped or self.locked:
            return
        self._set_pending(None)
        speech = self._say(closing_for(self._language()))
        speech.add_done_callback(lambda _: self.stop())

    # ---- what the user says ----------------------------------------------------------------------

    def handle_turn(self, text: str) -> bool:
        """True if the turn was dealt with here, so the model must not answer it."""
        if not self.takes(text):
            self._just_resolved = False
            return False
        if self.stopped:
            return True
        if is_stop(text):
            self.stop()
            return True
        pending = self._pending
        if isinstance(pending, LOCKED):
            # PIN: the mic is off, so this is left over. Camera: only "stop" counts (handled above).
            return True
        if isinstance(pending, Dictation):
            if not normalise(text):
                return True
            self._confirm_reply(pending.contact, text.strip())
            return True
        if isinstance(pending, Confirmation):
            self._answer(pending, classify_answer(text))
            return True
        # A late or repeated yes or no. The model must not guess what it was for.
        self._say(line("nothing_waiting", self._language()))
        return True

    def stop(self) -> None:
        if self.stopped:
            return
        self.stopped = True
        self._set_pending(None)
        self._end()

    def close(self) -> None:
        """The call is over: no timer or PIN step may speak afterwards."""
        self.stopped = True
        self._set_pending(None)
        if self._step_task is not None:
            self._step_task.cancel()

    # ---- inside ----------------------------------------------------------------------------------

    def _answer(self, pending: Confirmation, answer: str) -> None:
        if answer == "no":
            return self._cancel()
        if not pending.heard:
            # Whatever was said, it was not an answer to the whole read-back: read it again.
            pending.rereads += 1
            if pending.rereads > MAX_REREADS:
                return self._cancel()
            return self._read_back(pending)
        if answer == "yes":
            if pending.amount is not None:
                return self._ask_pin(pending.contact, pending.amount)
            self._set_pending(None)
            self._just_resolved = True
            self.store.send(pending.contact, pending.text)
            self._show(pending.contact, status="sent")
            self._say(line("reply_sent", self._language()))
            return None
        pending.unclear += 1
        if pending.unclear > MAX_UNCLEAR:
            return self._cancel()
        return self._read_back(pending, line("unclear_yes_no", self._language()))

    def _confirm_reply(self, contact: str, text: str) -> None:
        pending = Confirmation(contact, text=text)
        self._set_pending(pending)
        self._show(contact, draft=text, status="waiting")
        self._read_back(pending)

    def _ask_pin(self, payee: str, amount: int) -> None:
        pending = PinEntry(payee, amount)
        self._set_pending(pending)  # the mic goes off here, before anything else
        self._show_payment(payee, amount, "pin")
        warning = self._say(line("pin_prompt", self._language()))

        def open_screen(_: Any) -> None:
            if self._pending is pending:
                self._step_task = asyncio.get_running_loop().create_task(self._pin_step(pending))

        warning.add_done_callback(open_screen)

    async def _pin_step(self, pending: PinEntry) -> None:
        details = {"payee": pending.payee, "amount": pending.amount}
        try:
            result = await asyncio.wait_for(self._open_pin(details), PIN_TIMEOUT_S)
        except Exception:
            logger.warning("the PIN step failed", exc_info=True)
            result = None
        if self._pending is not pending:  # stopped meanwhile
            return
        self._set_pending(None)
        self._just_resolved = True
        paid = result == "submitted"  # nothing else counts
        self._show_payment(pending.payee, pending.amount, "success" if paid else "cancelled")
        self._say(line("payment_ok" if paid else "cancelled", self._language()))
        self._resume_idle()

    async def _camera_step(self, pending: CameraCheck) -> None:
        try:
            raw = await asyncio.wait_for(self._capture_note(), CAMERA_TIMEOUT_S)
        except Exception:
            logger.warning("the camera step failed", exc_info=True)
            raw = None
        if self._pending is not pending:  # stopped meanwhile
            return
        self._set_pending(None)
        status, value = read_result(raw)
        if value is not None:
            self._say(line("note_result", self._language(), amount=str(value)))
        else:
            self._say(line(_NOTE_LINES[status], self._language()))
        self._resume_idle()

    def _read_back(self, pending: Confirmation, before: str = "") -> None:
        if pending.amount is None:
            read_back = line("confirm_reply", self._language(), contact=pending.contact, text=pending.text)
        else:
            read_back = line("confirm_payment", self._language(), payee=pending.contact, amount=str(pending.amount))
        pending.speech = self._speak_and_wait(f"{before} {read_back}".strip())

    def _speak_and_wait(self, text: str) -> Any:
        """Say a line that asks for an answer; the time to answer starts when it stops playing."""
        self._cancel_timer()
        pending = self._pending
        speech = self._say(text)

        def start_timer(done: Any) -> None:
            if self._pending is not pending or pending is None:
                return
            if isinstance(pending, Confirmation) and pending.speech is not done:
                return  # an older read-back
            self._cancel_timer()
            self._timer = asyncio.get_running_loop().call_later(self.timeout_s, self._timed_out)

        speech.add_done_callback(start_timer)
        return speech

    def _timed_out(self) -> None:
        if self._pending is None:
            return
        self._cancel()
        self._resume_idle()

    def _cancel(self) -> None:
        pending = self._pending
        self._set_pending(None)
        self._just_resolved = True
        if isinstance(pending, Confirmation) and pending.amount is not None:
            self._show_payment(pending.contact, pending.amount, "cancelled")
        elif isinstance(pending, (Dictation, Confirmation)):
            self._show(pending.contact, status="cancelled")
        self._say(line("cancelled", self._language()))

    def _set_pending(self, pending: "Pending | None") -> None:
        self._cancel_timer()
        was_dictating, was_entering = self.dictating, self.entering_pin
        self._pending = pending
        if pending is not None:
            self._just_resolved = False
        if self.dictating != was_dictating:
            self._set_dictating(self.dictating)
        if self.entering_pin != was_entering:
            self._set_mic(not self.entering_pin)

    def _cancel_timer(self) -> None:
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _show(self, contact: str, draft: str = "", status: str = "") -> None:
        self._push(
            "drishti.showMessages",
            {"contact": contact, "thread": self.store.thread(contact), "draft": draft, "status": status},
        )

    def _show_payment(self, payee: str, amount: int, status: str) -> None:
        self._push("drishti.showPayment", {"payee": payee, "amount": amount, "status": status})

    def _unknown(self, kind: str, said: str, known: list[str]) -> str:
        return (
            f"There is no single {kind} called {said!r}. The {kind}s are: {', '.join(known)}. "
            "Ask the user which one they mean."
        )
