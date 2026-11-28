"""Every language Drishti can speak: the three that language.py detects, plus the extra ones."""

import re

from language import (
    EXTRA_LANGUAGES,
    LANGUAGES,
    LanguageTally,
    detect_language,
    requested_language,
)

ALL_LANGUAGES: tuple[str, ...] = (*LANGUAGES, *EXTRA_LANGUAGES)

_NATIVE_NAMES = {
    "en": ("english", "angrezi", "अंग्रेजी", "इंग्लिश"),
    "hi": ("hindi", "हिंदी", "हिन्दी"),
    "hinglish": ("hinglish", "हिंग्लिश"),
    "bn": ("bengali", "bangla", "বাংলা", "बंगाली", "बांग्ला"),
    "ta": ("tamil", "தமிழ்", "तमिल"),
    "te": ("telugu", "తెలుగు", "तेलुगु"),
    "gu": ("gujarati", "ગુજરાતી", "गुजराती"),
    "kn": ("kannada", "ಕನ್ನಡ", "कन्नड़"),
    "ml": ("malayalam", "മലയാളം", "मलयालम"),
    "mr": ("marathi", "मराठी"),
    "pa": ("punjabi", "panjabi", "ਪੰਜਾਬੀ", "पंजाबी"),
    "od": ("odia", "oriya", "ଓଡ଼ିଆ", "ओड़िया", "उड़िया"),
}

# A script that belongs to one language here. Devanagari is Hindi unless Marathi words show.
_SCRIPTS = {
    "bn": re.compile(r"[ঀ-৿]"),
    "pa": re.compile(r"[਀-੿]"),
    "gu": re.compile(r"[઀-૿]"),
    "od": re.compile(r"[଀-୿]"),
    "ta": re.compile(r"[஀-௿]"),
    "te": re.compile(r"[ఀ-౿]"),
    "kn": re.compile(r"[ಀ-೿]"),
    "ml": re.compile(r"[ഀ-ൿ]"),
}
_DEVANAGARI = re.compile(r"[ऄ-हक़-य़]")
_LATIN = re.compile(r"[A-Za-z]")
_MARATHI = re.compile(r"(?<![ऀ-ॿ])(?:आहे|आहेत|आणि|नाही|तुम्ही|करा)(?![ऀ-ॿ])")

# The voices bulbul:v4-flash names for a language; languages without a female voice of their own
# use the default voice. Native speakers should check how each one sounds.
SPEAKERS = {
    "bn": "roopa_bn_conversational",
    "gu": "pooja_gu_conversational",
    "kn": "suchitra_kn_narration",
    "mr": "ishita_mr_conversational",
    "te": "kavitha_te_conversation",
}


def find_language(said: str) -> str | None:
    """The language code for a code or a language name, else None."""
    wanted = (said or "").strip().lower()
    if wanted in ALL_LANGUAGES:
        return wanted
    for code, names in _NATIVE_NAMES.items():
        if wanted in names:
            return code
    return None


def language_name(code: str) -> str:
    if code in EXTRA_LANGUAGES:
        return EXTRA_LANGUAGES[code][0]
    return {
        "en": "simple Indian English",
        "hi": "everyday Hindi in Devanagari script",
        "hinglish": "Hinglish (Hindi grammar with common English words, in Roman letters)",
    }.get(code, "simple Indian English")


def speech_tag(code: str) -> str:
    """The Sarvam language tag the voice is given."""
    if code in EXTRA_LANGUAGES:
        return EXTRA_LANGUAGES[code][1]
    return "hi-IN"


def source_language(text: str) -> str:
    """The language a piece of text (a document) is written in: its most used script."""
    counts = {code: len(rx.findall(text)) for code, rx in _SCRIPTS.items()}
    counts["hi"] = len(_DEVANAGARI.findall(text))
    counts["latin"] = len(_LATIN.findall(text))
    best = max(counts, key=counts.get)
    if not counts[best]:
        return "en"
    if best == "hi" and _MARATHI.search(text):
        return "mr"
    if best == "latin":
        return "hinglish" if detect_language(text[:2000]) == "hinglish" else "en"
    return best


def needs_translation(source: str, target: str) -> bool:
    """Hindi and Hinglish are the same spoken language; anything else that differs is translated."""
    hindi = {"hi", "hinglish"}
    return source != target and not (source in hindi and target in hindi)


def next_language(text: str, current: str, tally: LanguageTally, stt_language: str | None = None) -> str:
    """The language to reply in. An extra language stays until another one is asked for."""
    asked = requested_language(text)
    if asked:
        return asked
    for code, rx in _SCRIPTS.items():
        if rx.search(text):
            return code
    if current in EXTRA_LANGUAGES:
        return current
    return tally.reply_language(text, current, stt_language)
