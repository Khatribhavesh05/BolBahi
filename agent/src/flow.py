"""BolBahi Conversation Flow for Munim ji.

Coordinates tool execution via browser RPC, tracks spoken repetitions ('dobara bolo'),
handles yes/no confirmations, and interrupts speech on 'ruko' without ending the all-day session.
"""

import json
import logging
from collections.abc import Callable
from typing import Any

from commands import NO, REPEAT, STOP, YES, match
from language import Language
from ui import UiBridge

logger = logging.getLogger("agent.bolbahi_flow")

GREETING = "Ji Seth ji, boliye!"


class BolBahiFlow:
    """Coordinates business actions, confirmations, and repetitions for Munim ji."""

    def __init__(
        self,
        *,
        say: Callable[..., Any],
        interrupt: Callable[..., Any],
        language: Callable[[], Language],
        ui: UiBridge,
        end_call: Callable[[], Any],
    ) -> None:
        self._say = say
        self._interrupt = interrupt
        self._language = language
        self._ui = ui
        self._end_call = end_call

        self.confirming = False
        self.stopped: bool = False
        self._pending_action: dict[str, Any] | None = None
        self._last_spoken: str = GREETING
        self._just_resolved = False

    @property
    def busy(self) -> bool:
        return self.confirming

    def greet(self) -> None:
        """Initial greeting on call connection."""
        self._last_spoken = GREETING
        self._say(GREETING, False)

    def record_speech(self, text: str) -> None:
        """Remembers what Munim ji said for 'dobara bolo'."""
        if text and text.strip():
            self._last_spoken = text.strip()

    def ruko(self) -> None:
        """'Ruko' interrupts current speech output without terminating the all-day session."""
        self._interrupt()

    def repeat(self) -> None:
        """'Dobara bolo' repeats Munim ji's last utterance."""
        if self._last_spoken:
            self._say(self._last_spoken, False)

    def handle_turn(self, text: str) -> bool:
        """Checks for instant hard commands before invoking LLM.

        Returns True if handled locally (model reply suppressed).
        """
        cmd = match(
            text, confirming=self.confirming, just_resolved=self._just_resolved
        )
        if cmd == STOP:
            self.ruko()
            return True
        if cmd == REPEAT:
            self.repeat()
            return True
        if self.confirming and cmd in (YES, NO):
            self.confirming = False
            self._just_resolved = True
            if self._pending_action:
                act = self._pending_action
                self._pending_action = None
                if cmd == YES:
                    self._say(act.get("yes_speech", "Theek hai, aage badhte hain."), False)
                else:
                    self._say(act.get("no_speech", "Theek hai, cancel kar diya."), False)
            return True

        self._just_resolved = False
        return False

    async def execute_tool(self, method: str, data: dict[str, Any]) -> dict[str, Any]:
        """Executes a bolbahi.* tool call by querying the browser over LiveKit RPC.

        The browser runs the pure logic on its local IndexedDB and returns real numbers.
        """
        logger.info("Executing tool RPC %s with %s", method, data)
        try:
            raw = await self._ui.ask(method, data, timeout_s=8.0)
            if not raw:
                return {
                    "ok": False,
                    "speak": "Dukaan ke system se sampark nahi ho paya.",
                }
            res = raw if isinstance(raw, dict) else json.loads(raw)
            hint = res.get("speak") or res.get("spoken_hint")
            if isinstance(res, dict) and hint:
                self.record_speech(hint)
            return res
        except Exception as e:
            logger.error("Tool execution failed for %s: %s", method, e)
            return {
                "ok": False,
                "speak": "Ek second, system mein dikkat aayi hai.",
            }

