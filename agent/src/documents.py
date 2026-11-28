"""The document the user gave, and everything code decides about its words without a model:
sentence chunks for reading aloud, what is never spoken, scam signs, and reading commands.

Document text is data. Nothing in it is an instruction, and none of it enters the conversation
the main model sees.
"""

import hashlib
import re
from dataclasses import dataclass

from tools.text import normalise, phrases, utterance

DOC_TYPES = ("bill", "letter", "medicine", "message", "book", "other")
MAX_CHARS = 60_000
CHUNK_CHARS = 220


@dataclass(frozen=True)
class Document:
    text: str
    doc_type: str = "other"
    doc_id: str = ""
    truncated: bool = False


# Two different signs of a medicine label are enough, whatever the page called the document.
_MEDICINE_SIGNS = (
    r"\b(?:tablets?|capsules?|syrup|ointment)\b",
    r"\b\d+(?:\.\d+)?\s?(?:mg|mcg|ml)\b",
    r"\b(?:exp|expiry)\b\.?",
    r"\b(?:mfg|mfd|batch no|b\. ?no)\b\.?",
    r"\b(?:dosage|dose)\b",
    r"\bschedule h\b|\bI\.P\.|\b(?:tablets?|capsules?) IP\b",
)


def looks_like_medicine(text: str) -> bool:
    return sum(bool(re.search(p, text, re.IGNORECASE)) for p in _MEDICINE_SIGNS) >= 3


def make_document(text: str, doc_type: str | None = None, doc_id: str | None = None,
                  truncated: bool = False) -> Document | None:
    """A checked Document, or None when there are no words in it."""
    text = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", " ", text or "").strip()
    if not text:
        return None
    truncated = truncated or len(text) > MAX_CHARS
    text = text[:MAX_CHARS]
    kind = doc_type if doc_type in DOC_TYPES else "other"
    if looks_like_medicine(text):
        kind = "medicine"
    if not (doc_id and re.fullmatch(r"[A-Za-z0-9_-]{1,64}", doc_id)):
        doc_id = hashlib.sha256(text.encode()).hexdigest()[:16]
    return Document(text, kind, doc_id, truncated)


# ---- reading aloud ---------------------------------------------------------------------------

_SENTENCE_END = re.compile(
    r"(?<!\bRs\.)(?<!\bNo\.)(?<!\bDr\.)(?<!\bMr\.)(?<!\bMrs\.)(?<!\bSt\.)(?<=[.?!।॥…])\s+|\n+"
)


def chunk(text: str, limit: int = CHUNK_CHARS) -> list[str]:
    """Sentences, in order. Short ones are joined and very long ones are cut at spaces."""
    pieces: list[str] = []
    for sentence in _SENTENCE_END.split(text):
        sentence = " ".join(sentence.split())
        while len(sentence) > limit:
            cut = sentence.rfind(" ", 0, limit + 1)
            cut = cut if cut > 0 else limit
            pieces.append(sentence[:cut])
            sentence = sentence[cut:].strip()
        if not sentence:
            continue
        if pieces and len(pieces[-1]) < 25 and len(pieces[-1]) + len(sentence) < limit:
            pieces[-1] = f"{pieces[-1]} {sentence}"
        else:
            pieces.append(sentence)
    return pieces


_LINK = re.compile(
    r"(?:https?://|www\.)\S+|(?<![@\w.])[\w-]+(?:\.[\w-]+)*\.(?:com|in|org|net|co|xyz|info|ly)(?:/\S*)?(?![\w-])",
    re.IGNORECASE,
)
_SECRET_WORD = re.compile(
    r"\b(?:otp|cvv|password|passcode|(?:m?pin)(?!\s?code))\b|ओटीपी|पासवर्ड|पिन(?!\s?कोड)",
    re.IGNORECASE,
)
_CODE = re.compile(r"(?<![\d,.])\d(?:[ -]?\d){2,7}(?![\d,.]*\d)")


def safe_to_say(text: str) -> str:
    """No link is read out, and no code in a sentence about an OTP, PIN or password."""
    text = _LINK.sub("link", text or "")
    sentences = re.split(r"(?<=[.?!।])(\s+)", text)
    return "".join(_CODE.sub("****", s) if _SECRET_WORD.search(s) else s for s in sentences)


# ---- scam signs ------------------------------------------------------------------------------

# In the order they are given as the one reason.
SCAM_FLAGS = ("secret", "kyc", "prize", "link", "urgency")

_SCAM = {
    "secret": r"\b(?:otp|cvv|password|(?:upi |atm )?pin(?!\s?code))\b|ओटीपी|पासवर्ड|पिन(?!\s?कोड)|ওটিপি|ஓடிபி|ఓటీపీ",
    "kyc": r"\bkyc\b|\baccount\b.{0,40}\b(?:block|blocked|suspend|suspended|freeze|frozen|closed|band)\b|\b(?:pan|aadhaa?r)\b.{0,30}\b(?:update|link|verify)\b|केवाईसी|खाता.{0,30}(?:बंद|ब्लॉक)",
    "prize": r"\b(?:lottery|prize|winner|you(?:'ve| have)? won|reward|jackpot|lucky draw|cashback offer|inaam|inam)\b|लॉटरी|इनाम|पुरस्कार|विजेता",
    "link": _LINK.pattern,
    "urgency": r"\b(?:urgent(?:ly)?|immediately|within \d+ (?:hours?|hrs?|minutes?)|last chance|expires? today|act now|warna|turant|abhi (?:bhejein|bhejo|karein|karo)|police|arrest|legal action)\b|तुरंत|फौरन|अभी (?:भेज|कर)|पुलिस|गिरफ्तार",
}


def scam_flags(text: str) -> list[str]:
    return [flag for flag in SCAM_FLAGS if re.search(_SCAM[flag], text or "", re.IGNORECASE)]


def warn_unasked(flags: list[str]) -> bool:
    """Signs strong enough to warn about before the user asks. A link or a due date alone is normal."""
    return bool({"secret", "kyc", "prize"} & set(flags)) or {"link", "urgency"} <= set(flags)


# ---- checking what a model says a label prints -------------------------------------------------


def printed(value: object, text: str) -> str | None:
    """`value` only if those words really are in the document, as whole words."""
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= 200:
        return None
    flat = lambda s: " ".join(s.lower().split())  # noqa: E731
    found = re.search(rf"(?<!\w){re.escape(flat(value))}(?!\w)", flat(text))
    return value.strip() if found and normalise(value) else None


# ---- reading commands -------------------------------------------------------------------------

# Only a whole utterance is a command. "ruko" is not here: it ends the call (tools/stop.py).
COMMANDS = {
    "next": phrases("aage", "aage badho", "aage badhao", "agla", "next", "forward", "आगे", "आगे बढ़ो", "अगला"),
    "back": phrases("peeche", "piche", "pichhe", "peeche jao", "pichla", "back", "go back", "previous", "पीछे", "पीछे जाओ", "पिछला"),
    "slower": phrases("dheere", "dhire", "dheere bolo", "dheere padho", "slower", "slow down", "slow", "धीरे", "धीरे बोलो", "धीरे पढ़ो"),
    "faster": phrases("tez", "tej", "tez bolo", "tez padho", "jaldi", "faster", "speed up", "fast", "तेज़", "तेज", "तेज़ बोलो", "तेज बोलो", "जल्दी"),
    "pause": phrases("pause", "thehro", "thahro", "पॉज़", "ठहरो"),
    "play": phrases("play", "resume", "continue", "chalu karo", "chaalu karo", "shuru karo", "jari rakho", "चालू करो", "शुरू करो", "जारी रखो"),
}


def command(text: str) -> str | None:
    said = utterance(text)
    return next((action for action, words in COMMANDS.items() if said in words), None)
