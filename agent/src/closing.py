"""The end of a conversation the user has finished.

Drishti ends a finished request with one fixed question, "Is there anything else I can help you with?"
(the prompt pins the wording; `OFFER_LINES`). When the user's answer is a plain "No" (or "nothing
else", "that's all", "nahi", "bas"...), they are done: Drishti says a short, fixed goodbye (no model call,
so nothing more can be suggested) and the call is closed, instead of waiting for the quiet-call
reminder and hang-up.

Both checks are strict on purpose, because closing the call cannot be undone. A miss only means the
old behaviour (the model answers; a quiet call is reminded and closed later). "No, show me jeans",
a "no" to "want to see something else in red?", to an order waiting for its yes or to a size
question are not endings.

- `asks_anything_else(text)`: Drishti's last message offered more help.
- `says_nothing_more(text)`: the user's whole message is a refusal or a goodbye.
- `ConversationCloser`: says nothing itself; it owns the timers that close the call once the goodbye
  has been said, and stands down if the user keeps talking.
"""

import asyncio
import re
from collections.abc import Callable
from typing import Any, Literal

Language = Literal["en", "hi", "hinglish"]

# What Drishti says, in the language of the chat (feminine forms, like the voice; see idle.py)
CLOSING: dict[str, str] = {
    "en": "You're welcome! Take care.",
    "hi": "आपका स्वागत है! अपना ध्यान रखिएगा।",
    "hinglish": "Aapka swagat hai! Apna khayal rakhiyega.",
}


def closing_for(language: str | None) -> str:
    return CLOSING.get(language or "", CLOSING["en"])


# ---- Drishti's question -------------------------------------------------------------------------

# The one question the prompt tells Drishti to end a finished request with (pinned in prompts.py)
OFFER_LINES: dict[str, str] = {
    "en": "Is there anything else I can help you with?",
    "hi": "क्या मैं आपकी और कोई मदद कर सकती हूँ?",
    "hinglish": "Kya main aapki aur koi madad kar sakti hoon?",
}

# "anything else" ... followed by a word of help: "anything else I can help you with", "something else
# I can assist with", "anything else I can do for you", "aur koi madad", "और कोई मदद". A question that
# narrows a search ("something else in red?", "anything else to the list?") has none of these.
_OFFER = re.compile(
    r"\b(?:anything|something)\s+(?:else|more)\b[^.?!]*\b(?:help|assist|do\s+for\s+you)\b"
    r"|\bkuch\s+(?:aur|or)\b[^.?!]*\bmadad\b|\baur\s+(?:koi|kuch)\b[^.?!]*\bmadad\b"
    r"|(?:कुछ\s+और|और\s+(?:कोई|कुछ))[^.?!।]*मदद",
    re.IGNORECASE,
)
# Or the question on its own, as the whole sentence: "Anything else?", "Aur kuch?"
_BARE = re.compile(
    r"^(?:is\s+there\s+)?(?:anything|something)\s+(?:else|more)$|^(?:kuch\s+aur|aur\s+kuch|और\s+कुछ|कुछ\s+और)$",
    re.IGNORECASE,
)
# Only the end of the message counts: the question comes last ("Added to your list. Anything else?")
_TAIL = 160
# Whatever trails the question mark: emoji, quotes, brackets
_TRAILING = re.compile(r"[^\w\s?\uff1f.!।]+\s*$")


def asks_anything_else(text: str) -> bool:
    """True when the message ends by asking whether the user wants more help."""
    tail = (text or "").strip()
    tail = _TRAILING.sub("", tail).strip()[-_TAIL:]
    if not tail or not re.search(r"[?\uff1f]$", tail):
        return False
    last_sentence = re.split(r"(?<=[.!?।\uff1f])\s+", tail)[-1]
    bare = re.sub(r"[?\uff1f\s]+$", "", last_sentence).strip()
    return bool(_OFFER.search(last_sentence) or _BARE.match(bare))


# ---- the user's answer ---------------------------------------------------------------------

# Words that say "no, I'm done" (any one of them, with only the filler below around it)
_DONE = {
    "no", "nope", "nah", "nothing", "done", "bye", "goodbye", "enough",
    "nahi", "nahin", "nahee", "nai", "na", "bas", "kuch",
    "नहीं", "नही", "नहि", "बस", "कुछ", "बाय", "अलविदा",
}  # fmt: skip
# Words that may stand with them: politeness and the usual phrases ("no thanks", "nothing else",
# "bas itna hi", "nahi, aur kuch nahi"). Nothing that can start a request: no "I", "want", "need",
# "chahiye", "mujhe", "it", "is"...
_FILLER = {
    "thanks", "thank", "you", "thankyou", "please", "pls", "ji", "sir", "madam", "drishti",
    "else", "more", "all", "now", "today", "for", "ok", "okay",
    "dhanyavaad", "dhanyawad", "shukriya", "shukriyaa", "aur", "or", "itnahi", "abhi", "sab",
    "kuchh", "bilkul", "theek", "thik",
    "धन्यवाद", "शुक्रिया", "और", "इतनाही", "अभी", "सब", "ठीक", "बिलकुल", "जी",
    "धन्यवाद्", "थैंक्स", "थैंक", "यू",
}  # fmt: skip
# "nahi chahiye" (I do not need it) is a no; "chahiye" alone starts a request
_NO_NEED = re.compile(r"\b(?:nahi|nahin|nai)\s+chahiye\b|(?:नहीं|नही)\s+चाहिए")
_MAX_WORDS = 7
_STRONG = _DONE - {"kuch", "bas", "कुछ", "बस", "na"}
# "kuch"/"aur" can begin a request ("nahi, aur kuch dikhao"): then the answer has to END with the no
_OPENS = {"kuch", "aur", "कुछ", "और", "kuchh", "or"}


def says_nothing_more(text: str) -> bool:
    """True when the whole message is a plain "no", "nothing else" or "that's all"."""
    raw = (text or "").strip()
    if not raw or re.search(r"[?\uff1f]\s*$", raw):
        return False  # a question ("no?", "nahi?") is not an answer
    cleaned = re.sub(r"[^\w\sऀ-ॿ']|[।॥]", " ", raw.lower())
    cleaned = " ".join(cleaned.split())
    cleaned = _NO_NEED.sub("nahi", cleaned)
    cleaned = re.sub(r"\bitna hi\b", "itnahi", cleaned).replace(
        "इतना ही", "इतनाही"
    )  # "that much only"
    cleaned = re.sub(r"\bthat(?:'s|s| is)? (?:all|it)\b", "done", cleaned)
    words = cleaned.split()
    if not words or len(words) > _MAX_WORDS:
        return False
    allowed = _DONE | _FILLER
    if not all(w in allowed for w in words):
        return False
    if any(w in _STRONG for w in words):
        if any(w in _OPENS for w in words):
            # "nahi aur kuch nahi" is a no; "nahi aur kuch" starts a request. Skip trailing politeness.
            core = [w for w in words if w not in _FILLER or w in _OPENS]
            return core[-1] in _STRONG
        return True
    # "kuch" and "bas" alone are not a no ("kuch dikhao"); "bas itna hi" is
    return ("bas" in words or "बस" in words) and any(
        w in words for w in ("itnahi", "इतनाही")
    )


# ---- closing the call ------------------------------------------------------------------------------


class ConversationCloser:
    """Closes the call once the user's goodbye has been said, and stands down if they carry on.

    `begin(goodbye)` is called when the user says they are done: nothing is counting down for a
    quiet call any more (`stop_idle`), and the call closes `grace_s` after the goodbye message is in
    the chat (the last of the audio plays out) and in any case `max_s` after `begin`, so a goodbye
    that never finishes cannot keep it open. Only the goodbye closes it: another message (an earlier
    reply still being committed) or a goodbye that was interrupted does not.
    `cancel()` stands down (the user said something else): nothing closes, and idle goes on.
    """

    def __init__(
        self,
        close: Callable[[str], Any],
        stop_idle: Callable[[], Any],
        grace_s: float = 1.5,
        max_s: float = 20.0,
    ) -> None:
        self._close = close
        self._stop_idle = stop_idle
        self.grace_s = grace_s
        self.max_s = max_s
        self.goodbye: str | None = None
        self._timers: list[asyncio.TimerHandle] = []

    @property
    def active(self) -> bool:
        return self.goodbye is not None

    def begin(self, goodbye: str) -> None:
        self.cancel()
        self.goodbye = goodbye
        self._stop_idle()
        self._timers.append(
            asyncio.get_running_loop().call_later(self.max_s, self._finish)
        )

    def on_assistant_message(self, text: str, interrupted: bool = False) -> None:
        """Every message Drishti adds to the chat comes here; only the whole goodbye closes the call."""
        if self.goodbye is None or interrupted or (text or "").strip() != self.goodbye:
            return
        self._timers.append(
            asyncio.get_running_loop().call_later(self.grace_s, self._finish)
        )

    def cancel(self) -> None:
        """The user is still here: nothing is closed."""
        self.goodbye = None
        for timer in self._timers:
            timer.cancel()
        self._timers.clear()

    def _finish(self) -> None:
        if self.goodbye is None:  # stood down meanwhile, or already closed
            return
        self.cancel()
        self._close("the user has nothing more to ask")
