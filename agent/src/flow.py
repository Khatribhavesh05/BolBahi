"""What happens to a document, decided in code: loading it, the yes or no offer, explaining,
answering, the scam check, the medicine reading, reading aloud, the language and stop.

The model only says which of these the user asked for. It never sees the document's words: those
go to a separate request with no tools (reader.py), and what comes back is spoken here, outside
the conversation history.
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Callable, Coroutine
from typing import Any

from audiobook import Audiobook
from closing import closing_for
from commands import CAMERA, EMERGENCY, NO, REPEAT, STOP, YES, match
from documents import Document, chunk, safe_to_say, scam_flags, warn_unasked
from language import EXTRA_LANGUAGES, Language
from languages import find_language, needs_translation, source_language
from lines import LINES, line
from reader import Reader
from tools.text import normalise

logger = logging.getLogger("agent.flow")

ANSWER_TIMEOUT_S = 30.0
ACTIONS = ("explain", "read", "scam")
NO_DOCUMENT = "no_document"


class ConversationFlow:
    def __init__(
        self,
        reader: Reader,
        *,
        say: Callable[..., Any],
        language: Callable[[], Language],
        push: Callable[[str, dict], Any],
        end: Callable[[], Any],
        change_language: Callable[[str], Any] = lambda _: None,
        set_pace: Callable[[float | None], Any] = lambda _: None,
        resume_idle: Callable[[], Any] = lambda: None,
        timeout_s: float = ANSWER_TIMEOUT_S,
    ) -> None:
        """`say(text, record)` speaks a string or an async stream of text. `record=False` keeps
        it out of the history the main model reads."""
        self.reader = reader
        self._say = say
        self._language = language
        self._push = push
        self._end = end
        self._change_language = change_language
        self._set_pace = set_pace
        self._resume_idle = resume_idle
        self.timeout_s = timeout_s
        self.document: Document | None = None
        self.book: Audiobook | None = None
        self._source = "en"
        self._said_untranslated = False
        self._offer = False  # a yes or no is being waited for
        self._timer: asyncio.TimerHandle | None = None
        self._task: asyncio.Task | None = None
        self.stopped = False
        # True from a yes or no until the user says something else
        self._just_resolved = False
        # What was said last, for "dobara sunao": ("reading",), ("text", text) or ("keys", parts)
        self._last: tuple | None = None
        self._camera_open = False  # the page's camera was opened by voice and not yet used

    # Set by the agent: called when the user's own words changed the reply language.
    language_changed: Callable[[str], Any] = staticmethod(lambda _: None)

    @property
    def working(self) -> bool:
        return self._task is not None and not self._task.done()

    @property
    def reading(self) -> bool:
        return self.book is not None and self.book.playing

    @property
    def busy(self) -> bool:
        """True while a quiet user must not be reminded or hung up on."""
        return self._offer or self.working or self.reading

    @property
    def offering(self) -> bool:
        return self._offer

    # ---- speaking ----------------------------------------------------------------------------

    async def _fixed(self, key: str, language: str, values: dict[str, str]) -> str:
        """A fixed line in an extra language: the English one translated, then filled in."""
        template = LINES[key]["en"]
        translated = await self.reader.translate(template, language)
        if translated is not None:
            try:
                if all(f"{{{name}}}" in translated for name in values):
                    return translated.format(**values) if values else translated
            except (KeyError, IndexError, ValueError):
                pass
        return line(key, "en", **values)

    def speak(self, *keys: str | tuple[str, dict[str, str]]) -> Any:
        """Say fixed lines, one after the other, as one reply."""
        language = self._language()
        parts = [(k, {}) if isinstance(k, str) else k for k in keys]
        self._last = ("keys", keys)
        if language not in EXTRA_LANGUAGES:
            return self._say(" ".join(line(k, language, **v) for k, v in parts), True)

        async def translated() -> AsyncIterator[str]:
            for key, values in parts:
                yield await self._fixed(key, language, values) + " "

        return self._say(translated(), True)

    # ---- the document ------------------------------------------------------------------------

    def _book_say(self, words: AsyncIterator[str]) -> Any:
        self._last = ("reading",)
        return self._say(words, False)

    def load(self, document: Document, position: int = 0, rate: float = 1.0, action: str = "") -> None:
        """A new document from the page. `action` is what its button asked for, if anything."""
        if self.stopped:
            return
        self._cancel_all()
        self.document = document
        self._source = source_language(document.text)
        self._said_untranslated = False
        self.book = Audiobook(
            chunk(document.text),
            say=self._book_say,
            prepare=self._prepare,
            set_pace=self._set_pace,
            changed=self._show_reader,
            finished=self._book_finished,
            position=position,
            rate=rate,
        )
        self._just_resolved = False
        self._last = None
        self._camera_open = False
        self._show_reader()
        keys: list[str] = [f"ready_{document.doc_type}"]
        if document.truncated:
            keys.append("truncated")
        flags = scam_flags(document.text)
        if document.doc_type != "medicine" and warn_unasked(flags):
            keys += ["scam_warning", "call_official"]
            self._show_scam("risky", flags[0])
        if action in ACTIONS:
            self.speak(*keys)
            {"explain": self.explain, "read": self.read, "scam": self.check_scam}[action]()
            return
        self._offer = True
        speech = self.speak(*keys, "offer_explain")

        def start_timer(_: Any) -> None:
            if self._offer and self.document is document:
                self._timer = asyncio.get_running_loop().call_later(self.timeout_s, self._offer_expired)

        speech.add_done_callback(start_timer)

    # ---- what the model or the page may ask for ----------------------------------------------
    # Each returns None when code is answering, or a note the model answers from.

    def explain(self, language: str = "") -> str | None:
        if self.stopped:
            return None
        document = self._open_request()
        if document is None:
            return None
        wanted = find_language(language) or self._language()
        if document.doc_type == "medicine":
            return self._start(self._medicine(document))
        return self._start(self._from_model(document, self.reader.explain(document, wanted)))

    def answer(self, question: str) -> str | None:
        if self.stopped:
            return None
        if not (question or "").strip():
            return "No question was given. Ask the user what they want to know."
        document = self._open_request()
        if document is None:
            return None
        if document.doc_type == "medicine":
            return self._start(self._medicine(document, asked=True))
        request = self.reader.answer(document, question, self._language())
        return self._start(self._from_model(document, request))

    def read(self, text: str = "", heard: str = "") -> str | None:
        """Read the document aloud from where it was left. `text` is read instead only if it is
        word for word what the user said."""
        if self.stopped:
            return None
        words = normalise(text)
        if words and f" {words} " in f" {normalise(heard)} ":
            self._open_request(need_document=False)
            self._say(safe_to_say(text.strip()), False)
            return None
        document = self._open_request()
        if document is None:
            return None
        if document.doc_type == "medicine":
            return self._start(self._medicine(document))
        self.book.play()
        return None

    def check_scam(self, text: str = "", heard: str = "") -> str | None:
        """Check words the user said, or else the document."""
        if self.stopped:
            return None
        words = normalise(text)
        said = text if words and f" {words} " in f" {normalise(heard)} " else ""
        document = self._open_request(need_document=not said)
        target = said or (document.text if document else "")
        if not target:
            return None
        return self._start(self._scam(target, document))

    def set_language(self, wanted: str) -> str | None:
        if self.stopped:
            return None
        code = find_language(wanted)
        if code is None:
            return f"{wanted!r} is not a language that can be spoken. Ask the user to choose another one."
        resume = self.reading
        self._open_request(need_document=False)
        self._change_language(code)
        self._push("drishti.language", {"language": code})
        speech = self.speak("language_set")
        if resume:
            speech.add_done_callback(lambda done: None if done.interrupted else self.book.play())
        return None

    def control(self, action: str) -> bool:
        """A button on the page."""
        if self.stopped:
            return False
        if action == "unclear":  # the page could not read a photo
            self._open_request(need_document=False)
            self.speak("unclear_photo")
            return True
        if action in ACTIONS:
            self._offer_off()
            {"explain": self.explain, "read": self.read, "scam": self.check_scam}[action]()
            return True
        if self.book is None or action not in ("play", "pause", "next", "back", "slower", "faster"):
            return False
        if self.document.doc_type == "medicine":  # never read out in full
            self.explain()
            return True
        self._offer_off()
        self._cancel_task()
        self.book.act(action, resume=action in ("next", "back"))
        return True

    def finish(self) -> None:
        """The user says they are done: goodbye, then the call ends."""
        if self.stopped:
            return
        self._cancel_all()
        goodbye = closing_for(self._language() if self._language() not in EXTRA_LANGUAGES else "en")
        speech = self._say(goodbye, True)
        speech.add_done_callback(lambda _: self.stop())

    # ---- what the user says --------------------------------------------------------------------

    def _intent(self, text: str) -> str | None:
        return match(text, offering=bool(self._offer), just_resolved=self._just_resolved, reading=self.book is not None)

    def takes(self, text: str) -> bool:
        """True if code, not the model, deals with this turn."""
        return self.stopped or self._intent(text) is not None

    def handle_turn(self, text: str) -> bool:
        """True if the turn was dealt with here, so the model must not answer it."""
        if not self.takes(text):
            # the model's turn: the talk has moved on
            self._just_resolved = False
            self._offer_off()
            if self.book is not None:
                self.book.pause()
            return False
        if self.stopped:
            return True
        intent = self._intent(text)
        if intent == STOP:
            self.stop()
            return True
        if intent == REPEAT:
            self.repeat()
            return True
        if intent == CAMERA:
            self.take_photo()
            return True
        if intent == EMERGENCY:
            self.open_emergency()
            return True
        if self._offer and intent in (YES, NO):
            self._offer_off()
            self._just_resolved = True
            if intent == YES:
                self.explain()
            else:
                self.speak("declined")
            return True
        if intent not in (None, YES, NO) and self.book is not None:
            action = intent
            self._cancel_task()
            if self.document is not None and self.document.doc_type == "medicine":
                self.explain()
            else:
                self.book.act(action)
            return True
        # A late or repeated yes or no. The model must not guess what it was for.
        self.speak("nothing_waiting")
        return True

    def stop(self) -> None:
        if self.stopped:
            return
        self.stopped = True
        self._cancel_all()
        self._end()

    def close(self) -> None:
        """The call is over: no timer or request may speak afterwards."""
        self.stopped = True
        self._offer_off()
        self._cancel_task()

    # ---- inside --------------------------------------------------------------------------------

    async def _from_model(self, document: Document, request: Coroutine) -> None:
        text = await request
        if not self._current(document):
            return
        if text is None:
            self.speak("failed")
        else:
            self._push("drishti.answer", {"text": text})
            self._last = ("text", text)
            self._say(text, False)

    def open_emergency(self) -> None:
        """"Madad chahiye": the page opens the emergency numbers. The call itself is not ended."""
        if self.stopped:
            return
        self._push("drishti.emergency", {})
        self.speak("emergency_open")

    def take_photo(self) -> None:
        """"Photo lo": the page opens its camera; a second time it takes the picture. Those lines
        are not recorded, so "dobara sunao" never repeats them."""
        if self.stopped:
            return
        self._offer_off()  # a new request: the yes or no waiting is dropped
        if self._camera_open:
            self._say_quietly("photo_taking")
            self._push("drishti.camera", {"action": "capture"})
        else:
            self._camera_open = True
            self._say_quietly("camera_open")
            self._push("drishti.camera", {"action": "open"})

    def _say_quietly(self, key: str) -> None:
        kept = self._last
        self.speak(key)
        self._last = kept

    def repeat(self) -> None:
        """"Dobara sunao": the last thing said again. Reading goes on from the chunk that was cut
        off, because the audiobook keeps its place."""
        if self.stopped:
            return
        last = self._last
        if last and last[0] == "reading" and self.book is not None:
            self._cancel_task()
            self.book.play()
        elif last and last[0] == "text":
            self._say(last[1], False)
        elif last and last[0] == "keys":
            self.speak(*last[1])
        else:
            self._say_quietly("nothing_to_repeat")  # the line is not something to repeat

    async def _scam(self, text: str, document: Document | None) -> None:
        found = set(scam_flags(text))
        seen = await self.reader.scam_signs(text)
        if self.stopped or self.document is not document:
            return
        flags = scam_flags(text) + [f for f in (seen or []) if f not in found]
        if flags:
            verdict, key = "risky", f"risky_{flags[0]}"
        elif seen is not None:
            verdict, key = "normal", "looks_normal"
        else:
            verdict, key = "unknown", "scam_unknown"
        self._show_scam(verdict, flags[0] if flags else "")
        self.speak(key, "call_official")

    async def _medicine(self, document: Document, asked: bool = False) -> None:
        facts = await self.reader.medicine(document)
        if not self._current(document):
            return
        if facts is None:
            self.speak("failed", "ask_doctor")
            return
        keys: list[Any] = ["medicine_only"] if asked else []
        for field in ("name", "expiry", "dosage"):
            value = facts[field]
            keys.append((f"medicine_{field}", {"value": value}) if value else f"medicine_no_{field}")
        self.speak(*keys, "ask_doctor")

    async def _prepare(self, text: str) -> str:
        """One chunk as it will be spoken: translated if the document is in another language."""
        language = self._language()
        text = safe_to_say(text)  # before it is translated or spoken
        if needs_translation(self._source, language):
            translated = await self.reader.translate(text, language)
            if translated is None:
                if self._said_untranslated:  # said once for a document, not before every sentence
                    return text
                self._said_untranslated = True
                return f"{line('no_translation', language)} {text}"
            return safe_to_say(translated)
        return text

    def _open_request(self, need_document: bool = True) -> Document | None:
        """A new request replaces whatever was going on."""
        self._offer_off()
        self._cancel_task()
        if self.book is not None:
            self.book.pause()
        if need_document and self.document is None:
            self.speak(NO_DOCUMENT)
        return self.document

    def _start(self, work: Coroutine) -> None:
        self._task = asyncio.get_running_loop().create_task(work)

        def done(task: asyncio.Task) -> None:
            if task.cancelled():
                return
            if task.exception() is not None:
                logger.warning("a document request failed", exc_info=task.exception())
                if not self.stopped:
                    self.speak("failed")
            self._resume_idle()

        self._task.add_done_callback(done)

    def _current(self, document: Document) -> bool:
        return not self.stopped and self.document is document

    def _book_finished(self) -> None:
        self.speak("book_end")
        self._resume_idle()

    def _offer_expired(self) -> None:
        self._offer_off()
        self._resume_idle()

    def _offer_off(self) -> None:
        self._offer = False
        if self._timer is not None:
            self._timer.cancel()
            self._timer = None

    def _cancel_task(self) -> None:
        if self._task is not None:
            self._task.cancel()
            self._task = None

    def _cancel_all(self) -> None:
        self._offer_off()
        self._cancel_task()
        if self.book is not None:
            self.book.pause()

    def _show_reader(self) -> None:
        if self.book is None or self.document is None:
            return
        self._push(
            "drishti.reader",
            {
                "docId": self.document.doc_id,
                "index": self.book.index,
                "total": len(self.book.chunks),
                "playing": self.book.playing,
                "rate": self.book.rate,
            },
        )

    def _show_scam(self, verdict: str, flag: str) -> None:
        self._push("drishti.scam", {"verdict": verdict, "flag": flag})
