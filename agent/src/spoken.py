# ruff: noqa: SIM905  (the word tables are kept as compact strings on purpose)
"""Prices as spoken words, computed in code.

LLMs slip on number words, so tool results carry the words and the prompt tells the model to
copy them rather than convert digits itself. The assistant's own price words are English; the
speech step (speech.py) turns numbers into the language of the sentence they are in, using the
`number_words` family below: English words in an English sentence, Hindi words (Roman letters or
Devanagari, to match the sentence) in a Hindi one.
"""

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Literal

# The language a number is spoken in: English, Hindi in Roman letters (Hinglish), or Hindi in
# Devanagari. Chosen per sentence (see language.number_language).
NumberLang = Literal["en", "hi_roman", "hi_deva"]

HI_ROMAN = (
    "shunya ek do teen chaar paanch chhah saat aath nau "
    "das gyaarah baarah terah chaudah pandrah solah satrah atharah unnees bees "
    "ikkees baaees teyees chaubees pachchees chhabbees sattaaees atthaaees untees tees "
    "ikatees battees taintees chauntees paintees chhattees saintees adtees untaalees chaalees "
    "ikataalees bayaalees taintaalees chauwaalees paintaalees chhiyaalees saintaalees adtaalees unchaas pachaas "
    "ikyaavan baavan tirpan chauvan pachpan chhappan sattaavan atthaavan unsath saath "
    "iksath baasath tirsath chaunsath painsath chhiyaasath sadsath adsath unhattar sattar "
    "ikahattar bahattar tihattar chauhattar pachhattar chhihattar satahattar athahattar unnaasi assi "
    "ikyaasi bayaasi tiraasi chauraasi pachaasi chhiyaasi sattaasi atthaasi navaasi nabbe "
    "ikyaanave baanave tiraanave chauraanave pachaanave chhiyaanave sattaanave atthaanave ninyanve"
).split()

HI_DEVANAGARI = (
    "शून्य एक दो तीन चार पाँच छह सात आठ नौ "
    "दस ग्यारह बारह तेरह चौदह पंद्रह सोलह सत्रह अठारह उन्नीस बीस "
    "इक्कीस बाईस तेईस चौबीस पच्चीस छब्बीस सत्ताईस अट्ठाईस उनतीस तीस "
    "इकतीस बत्तीस तैंतीस चौंतीस पैंतीस छत्तीस सैंतीस अड़तीस उनतालीस चालीस "
    "इकतालीस बयालीस तैंतालीस चौवालीस पैंतालीस छियालीस सैंतालीस अड़तालीस उनचास पचास "
    "इक्यावन बावन तिरपन चौवन पचपन छप्पन सत्तावन अट्ठावन उनसठ साठ "
    "इकसठ बासठ तिरसठ चौंसठ पैंसठ छियासठ सड़सठ अड़सठ उनहत्तर सत्तर "
    "इकहत्तर बहत्तर तिहत्तर चौहत्तर पचहत्तर छिहत्तर सतहत्तर अठहत्तर उनासी अस्सी "
    "इक्यासी बयासी तिरासी चौरासी पचासी छियासी सत्तासी अट्ठासी नवासी नब्बे "
    "इक्यानवे बानवे तिरानवे चौरानवे पंचानवे छियानवे सत्तानवे अट्ठानवे निन्यानवे"
).split()

_EN_ONES = (
    "zero one two three four five six seven eight nine ten eleven twelve thirteen "
    "fourteen fifteen sixteen seventeen eighteen nineteen"
).split()
_EN_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

assert len(HI_ROMAN) == 100 and len(HI_DEVANAGARI) == 100


def _en_below_100(n: int) -> str:
    if n < 20:
        return _EN_ONES[n]
    tens, ones = divmod(n, 10)
    return _EN_TENS[tens] + (f" {_EN_ONES[ones]}" if ones else "")


def _indian_parts(n: int) -> tuple[int, int, int, int, int]:
    """Split into crore, lakh, thousand, hundred, and the last two digits."""
    crore, rest = divmod(n, 10_000_000)
    lakh, rest = divmod(rest, 100_000)
    thousand, rest = divmod(rest, 1000)
    hundred, last = divmod(rest, 100)
    return crore, lakh, thousand, hundred, last


def _hindi(
    n: int, words: list[str], hundred: str, thousand: str, lakh: str, crore: str
) -> str:
    if n == 0:
        return words[0]
    cr, lk, th, hu, last = _indian_parts(n)
    out: list[str] = []
    if cr:
        out += [words[cr], crore]
    if lk:
        out += [words[lk], lakh]
    if th:
        out += [words[th], thousand]
    if hu:
        out += [words[hu], hundred]
    if last:
        out.append(words[last])
    return " ".join(out)


def hindi_roman(n: int) -> str:
    """2499 -> 'do hazaar chaar sau ninyanve' (Hindi in Roman letters)."""
    return _hindi(_check(n), HI_ROMAN, "sau", "hazaar", "lakh", "karod")


def hindi_devanagari(n: int) -> str:
    """2499 -> 'दो हज़ार चार सौ निन्यानवे'."""
    return _hindi(_check(n), HI_DEVANAGARI, "सौ", "हज़ार", "लाख", "करोड़")


def english(n: int) -> str:
    """2499 -> 'two thousand four hundred ninety nine'."""
    n = _check(n)
    if n == 0:
        return "zero"
    cr, lk, th, hu, last = _indian_parts(n)
    out: list[str] = []
    if cr:
        out.append(f"{_en_below_100(cr)} crore")
    if lk:
        out.append(f"{_en_below_100(lk)} lakh")
    if th:
        out.append(f"{_en_below_100(th)} thousand")
    if hu:
        out.append(f"{_en_below_100(hu)} hundred")
    if last:
        out.append(_en_below_100(last))
    return " ".join(out).replace("-", " ")


def _check(n: float) -> int:
    value = int(Decimal(str(n)).quantize(Decimal(1), rounding=ROUND_HALF_UP))
    if not 0 <= value < 1_000_000_000:
        raise ValueError(f"amount out of range: {n}")
    return value


def _split_money(amount: float) -> tuple[int, int]:
    """12.5 -> (12, 50). Rounds to paise half up, so the words match a 2-decimal display."""
    try:
        paise = int(
            Decimal(str(amount)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP) * 100
        )
    except InvalidOperation as e:
        raise ValueError(f"not an amount: {amount!r}") from e
    if not 0 <= paise < 1_000_000_000 * 100:
        raise ValueError(f"amount out of range: {amount}")
    return divmod(paise, 100)


def percent_say(value: float) -> dict[str, str]:
    """A whole percent as English words, the same copy-not-convert pattern as price_say: a
    discount percent has no pre-rendered words of its own, so the model is left to spell out the
    digit itself and sometimes does that in Hindi words even mid-Hindi-reply (e.g. "chauhattar
    percent" instead of "seventy four percent")."""
    return {"english": f"{english(_check(value))} percent"}


def price_say(amount: float) -> dict[str, str]:
    """A rupee amount as English words, the one form the assistant speaks in every language.

    Whole amounts say rupees only. An amount with paise says both ("... rupees and
    fifteen paise"), so a total shown as 3,562.15 is never spoken as 3,562. The result keeps
    the {"english": ...} shape so callers read the same key; the Hindi forms are gone from what
    the model sees, so it cannot pick one (hindi_roman and hindi_devanagari remain as helpers).
    """
    rupees, paise = _split_money(amount)
    unit = "rupee" if rupees == 1 else "rupees"
    if paise == 0:
        return {"english": f"{english(rupees)} {unit}"}
    en_paise = f"{english(paise)} paise"
    if rupees == 0:
        return {"english": en_paise}
    return {"english": f"{english(rupees)} {unit} and {en_paise}"}


# ---- numbers in the language of the sentence ---------------------------------------------------

_HI_UNITS_WORDS: dict[str, tuple[str, str, str, str, str]] = {
    # lang -> (rupee, rupees, paise, and, percent)
    "hi_roman": ("rupaya", "rupaye", "paise", "aur", "pratishat"),
    "hi_deva": ("रुपया", "रुपये", "पैसे", "और", "प्रतिशत"),
}
_HI_POINT = {"hi_roman": "dashamlav", "hi_deva": "दशमलव"}
_HI_PLUS = {"hi_roman": "plus", "hi_deva": "प्लस"}
_MAX_WORDS = 1_000_000_000


def is_hindi(lang: NumberLang) -> bool:
    return lang != "en"


def number_words(n: int, lang: NumberLang = "en") -> str:
    """A whole number as words in `lang`; past what the tables cover it is read digit by digit."""
    if not 0 <= n < _MAX_WORDS:
        return digit_words(str(abs(n)), lang)
    if lang == "hi_roman":
        return hindi_roman(n)
    if lang == "hi_deva":
        return hindi_devanagari(n)
    return english(n)


def digit_words(text: str, lang: NumberLang = "en") -> str:
    """Each digit of `text` as a word, anything else (a letter of a code, a space) kept as it is:
    '4091' -> 'four zero nine one'."""
    table = {"en": _EN_ONES, "hi_roman": HI_ROMAN, "hi_deva": HI_DEVANAGARI}[lang]
    out: list[str] = []
    for ch in text:
        if ch.isascii() and ch.isdigit():
            out.append(table[int(ch)])
        elif ch == " ":
            continue
        else:
            out.append(ch)
    return " ".join(out)


def decimal_words(whole: str, frac: str | None, lang: NumberLang = "en") -> str:
    """'4', '2' -> 'four point two'; the digits after the point are read one by one."""
    words = number_words(int(whole), lang)
    if frac:
        point = "point" if lang == "en" else _HI_POINT[lang]
        words += f" {point} {digit_words(frac, lang)}"
    return words


def percent_words(whole: str, frac: str | None, lang: NumberLang = "en") -> str:
    unit = "percent" if lang == "en" else _HI_UNITS_WORDS[lang][4]
    return f"{decimal_words(whole, frac, lang)} {unit}"


def money_words(amount: float, lang: NumberLang = "en") -> str:
    """A rupee amount as words in `lang` (English: exactly price_say's words)."""
    if lang == "en":
        return price_say(amount)["english"]
    rupee, rupees, paise_word, and_word, _pct = _HI_UNITS_WORDS[lang]
    whole, paise = _split_money(amount)
    unit = rupee if whole == 1 else rupees
    if paise == 0:
        return f"{number_words(whole, lang)} {unit}"
    spoken_paise = f"{number_words(paise, lang)} {paise_word}"
    if whole == 0:
        return spoken_paise
    return f"{number_words(whole, lang)} {unit} {and_word} {spoken_paise}"


def plus_word(lang: NumberLang = "en") -> str:
    return "plus" if lang == "en" else _HI_PLUS[lang]


def minus_word(lang: NumberLang = "en") -> str:
    return {"en": "minus", "hi_roman": "minus", "hi_deva": "माइनस"}[lang]


_HI_MONTHS = {
    "hi_roman": tuple(
        "janvari farvari march april mai joon julai agast sitambar aktoobar navambar disambar".split()
    ),
    "hi_deva": tuple(
        "जनवरी फ़रवरी मार्च अप्रैल मई जून जुलाई अगस्त सितंबर अक्टूबर नवंबर दिसंबर".split()
    ),
}
_EN_MONTHS = tuple(
    "January February March April May June July August September October November December".split()
)
_EN_ORDINALS = tuple(
    "first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth "
    "thirteenth fourteenth fifteenth sixteenth seventeenth eighteenth nineteenth twentieth "
    "twenty-first twenty-second twenty-third twenty-fourth twenty-fifth twenty-sixth "
    "twenty-seventh twenty-eighth twenty-ninth thirtieth thirty-first".split()
)


def date_words(month: int, day: int, lang: NumberLang = "en") -> str:
    """'3 December' as 'third December' (English) or '<tin> disambar' (Hindi)."""
    if lang == "en":
        return f"{_EN_ORDINALS[day - 1].replace('-', ' ')} {_EN_MONTHS[month - 1]}"
    return f"{number_words(day, lang)} {_HI_MONTHS[lang][month - 1]}"


# English number words back to a value, for a price the model copied in English into a Hindi
# sentence ("one thousand five hundred rupees" in a Hindi sentence is spoken in Hindi).
_EN_VALUES = {w: i for i, w in enumerate(_EN_ONES)} | {
    w: i * 10 for i, w in enumerate(_EN_TENS) if w != "_"
}
EN_NUMBER_WORDS = frozenset({*_EN_VALUES, "hundred", "thousand", "lakh", "crore"})


def english_words_value(words: list[str]) -> int | None:
    """['one', 'thousand', 'five', 'hundred'] -> 1500; None when the words are not a number."""
    total = current = 0
    for w in (w.lower() for w in words):
        if w == "hundred":
            current = (current or 1) * 100
        elif w in ("thousand", "lakh", "crore"):
            total += (current or 1) * {"thousand": 1000, "lakh": 100_000, "crore": 10_000_000}[w]
            current = 0
        elif w in _EN_VALUES:
            current += _EN_VALUES[w]
        else:
            return None
    return total + current if words else None
