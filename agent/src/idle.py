"""A quiet call: a short reminder first, then hang up if nothing comes.

LiveKit marks the user "away" after `REMINDER_AFTER_S` of silence (while neither side is talking).
On that, Munim ji says a fixed line (no model call, so no tokens), waits `HANGUP_AFTER_S` after the
line has finished, and if the user is still away, says goodbye and ends the call. Any speech that
brings the user back cancels the countdown, and the next silence starts it again.
"""

import asyncio
import logging
import math
import os
from collections.abc import Awaitable, Callable
from typing import Any

logger = logging.getLogger("agent")


def _seconds(name: str, default: float) -> float:
    try:
        value = float(os.environ.get(name, default))
    except ValueError:
        return default
    return value if math.isfinite(value) and value > 0 else default


REMINDER_AFTER_S = _seconds("IDLE_REMINDER_S", 20.0)
HANGUP_AFTER_S = _seconds("IDLE_HANGUP_S", 10.0)

# Fixed lines, spoken as they are, in the language the user is using: (reminder, goodbye).
LINES: dict[str, tuple[str, str]] = {
    "en": (
        "Are you still there? Tell me what you need.",
        "I have not heard from you, so I am closing for now. Press start when you want to talk.",
    ),
    "hi": (
        "क्या आप अभी भी यहाँ हैं? बताइए, आपको क्या चाहिए।",
        "मुझे कोई जवाब नहीं मिला, इसलिए मैं अभी बंद कर रही हूँ। बात करनी हो तो स्टार्ट दबाइए।",
    ),
    "hinglish": (
        "Kya aap abhi bhi wahan hain? Bataiye, aapko kya chahiye.",
        "Koi jawab nahi mila, isliye main abhi band kar rahi hoon. Baat karni ho toh start dabaiye.",
    ),
}
DEFAULT_LANGUAGE = "hinglish"
REMINDER, GOODBYE = LINES[DEFAULT_LANGUAGE]


def lines_for(language: str | None) -> tuple[str, str]:
    """(reminder, goodbye) in the user's language; Hinglish when it is not known (yet)."""
    return LINES.get(language or DEFAULT_LANGUAGE, LINES[DEFAULT_LANGUAGE])


class IdleWatch:
    """Feed it the user's state changes; it speaks and hangs up through the two callbacks.

    say(text) speaks a line and returns once it has been played; hang_up() ends the call.
    """

    def __init__(
        self,
        say: Callable[[str], Awaitable[Any]],
        hang_up: Callable[[], Any],
        reminder_after_s: float = REMINDER_AFTER_S,
        hangup_after_s: float = HANGUP_AFTER_S,
        language: Callable[[], str | None] = lambda: None,
        reminder: Callable[[], str | None] = lambda: None,
    ) -> None:
        # `language()` is asked when the lines are said: "en", "hi", "hinglish" or None (not known)
        self._language = language
        # `reminder()` is the line that fits the moment, or None for the plain one
        self._reminder = reminder
        self._say = say
        self._hang_up = hang_up
        self.reminder_after_s = reminder_after_s
        self.hangup_after_s = hangup_after_s
        self._task: asyncio.Task | None = None

    def on_user_state(self, new_state: str) -> None:
        if new_state == "away":
            if self._task is None or self._task.done():
                self._task = asyncio.get_running_loop().create_task(self._run())
        else:
            self.cancel()

    def cancel(self) -> None:
        if self._task is not None and not self._task.done():
            self._task.cancel()
        self._task = None

    def _first_line(self) -> str:
        try:
            line = self._reminder()
        except (
            Exception
        ):  # a reminder that cannot be built is the plain one, never a missed one
            logger.warning("could not build the contextual reminder", exc_info=True)
            line = None
        return line or lines_for(self._language())[0]

    async def _run(self) -> None:
        try:
            await self._say(self._first_line())
            await asyncio.sleep(self.hangup_after_s)
            logger.info("no answer to the reminder, ending the call")
            await self._say(lines_for(self._language())[1])
        except asyncio.CancelledError:
            raise
        except Exception:  # a failed line must not leave a call that never ends
            logger.warning("idle reminder failed", exc_info=True)
        self._hang_up()
