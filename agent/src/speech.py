"""How text is spoken: pronunciation fixes applied to what goes to the voice, never to the data.

The model writes amounts, phone numbers, e-mail addresses, dates and abbreviations the way they are
written. A text-to-speech voice reads some of those badly. `speakable` rewrites them into words for
the voice only. It is wired in as a TTS text transform (see agent.py): the on-screen transcript and
the data are not touched.

Numbers are spoken in the language of the sentence they are in (see language.number_language).
An optional pronunciation file (`TTS_PRONUNCIATIONS`, JSON {"written": "spoken"}) adds entries.
"""

import json
import logging
import os
import re
from collections.abc import AsyncIterable, Callable
from pathlib import Path

from language import (
    EXTRA_LANGUAGES,
    Language,
    SentenceLanguage,
    number_language,
    reply_number_language,
)
from spoken import (
    EN_NUMBER_WORDS,
    HI_DEVANAGARI,
    HI_ROMAN,
    NumberLang,
    date_words,
    decimal_words,
    digit_words,
    english_words_value,
    minus_word,
    money_words,
    number_words,
    percent_words,
    plus_word,
)

logger = logging.getLogger("agent.speech")

# ---- contact details and identifiers ----------------------------------------------------

_EMAIL = re.compile(
    r"\b([A-Za-z0-9._%+-]{1,64})@([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){1,5})\b"
)
_DOMAIN = re.compile(
    r"(?<![@\w.])(?:https?://)?(?:www\.)?([A-Za-z0-9-]{1,63}(?:\.[A-Za-z0-9-]{1,63}){0,3})\.(com|in|co\.in|org|net)\b(/[^\s,;]{0,100})?"
)
# A phone number has the shape of one: an Indian mobile number (10 digits starting 6 to 9, with an
# optional +91 or 0), or a landline with its STD code. Dates, sizes and prices are not.
# (A full stop right after the number ends a sentence; one followed by a digit or letter does not.)
_MOBILE = re.compile(
    r"(?<![\w.:/+-])(\+?91[\s-]?|0)?([6-9]\d{4})[\s-]?(\d{5})(?![\w:/-]|\.\w)"
)
_LANDLINE = re.compile(r"(?<![\w.:/+-])(0\d{2,4})[\s-]?(\d{6,8})(?![\w:/-]|\.\w)")
# A toll-free number (1800 123 4567, 1800-123-4567) is read digit by digit like any phone number
_TOLL_FREE = re.compile(
    r"(?<![\w.:/+-])(1[89]00)[\s-]?(\d{3})[\s-]?(\d{3,4})(?![\w:/-]|\.\w)"
)
_PINCODE = re.compile(
    r"(?i)\b(pin\s?code|pin|पिन\s?कोड|पिन)(\W{0,6}|\s+(?:is|number|no\.?|hai|है|नंबर)\W{1,4})(\d{6}|\d{3}\s\d{3})(?!\d)"
)
# ₹ amounts the model wrote in digits. Not when a unit follows ("₹5 lakh", "Rs 2 crore", "₹5k"),
# which are spoken fine as written, and never a comma that only separates a list.
_AMOUNT = r"(\d{1,3}(?:,\d{2,3})+(?:\.\d{1,2})?|\d+(?:\.\d{1,2})?)"
_RUPEES = re.compile(
    rf"(?:₹|\bRs\.?)\s?{_AMOUNT}(?!\d)(?!\s?(?:lakhs?|lacs?|crores?|cr|k|thousand|million|billion)\b)(?![kKmM]\b)(?:/-)?"
)


def _dotted(part: str) -> str:
    return (
        part.replace(".", " dot ")
        .replace("_", " underscore ")
        .replace("-", " dash ")
        .replace("+", " plus ")
    )


def _digit_by_digit(text: str, lang: NumberLang) -> str:
    """The digits in an address are read one by one: it has to be typed by the listener."""
    return re.sub(r"\d+", lambda d: " " + digit_words(d.group(), lang) + " ", text)


def _email(m: re.Match[str], lang: NumberLang) -> str:
    return _digit_by_digit(f"{_dotted(m.group(1))} at {_dotted(m.group(2))}", lang)


def _domain(m: re.Match[str], lang: NumberLang) -> str:
    out = f"{_dotted(m.group(1))} dot {m.group(2).replace('.', ' dot ')}"
    if m.group(3):
        out += " slash " + " slash ".join(p for p in m.group(3).split("/") if p)
    return _digit_by_digit(out, lang)


def _mobile(m: re.Match[str], lang: NumberLang) -> str:
    prefix = (m.group(1) or "").strip(" -")
    spoken = f"{digit_words(m.group(2), lang)}, {digit_words(m.group(3), lang)}"
    if prefix.startswith("+"):
        return f"{plus_word(lang)} {digit_words(prefix[1:], lang)}, {spoken}"
    if prefix:
        return f"{digit_words(prefix, lang)}, {spoken}"
    return spoken


def _toll_free(m: re.Match[str], lang: NumberLang) -> str:
    return ", ".join(digit_words(m.group(i), lang) for i in (1, 2, 3))


def _landline(m: re.Match[str], lang: NumberLang) -> str:
    return f"{digit_words(m.group(1), lang)}, {digit_words(m.group(2), lang)}"


def _pincode(m: re.Match[str], lang: NumberLang) -> str:
    return f"{m.group(1)}{m.group(2)}{digit_words(m.group(3), lang)}"


def _rupees(m: re.Match[str], lang: NumberLang) -> str:
    try:
        return money_words(float(m.group(1).replace(",", "")), lang)
    except (ValueError, TypeError, KeyError):
        return f"{m.group(1)} rupees"


# ---- amounts written the Hindi way ---------------------------------------------------------------
# The voice is a Hindi voice (hi-IN): given "1500 rupaye", "१५०० रुपये" or "पंद्रह सौ रुपये" it says
# the amount in Hindi. The prompt asks for price_say.english; however the model writes a price, it
# is spoken in the language of its sentence: English words in an English sentence, Hindi words in a
# Hindi one. Only the way the amount is said changes, never the amount.

_DEVANAGARI_DIGITS = str.maketrans("०१२३४५६७८९", "0123456789")
_NOT_DEVANAGARI = r"(?![\u0900-\u097F])"
_RUPEE_WORD = (
    r"(?:rupees?|rupaye|rupaiye|rupay|rupiye|rs\b\.?|रुपये|रुपए|रुपया|रुपयों|रुपयें|रू|रु)"
)
_DIGITS_RUPEES = re.compile(
    rf"(?<![\w.,])(?<![\u0900-\u097F]){_AMOUNT}\s?{_RUPEE_WORD}{_NOT_DEVANAGARI}(?![A-Za-z])",
    re.IGNORECASE,
)

_HI_UNITS = {"सौ": 100, "sau": 100, "हज़ार": 1000, "हजार": 1000, "hazaar": 1000, "hazar": 1000,
             "hajaar": 1000, "लाख": 100000, "lakh": 100000,
             "करोड़": 10_000_000, "karod": 10_000_000}  # fmt: skip
_HI_VALUES = {w: i for i, w in enumerate(HI_DEVANAGARI)} | {
    w: i for i, w in enumerate(HI_ROMAN)
}
_HI_VALUES["शून्य"] = 0
_HI_NUMBER_WORD = "|".join(
    re.escape(w) for w in sorted({*_HI_VALUES, *_HI_UNITS}, key=len, reverse=True)
)
_HI_NUMBER_RUPEES = re.compile(
    rf"(?<![\w\u0900-\u097F])((?:(?:{_HI_NUMBER_WORD})(?![\w\u0900-\u097F])\s*){{1,12}})"
    rf"{_RUPEE_WORD}{_NOT_DEVANAGARI}(?![A-Za-z])",
    re.IGNORECASE,
)


def _hindi_words_value(words: list[str]) -> int | None:
    """Hindi number words as a value: ['pandrah', 'sau'] -> 1500, ['do', 'hazaar'] -> 2000."""
    total = current = 0
    for w in words:
        w = w.lower()
        if w in _HI_UNITS:
            unit = _HI_UNITS[w]
            if unit == 100:
                current = (current or 1) * 100
            else:
                total += (current or 1) * unit
                current = 0
        elif w in _HI_VALUES:
            current += _HI_VALUES[w]
        else:
            return None
    return total + current


def _digits_rupees(m: re.Match[str], lang: NumberLang) -> str:
    try:
        return money_words(float(m.group(1).replace(",", "")), lang)
    except (ValueError, TypeError, KeyError):
        return m.group(0)


_ENDS_IN_ENGLISH_NUMBER = re.compile(
    r"(?<![A-Za-z])(?:" + "|".join(sorted(EN_NUMBER_WORDS, key=len, reverse=True)) + r")[\s-]+$",
    re.IGNORECASE,
)


def _hindi_words_rupees(m: re.Match[str], lang: NumberLang) -> str:
    # "five lakh rupees": "lakh" is also a Hindi number word, but here it belongs to the English
    # number before it ("5 lakh rupees" was already taken whole by _NUMBER_UNIT_RUPEES)
    if _ENDS_IN_ENGLISH_NUMBER.search(m.string[: m.start()]):
        return m.group(0)
    value = _hindi_words_value(m.group(1).split())
    if value is None:
        return m.group(0)
    try:
        return money_words(value, lang)
    except ValueError:
        return m.group(0)


# A price or percent the model wrote in English words ("one thousand five hundred rupees", the
# words price_say hands over) inside a Hindi sentence is spoken in Hindi.
_EN_NUM = "|".join(sorted(EN_NUMBER_WORDS, key=len, reverse=True))
_EN_RUN = rf"((?:(?:{_EN_NUM})\b[\s-]*){{1,8}})"
_EN_WORDS_MONEY = re.compile(
    rf"(?<![\w-]){_EN_RUN}(rupees?|paise|percent)\b(?:\s+and\s+{_EN_RUN}paise\b)?",
    re.IGNORECASE,
)


def _english_words_money(m: re.Match[str], lang: NumberLang) -> str:
    first = english_words_value(re.findall(r"[A-Za-z]+", m.group(1)))
    unit = m.group(2).lower()
    if first is None:
        return m.group(0)
    if unit == "percent":
        return percent_words(str(first), None, lang)
    paise = english_words_value(re.findall(r"[A-Za-z]+", m.group(3))) if m.group(3) else 0
    if paise is None:
        return m.group(0)
    if unit == "paise":
        return money_words(first / 100, lang)
    try:
        return money_words(first + paise / 100, lang)
    except ValueError:
        return m.group(0)


_PERCENT_WORD = re.compile(
    r"(?<![\w.])(\d{1,3})(?:\.(\d{1,2}))?\s?(?:percent|pratishat|प्रतिशत|फ़ीसदी|फीसदी)"
    + _NOT_DEVANAGARI
    + r"(?![A-Za-z])",
    re.IGNORECASE,
)


# ---- numbers, in the language of the sentence --------------------------------------------------
# Each special rule fires on a clear shape (a percent sign, an ISO date, a rating "4.2 out of 5",
# a time). Any other number left in the sentence is then spoken as a number in the same language,
# so the voice never reads digits in a language of its own choosing.

_PERCENT = re.compile(r"(?<![\w.])(\d{1,3})(?:\.(\d{1,2}))?\s?%")
_ISO_DATE = re.compile(
    r"(?<![\d-])(?:20\d\d)-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])(?![\d-])"
)
_TIME = re.compile(r"(?<![\w.:])([01]?\d|2[0-3]):([0-5]\d)(?![\w:])")
# What is left: an integer (with Indian or Western commas) or a decimal that stands alone, not part
# of a code, a date written with slashes, an address or a name.
# A real thousands grouping (1,299 / 12,34,567) is one number; any other comma run ("28,30,32") is a
# list, read part by part. Not part of a code (WV-2045, 2045-BLK), an address, a date or a version.
_GROUPED = re.compile(r"\d{1,2}(?:,\d{2})*,\d{3}|\d{1,3}(?:,\d{3})+")
_BARE_RUN = re.compile(
    r"(?<![\w.,/:@#+])(?<![A-Za-z]-)(\d+(?:,\d+)*)(?:\.(\d+))?(?![\w/:@]|\.\d|,\d|-[A-Za-z])"
)
# a minus sign in front of a number: not the hyphen of a range (12-13) or a code
_MINUS = re.compile(r"(?<![\w.])-(?=\d)")


_RUPEE_UNIT = re.compile(
    r"(?:₹|\bRs\.?)\s?(\d+)(?:\.(\d+))?\s?(lakhs?|lacs?|crores?)\b", re.IGNORECASE
)
# "5 lakh rupees" / "5 lakh rupaye": the number and its unit, with the rupee word after them
_NUMBER_UNIT_RUPEES = re.compile(
    rf"(?<![\w.])(\d+)(?:\.(\d+))?\s?(lakhs?|lacs?|crores?)\s+{_RUPEE_WORD}{_NOT_DEVANAGARI}(?![A-Za-z])",
    re.IGNORECASE,
)
_NUMERIC_DATE = re.compile(
    r"(?<![\d/.-])(0?[1-9]|[12]\d|3[01])[-/.](0?[1-9]|1[0-2])[-/.]((?:19|20)\d\d)(?![\d/-])"
)


def _rupee_unit(m: re.Match[str], lang: NumberLang) -> str:
    """"₹2 crore", "Rs 5 lakh": the number is spoken in the sentence's language, the unit and
    "rupees" stay (an amount with a unit is not turned into one big number)."""
    rupees = "rupees" if lang == "en" else ("रुपये" if lang == "hi_deva" else "rupaye")
    return f"{decimal_words(m.group(1), m.group(2), lang)} {m.group(3).lower()} {rupees}"


def _numeric_date(m: re.Match[str], lang: NumberLang) -> str:
    """27-10-2025 (day, month, year) as 'twenty seventh October two thousand twenty five'."""
    return f"{date_words(int(m.group(2)), int(m.group(1)), lang)} {number_words(int(m.group(3)), lang)}"


def _percent(m: re.Match[str], lang: NumberLang) -> str:
    return percent_words(m.group(1), m.group(2), lang)


def _iso_date(m: re.Match[str], lang: NumberLang) -> str:
    return date_words(int(m.group(1)), int(m.group(2)), lang)


def _time(m: re.Match[str], lang: NumberLang) -> str:
    hour, minute = int(m.group(1)), int(m.group(2))
    if minute == 0:
        return number_words(hour, lang)
    if minute < 10:  # 9:05 is "nine oh five", not "nine five"
        oh = "oh" if lang == "en" else digit_words("0", lang)
        return f"{number_words(hour, lang)} {oh} {number_words(minute, lang)}"
    return f"{number_words(hour, lang)} {number_words(minute, lang)}"


def _one_number(whole: str, frac: str | None, lang: NumberLang) -> str:
    if len(whole) > 1 and whole.startswith("0"):
        # a leading zero is a code, not a quantity: read it digit by digit
        return digit_words(whole, lang) + (
            f" {decimal_words('0', frac, lang).split(' ', 1)[1]}" if frac else ""
        )
    if len(whole) > 7:
        # eight digits or more with no ₹ or unit is more likely an id than a quantity: digit by digit
        # (the fraction too)
        out = digit_words(whole, lang)
        return out + (f" {decimal_words('0', frac, lang).split(' ', 1)[1]}" if frac else "")
    return decimal_words(whole, frac, lang)


def _bare_number(m: re.Match[str], lang: NumberLang) -> str:
    run, frac = m.group(1), m.group(2)
    if _GROUPED.fullmatch(run):
        return _one_number(run.replace(",", ""), frac, lang)
    parts = run.split(",")
    spoken = [_one_number(p, None, lang) for p in parts[:-1]]
    spoken.append(_one_number(parts[-1], frac, lang))
    return ", ".join(spoken)


def _spoken_numbers(text: str, lang: NumberLang) -> str:
    text = _ISO_DATE.sub(lambda m: _iso_date(m, lang), text)
    text = _NUMERIC_DATE.sub(lambda m: _numeric_date(m, lang), text)
    text = _PERCENT.sub(lambda m: _percent(m, lang), text)
    text = _PERCENT_WORD.sub(lambda m: _percent(m, lang), text)
    return _TIME.sub(lambda m: _time(m, lang), text)


# ---- abbreviations -------------------------------------------------------------------------

_ABBREVIATIONS = {
    "UPI": "U P I", "OTP": "O T P", "KYC": "K Y C", "FAQ": "F A Q",
}  # fmt: skip
_ABBR = re.compile(r"(?<![\w-])(" + "|".join(_ABBREVIATIONS) + r")(?![\w-])")

# ---- waiting lines (never spoken) -----------------------------------------------------------

# "Ek second, dekhta hoon." as a whole first sentence of a reply. The prompt forbids it; this keeps
# it from being spoken if the model says it anyway. Only a sentence that is nothing but a waiting
# phrase is dropped: "One moment, I can confirm it is in stock." is an answer and is kept.
_LEADS = (
    "ek second", "ek minute", "ek pal", "ek moment", "ek sec", "one moment", "one second",
    "one sec", "just a moment", "just a second", "just a sec", "hold on", "wait a moment",
    "wait a second", "let me check", "let me see", "let me look", "ruko zara", "zara ruko", "ruko",
    "एक सेकंड", "एक सेकेंड", "एक मिनट", "एक पल", "एक मिनिट", "ज़रा रुकिए", "रुकिए", "ज़रा रुको",
)  # fmt: skip
_TAILS = (
    "dekhta hoon", "main dekhta hoon", "dekh raha hoon", "main dekh raha hoon",
    "check karta hoon", "main check karta hoon", "check kar raha hoon", "main check kar raha hoon",
    "let me check", "let me see", "i'll check", "i will check", "i'll see",
    "checking", "looking", "zara dekhta hoon", "dekhta hoon zara",
    "dekhti hoon", "main dekhti hoon", "dekh rahi hoon", "main dekh rahi hoon",
    "check karti hoon", "main check karti hoon", "check kar rahi hoon", "main check kar rahi hoon",
    "zara dekhti hoon", "dekhti hoon zara",
    "देखती हूँ", "मैं देखती हूँ", "चेक करती हूँ", "मैं चेक करती हूँ", "देख रही हूँ",
    "मैं देख रही हूँ", "चेक कर रही हूँ", "मैं चेक कर रही हूँ", "ज़रा देखती हूँ",
)  # fmt: skip
_WAITING = re.compile(
    r"^\s*(?:" + "|".join(re.escape(x) for x in _LEADS) + r")"
    r"(?:\s*[,;:-]?\s*(?:" + "|".join(re.escape(x) for x in _TAILS) + r"))?"
    r"\s*(?:[.?!।…]+\s*|$)",
    re.IGNORECASE,
)


def drop_waiting_line(text: str) -> str:
    """Remove a first sentence that is only "one moment" / "let me check". Leaves everything else
    as it is."""
    return _WAITING.sub("", text, count=1)


# ---- optional extra pronunciations ---------------------------------------------------------

_dictionary: list[tuple[re.Pattern[str], str]] | None = None


def load_pronunciations(path: str | None = None) -> list[tuple[re.Pattern[str], str]]:
    """Entries from the JSON file named by TTS_PRONUNCIATIONS ({"written": "spoken"}), longest
    first. A missing, unreadable or malformed file means no entries, never an error."""
    path = path if path is not None else os.environ.get("TTS_PRONUNCIATIONS")
    if not path:
        return []
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            raise ValueError("not an object")
    except (OSError, ValueError) as e:
        logger.warning("TTS_PRONUNCIATIONS ignored: %s", e)
        return []
    entries = [
        (k, v)
        for k, v in data.items()
        if isinstance(k, str) and isinstance(v, str) and k.strip()
    ]
    entries.sort(key=lambda kv: len(kv[0]), reverse=True)
    return [
        (re.compile(rf"(?<!\w){re.escape(k)}(?!\w)", re.IGNORECASE), v)
        for k, v in entries
    ]


def _custom(text: str) -> str:
    global _dictionary
    if _dictionary is None:
        _dictionary = load_pronunciations()
    for pattern, spoken in _dictionary:
        text = pattern.sub(
            lambda _m, spoken=spoken: spoken, text
        )  # not a template: no \1
    return text


# Written laughter is read out as strange syllables, and the voice laughs at nothing. It is
# never wanted in a call. Not inside an e-mail address or a domain ("haha@site.com",
# "hehe.com"), and the punctuation around it stays, so "Nice, haha. Shall I?" keeps its full stop.
_LAUGH = r"(?:(?:ha|he|hi|ho){2,}|(?:ha\s){1,}ha|lol|lmao|\u0939\u093e\s?\u0939\u093e(?:\s?\u0939\u093e)*|\u0939\u093e\u0939\u093e)"
_LAUGHTER = re.compile(
    rf"[ \t,]*(?<![\w@.-]){_LAUGH}(?![\w@-]|\.\w)[ \t,]*", re.IGNORECASE
)


def _without_laughter(text: str) -> str:
    text = _LAUGHTER.sub(
        lambda m: " " if m.start() or m.end() < len(text) else "", text
    )
    text = re.sub(r"[ \t]+([.,!?\u0964])", r"\1", text)
    return re.sub(r"^[ \t,]+", "", text)


# ---- the names: always said the same way, whatever the language -------------------------------
_RULES = (
    (_EMAIL, _email),
    (_DOMAIN, _domain),
    (_RUPEES, _rupees),
    (_DIGITS_RUPEES, _digits_rupees),
    (_NUMBER_UNIT_RUPEES, _rupee_unit),
    (_HI_NUMBER_RUPEES, _hindi_words_rupees),
    # after the Hindi-words rule, which would take "lakh rupees" for an amount of its own
    (_RUPEE_UNIT, _rupee_unit),
)
_PHONE_AND_ID_RULES = (
    (_MOBILE, _mobile),
    (_TOLL_FREE, _toll_free),
    (_LANDLINE, _landline),
    (_PINCODE, _pincode),
)


def _apply(rules, text: str, lang: NumberLang) -> str:
    for pattern, fn in rules:
        text = pattern.sub(lambda m, fn=fn: fn(m, lang), text)
    return text


def speakable(text: str, lang: NumberLang | None = None) -> str:
    """The text rewritten for a voice. Pure, and the same text always gives the same result.
    `lang` is the language numbers are spoken in; by default it is read from the text itself
    (see language.number_language)."""
    lang = lang or number_language(text)
    text = _without_laughter(text)
    # the pronunciation file's entries come first, on the text as it was written (so one for "501" still
    # finds its 501), before the built-in rules
    text = _custom(text)
    text = text.translate(_DEVANAGARI_DIGITS)
    text = _MINUS.sub(minus_word(lang) + " ", text)
    text = _apply(_RULES, text, lang)
    if lang != "en":
        text = _EN_WORDS_MONEY.sub(lambda m: _english_words_money(m, lang), text)
    text = _apply(_PHONE_AND_ID_RULES, text, lang)
    text = _spoken_numbers(text, lang)
    text = _ABBR.sub(lambda m: _ABBREVIATIONS[m.group(1)], text)
    text = _BARE_RUN.sub(lambda m: _bare_number(m, lang), text)
    return re.sub(r"[ \t]{2,}", " ", text)


# ---- as a TTS text transform ------------------------------------------------------------------

# The end of a sentence: not after an abbreviation ("Rs. 500", "No. 5"), and never after a colon,
# because a rewrite can need text on both sides of those ("pin: 411001"). Streamed pieces are
# held until a sentence (or a safe clause) is complete, so every rule sees the whole thing,
# whatever size the pieces arrive in.
_SENTENCE_END = re.compile(
    r"(?<!\bRs)(?<!\bNo)(?<!\bMr)(?<!\bMrs)(?<!\bDr)(?<!\bSt)(?<!\bvs)[.?!।…]+\s|\n"
)
_CLAUSE_END = re.compile(r",\s")
# A comma is not a place to cut right after a size ("M, L and XL") or after a word that a value
# follows ("pincode, 411001", "order number, 12345678").
_NO_CUT_BEFORE_COMMA = re.compile(
    r"(?i:(?<![\w-])(?:pin\s?code|pin))\s*,\s$"
)
# A very long stretch without a cut is cut at a space, so memory and time stay bounded (and a
# reply that never ends a sentence is still spoken).
MAX_HELD = 400


def _cut(buf: str, *, clauses: bool = True) -> int:
    """Where the finished part of a streamed reply ends (0: keep waiting). With `clauses`, a
    comma ends a part too (so a long sentence is spoken as it arrives) unless a rewrite could
    span it."""
    end = 0
    for m in _SENTENCE_END.finditer(buf):
        end = m.end()
    if clauses:
        for m in _CLAUSE_END.finditer(buf):
            if m.end() > end and not _NO_CUT_BEFORE_COMMA.search(buf[: m.end()]):
                end = m.end()
    if end:
        return end
    if len(buf) >= MAX_HELD:
        space = buf.rfind(" ", 0, MAX_HELD)
        return space + 1 if space > 0 else 0
    return 0


# The longest of the "do not cut after this word" shapes in _NO_CUT_BEFORE_COMMA, with room to spare
_COMMA_GUARD_WINDOW = 40


def _first_cut(buf: str) -> int:
    """Where the FIRST part of `buf` ends: the earliest sentence end or safe clause end (0: none).
    A reply streamed in tiny pieces is released at exactly these places, so judging a big chunk
    part by part gives the same result as the same text arriving a few characters at a time.
    Linear in the text: it stops at the first cut, and checks each comma against a short window
    of the text before it (the guard patterns are all shorter than the window)."""
    sentence = _SENTENCE_END.search(buf)
    limit = sentence.end() if sentence else len(buf)
    for m in _CLAUSE_END.finditer(buf, 0, limit):
        if not _NO_CUT_BEFORE_COMMA.search(
            buf, max(0, m.end() - _COMMA_GUARD_WINDOW), m.end()
        ):
            return m.end()
    return sentence.end() if sentence else 0


def _starts_like_waiting(buf: str) -> bool:
    """True while the start of a reply is, or could still become, a waiting phrase ("Ek sec...").
    A reply that has already gone another way is released at once, so it is not delayed."""
    norm = re.sub(r"\s+", " ", buf.lstrip().lower())
    if not norm:
        return True
    if len(norm) > 60:
        return False
    for lead in _LEADS:
        if lead.startswith(norm):  # still a prefix of a waiting phrase
            return True
        if norm.startswith(lead) and (
            len(norm) == len(lead) or not norm[len(lead)].isalpha()
        ):
            return True  # starts with a whole waiting phrase: wait for the sentence to decide
    return False


def _spoken(text: str, lang: NumberLang | None = None) -> str:
    """`speakable`, logging what the voice was given when that differs from what was written
    (debug level; this is how the real pipeline can be checked)."""
    out = speakable(text, lang)
    if out != text:
        logger.debug("tts text rewritten: %r -> %r", text, out)
    return out


async def _speak_pairs(
    text: AsyncIterable[str], start_lang: NumberLang = "en"
) -> AsyncIterable[tuple[str, str]]:
    """Streaming form of `speakable` (and `drop_waiting_line` on the first sentence); yields
    (written, spoken) for each piece.

    Pieces of a reply are held until a sentence or a safe clause is complete and then rewritten
    whole, so a value split across pieces (an e-mail, "Rs. 500", "pin: 411001") is still rewritten,
    and the output is the same for any chunking. A reply that does not start like a waiting
    phrase is released at its first comma or sentence end; one that does is held to the end of its
    first sentence, to decide whether that sentence is only a waiting phrase.
    """
    buf = ""
    first = True
    language = SentenceLanguage(start_lang)

    def speak(piece: str) -> str:
        # A piece can hold several clauses or sentences when it arrived in one chunk. They are
        # judged one by one, at the same places a reply streamed in small pieces is cut, so the
        # speech never depends on how the text happened to be chunked.
        out: list[str] = []
        while piece:
            end = _first_cut(piece) or len(piece)
            segment, piece = piece[:end], piece[end:]
            lang = language.feed(segment, bool(_ENDS_SENTENCE.search(segment)))
            out.append(_spoken(segment, lang))
        return "".join(out)

    async for chunk in text:
        buf += chunk
        end = _cut(buf, clauses=not (first and _starts_like_waiting(buf)))
        if not end:
            continue
        head, buf = buf[:end], buf[end:]
        if first:
            head = drop_waiting_line(head)
            first = False
        if head:
            yield head, speak(head)
    if buf:
        tail = drop_waiting_line(buf) if first else buf
        yield tail, speak(tail)


async def _speak_pieces(
    text: AsyncIterable[str], start_lang: NumberLang = "en"
) -> AsyncIterable[str]:
    async for _written, spoken in _speak_pairs(text, start_lang):
        yield spoken


# ---- optional length limit --------------------------------------------------------------------
# The prompt asks for short replies, but the voice must say everything the chat shows: cutting
# the spoken reply while the transcript kept the whole text left sentences, list items and
# the closing question unspoken. So by default nothing is dropped. An operator who wants a hard
# cap sets SPEAK_MAX_SENTENCES and/or SPEAK_MAX_CHARS; the voice then stops at a sentence end
# (the first sentence is always whole). Even then, anything said while a yes is being waited for
# and any piece that carries an order number, tracking number, phone number, e-mail address or
# pincode is never cut.
_ENDS_SENTENCE = re.compile(r"[.?!।…]+\s*$|\n\s*$")
_MUST_HEAR = (
    _EMAIL,
    _MOBILE,
    _LANDLINE,
    _PINCODE,
)


def _limit(name: str) -> int | None:
    """The cap set in the environment, or None (no cap) when unset or not a number."""
    try:
        return max(1, int(os.environ[name]))
    except (KeyError, ValueError):
        return None


def _sentences(spoken: str) -> list[str]:
    """Split spoken text after each sentence end. One streamed piece can hold several sentences,
    so the limit counts them here, not per piece."""
    out, start = [], 0
    for m in _SENTENCE_END.finditer(spoken):
        out.append(spoken[start : m.end()])
        start = m.end()
    if start < len(spoken):
        out.append(spoken[start:])
    return out


def make_speak_transform(
    waiting_for_yes: Callable[[], bool] = lambda: False,
    reply_language: Callable[[], "Language | None"] = lambda: None,
):
    """The TTS text transform: `_speak_pairs`, passing the whole reply through. Only when
    SPEAK_MAX_SENTENCES or SPEAK_MAX_CHARS is set does it stop at a sentence end (whichever limit
    comes first) and drop the rest. `waiting_for_yes()` is True while the user's yes is being
    waited for (an order, cancellation, return or list change was proposed): then nothing is cut.
    `reply_language()` is the language the reply is given in (the smoothed one, see
    language.contextual_language): the language numbers start in, until a sentence shows its own (see language.number_language)."""

    async def speak_transform(text: AsyncIterable[str]) -> AsyncIterable[str]:
        max_sentences = _limit("SPEAK_MAX_SENTENCES")
        max_chars = _limit("SPEAK_MAX_CHARS")
        # The number rewriting below knows English and Hindi only: other languages go to the voice
        # as written.
        if reply_language() in EXTRA_LANGUAGES:
            async for chunk in text:
                yield chunk
            return
        sentences = chars = 0
        capped = False
        async for written, spoken in _speak_pairs(
            text, reply_number_language(reply_language())
        ):
            if waiting_for_yes() or any(rx.search(written) for rx in _MUST_HEAR):
                yield spoken
                continue
            for part in _sentences(spoken):
                if capped:
                    continue
                yield part
                chars += len(part)
                if _ENDS_SENTENCE.search(part):
                    sentences += 1
                    if (max_sentences and sentences >= max_sentences) or (
                        max_chars and chars >= max_chars
                    ):
                        capped = True
                        logger.info(
                            "spoken reply cut at %d sentences, %d chars",
                            sentences,
                            chars,
                        )

    return speak_transform


speak_transform = make_speak_transform()
