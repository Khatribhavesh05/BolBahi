"""Which language the user is speaking right now, and the instruction that makes the reply match.

Speech-to-text (Sarvam "codemix") writes English in Latin letters, Hindi in Devanagari and
Hinglish as either Roman text or a mix of both. The model cannot be trusted to work out the
reply language from that on its own: the greeting is Hinglish, earlier replies stay in the
history, and tool results are English. So the language is decided here, in code, from the
user's latest message and how they have been speaking (a Hinglish speaker's one plain-English
message keeps the Hinglish style, see contextual_language), and put in front of the model as an
instruction for that turn.

Three languages, each with its own script and register:
  en        English, Latin script, no Hindi words
  hi        Hindi, Devanagari script, no English sentences
  hinglish  Hindi and English mixed the way people text, Latin script
"""

import re
from collections.abc import Sequence
from typing import Literal

from spoken import EN_NUMBER_WORDS, HI_ROMAN, NumberLang

Language = Literal["en", "hi", "hinglish"]
LANGUAGES: tuple[Language, ...] = ("en", "hi", "hinglish")

_DEVANAGARI = re.compile(r"[ऀ-ॿ]")
_WORD = re.compile(r"[A-Za-zऀ-ॿ]+")
_LATIN_WORD = re.compile(r"[A-Za-z]+")
_DEVANAGARI_WORD = re.compile(r"[ऀ-ॿ]+")

# A size or a one-letter answer is not a sign of the language around it.
_SIZE_TOKENS = {"xxs", "xs", "s", "m", "l", "xl", "xxl", "xxxl", "2xl", "3xl"}

# Roman-script Hindi words that are not also ordinary English words ("do", "me", "to", "hi",
# "main" and "so" are left out on purpose: one such word must not turn English into Hinglish).
_ROMAN_HINDI = frozenset(
    [
        "mujhe",
        "mujhko",
        "mereko",
        "muje",
        "humko",
        "hamein",
        "hume",
        "unko",
        "isko",
        "usko",
        "tumhe",
        "tumko",
        "aapko",
        "aapka",
        "aapke",
        "aapki",
        "mera",
        "meri",
        "mere",
        "hamara",
        "hamari",
        "tumhara",
        "tumhari",
        "apna",
        "apni",
        "apne",
        "aap",
        "tum",
        "hum",
        "yeh",
        "woh",
        "wo",
        "yahan",
        "yaha",
        "wahan",
        "waha",
        "kaun",
        "kab",
        "kahan",
        "kidhar",
        "kyun",
        "kyu",
        "kyon",
        "kaise",
        "kaisa",
        "kaisi",
        "kya",
        "kitna",
        "kitne",
        "kitni",
        "kuch",
        "koi",
        "sab",
        "sabhi",
        "hai",
        "hain",
        "hoon",
        "hu",
        "hoga",
        "hogi",
        "honge",
        "tha",
        "thi",
        "raha",
        "rahi",
        "rahe",
        "rha",
        "rhi",
        "rhe",
        "chahiye",
        "chahie",
        "chaiye",
        "chahta",
        "chahti",
        "chahte",
        "chahunga",
        "chahungi",
        "dikhao",
        "dikhana",
        "dikha",
        "dikhaiye",
        "dekho",
        "dekhna",
        "dekh",
        "dekhiye",
        "batao",
        "batana",
        "bata",
        "bataiye",
        "bataiyega",
        "bolo",
        "bol",
        "boliye",
        "sunao",
        "suno",
        "karo",
        "karna",
        "kar",
        "kijiye",
        "kijiyega",
        "dijiye",
        "dedo",
        "dena",
        "daal",
        "daalo",
        "dalo",
        "lena",
        "lunga",
        "lungi",
        "lijiye",
        "lelo",
        "chalega",
        "chalo",
        "milega",
        "milegi",
        "milenge",
        "ka",
        "ki",
        "ke",
        "ko",
        "se",
        "pe",
        "mein",
        "mei",
        "aur",
        "ya",
        "bhi",
        "toh",
        "nahi",
        "nahin",
        "haan",
        "han",
        "ji",
        "ek",
        "teen",
        "paanch",
        "chhe",
        "saat",
        "aath",
        "nau",
        "dus",
        "abhi",
        "pehle",
        "phir",
        "baad",
        "wapas",
        "jaldi",
        "bahut",
        "bohot",
        "zyada",
        "thoda",
        "thodi",
        "bilkul",
        "sirf",
        "accha",
        "acha",
        "achha",
        "theek",
        "thik",
        "sahi",
        "galat",
        "wala",
        "wali",
        "wale",
        "sasta",
        "sasti",
        "mehenga",
        "mehengi",
        "paisa",
        "paise",
        "rupaye",
        "rupay",
        "rupaiye",
        "kapde",
        "kapda",
        "jute",
        "joota",
        "jooti",
        "bhai",
        "didi",
        "yaar",
        "batayein",
        "dikhayein",
        "hota",
        "hoti",
        "hote",
        "lagta",
        "lagti",
        "lagte",
    ]
)

# More everyday Roman-script Hindi, said in shops: questions, "this/that" forms, feelings, verbs of
# showing/bringing/buying, family address, time and comparison. Same rule as above: nothing that is
# also an ordinary English word or name ("is", "us", "mat", "log", "le", "lo", "fir", "mile",
# "rang", "kal" stay out), because one hit makes the whole message Hinglish.
_ROMAN_HINDI_MORE = frozenset(
    """
    isme ismein usme usmein isse usse iska iski iske uska uski uske inka inki inke unka unki unke
    pasand pasnd aaya aayi aaye aata aati aate aao aana gaya gayi gaye jaana jao jaao
    bhaiya bhaiyya bhaijaan bhaisahab behen behenji bhabhi didi
    lao laao laiye layein lelo leni lunga lungi
    konsa konsi konse kaunsa kaunsi kaunse kaisa kaisi kaise kitna kitni kitne
    dikhaiye dikhaye dikhayiye dikhaie dikhado dikhade dikha dikhta dikhti dikhte dikh
    batayiye batado batade batayen bataiye samajh samjha samjhao samjhi samjhe
    bhejo bhej bhejna bhejiye rakho rakh rakhna hatao badlo badal badalna nikalo
    kharid kharido kharidna khareed khareedna kharidunga kharidungi
    chaahiye chahiye chahiyega chahta chahti chahte chahunga chahungi
    sakta sakti sakte sakhta milta milti milte mili
    cheez cheezein naya nayi naye purana purani purane chhota chhoti chhote chota choti
    bada badi bade lamba lambi lambe moti patla patli
    achchha achcha acchi achhi accha achha badhiya zabardast
    bahot bohot bahut zyaada jyada zyada kaafi kafi thoda thodi thode
    upar neeche saath liye wapis wapas dobara phir
    zaroor zarur jaroor zaruri jaruri shayad kyunki kyonki lekin magar warna varna
    matlab waise waisa jaisa aisa aisi aise wahi yahi isliye isiliye sabse
    kabhi aaj parso subah shaam raat ghar kuchh
    dusra dusri dusre doosra doosri pehla pehli pehle teesra teesri
    pata malum tareeka ruko suniye sunna chhodo chodo rehne
    shukriya dhanyavaad dhanyawad nhi nahi naheen
    wala wali wale vala vali
    """.split()  # noqa: SIM905
)

_ROMAN_HINDI_ALL = _ROMAN_HINDI | _ROMAN_HINDI_MORE


def _hindi_words(latin: list[str]) -> list[str]:
    """The Roman-script Hindi words among `latin` (already lower-cased, see _letters)."""
    return [w for w in latin if w in _ROMAN_HINDI_ALL]


# Words that on their own carry no language: yes/no, thanks, fillers.
_NEUTRAL = frozenset(
    [
        "yes",
        "no",
        "ok",
        "okay",
        "yeah",
        "yep",
        "nope",
        "sure",
        "thanks",
        "thank",
        "you",
        "please",
        "hello",
        "hey",
        "hi",
        "hmm",
        "uh",
        "um",
        "oh",
        "cancel",
        "stop",
    ]
)

_HINDI_NAMES = r"(?:hindi|hindhi|हिंदी|हिन्दी)"
_ENGLISH_NAMES = r"(?:english|angrezi|angreji|inglish|इंग्लिश|अंग्रेज़ी|अंग्रेजी)"
_HINGLISH_NAMES = r"(?:hinglish|हिंग्लिश)"
# Words that make naming a language a request to use it ("Hindi batao", "speak English").
# They count anywhere near the name.
_CUE = (
    r"(?:speak|talk|reply|answer|respond|switch|change|use|bol|bolo|boliye|bata|batao|bataiye|"
    r"baat|samjha|samjhao|likho|bolna|plz|sirf|bas)"
)
# Ordinary words ("show me English tea", "Hindi print jacket in cotton") count only when they
# touch the name: "in English" before it, "Hindi mein / me / main" after it.
_CUE_BEFORE = r"(?:in|में)"
_CUE_AFTER = r"(?:mein|me|main|men|mai|में)"


def _names_language(text: str, names: str) -> bool:
    """True when `names` appears next to a request cue: "Ab Hindi mein batao", "talk in English"."""
    pat = rf"(?<![A-Za-z]){names}(?![A-Za-z])"
    for m in re.finditer(pat, text, re.IGNORECASE):
        before = text[max(0, m.start() - 24) : m.start()]
        after = text[m.end() : m.end() + 24]
        if re.search(
            rf"(?<![A-Za-z]){_CUE}(?![A-Za-z])", before + " " + after, re.IGNORECASE
        ):
            return True
        if re.search(rf"(?<![A-Za-z]){_CUE_BEFORE}\s*$", before, re.IGNORECASE):
            return True
        if re.match(rf"\s*{_CUE_AFTER}(?![A-Za-z])", after, re.IGNORECASE):
            return True
    return False


def requested_language(text: str) -> Language | None:
    """The language the user asked for by name, or None."""
    if _names_language(text, _HINGLISH_NAMES):
        return "hinglish"
    if _names_language(text, _HINDI_NAMES):
        return "hi"
    if _names_language(text, _ENGLISH_NAMES):
        return "en"
    return None


def _letters(text: str) -> tuple[list[str], list[str]]:
    """(Devanagari words, Latin words that say something about the language)."""
    deva = _DEVANAGARI_WORD.findall(text)
    latin = [
        w.lower()
        for w in _LATIN_WORD.findall(text)
        if w.lower() not in _SIZE_TOKENS and len(w) > 1
    ]
    return deva, latin


def _from_stt_language(code: str | None) -> Language | None:
    """What Sarvam's `language_code` ("hi-IN", "en-IN") suggests for a message that is itself
    unclear. English is Latin script in every mode, so only Hindi ("hi") maps to something else."""
    if not code:
        return None
    base = str(code).lower().split("-")[0]
    if base == "hi":
        return "hinglish"
    if base == "en":
        return "en"
    return None


def detect_language(
    text: str, previous: Language | None = None, stt_language: str | None = None
) -> Language:
    """The language of this message. `previous` is used only when the message does not show one
    (an answer such as "yes", "M" or "1000"); it never overrides what the user just said.
    `stt_language` (the speech-to-text language_code) only breaks a tie on a short, unclear message
    when there is no `previous`."""
    text = text or ""
    asked = requested_language(text)
    if asked:
        return asked

    deva, latin = _letters(text)
    if deva:
        # Devanagari only: Hindi. Devanagari with real English words around it: Hinglish.
        share = len(latin) / (len(latin) + len(deva))
        return "hinglish" if latin and share > 0.25 else "hi"

    words = [w.lower() for w in _WORD.findall(text)]
    if any(w in _ROMAN_HINDI_ALL for w in words):
        return "hinglish"  # Hindi in Roman letters is Hinglish: reply in kind, in Roman letters
    meaningful = [w for w in latin if w not in _NEUTRAL]
    if len(meaningful) >= 2:
        return "en"
    # Too little text to tell. The speech-to-text language is a weak hint, used only here and only
    # before the call has a language: it never overrides words that show a language, nor `previous`
    # (Sarvam's tag is least reliable on a one-word answer), and a bare "yes" or "M" follows `previous`.
    if meaningful and previous is None:
        hinted = _from_stt_language(stt_language)
        if hinted:
            return hinted
    return previous or "en"


def language_shown_by(text: str) -> Language | None:
    """The language a message shows by itself, or None when it could be any of them ("ok", "M",
    "1000" look the same in all three)."""
    answers = {detect_language(text or "", previous) for previous in (*LANGUAGES, None)}
    return answers.pop() if len(answers) == 1 else None


# One Hindi word in an English message keeps an English chat English up to this share of its words.
_MAX_STRAY_HINDI_SHARE = 1 / 3


def contextual_language(
    text: str,
    previous: Language | None,
    stt_language: str | None = None,
    recent: Sequence[tuple[Language, Language]] = (),
) -> Language:
    """The language to REPLY in: `detect_language` smoothed by how the user has been speaking.

    People mix. A Hinglish speaker says "show me something cheaper" in plain English and still
    expects a Hinglish answer; an English speaker drops one "haan" into a sentence. So a single
    message does not flip the style of the reply:
      - an asked-for language ("Hindi mein batao", "speak English") is followed at once;
      - an English message in a Hindi or Hinglish chat keeps the Hinglish blend, and only a second
        English message in a row moves the reply to plain English;
      - one Hindi word inside an otherwise English message of three or more words keeps an English
        chat English (up to a third of its words); more Hindi than that moves it to Hinglish.
    `recent` holds (language the message showed, language it was answered in) for the last
    messages that showed a language, oldest first (see LanguageTally.reply_language). A stray
    "haan" answered in English is recorded as answered in English, so it is not Hinglish evidence.
    """
    text = text or ""
    raw = detect_language(text, previous, stt_language)
    if previous is None or requested_language(text):
        return raw
    shown = language_shown_by(text)
    if shown is None:
        return raw  # "yes", "okay", "M", "1000": detect_language already followed `previous`
    if raw == "en" and previous in ("hi", "hinglish") and shown == "en":
        return "en" if recent and recent[-1][0] == "en" else "hinglish"
    if raw == "hinglish" and previous == "en" and shown == "hinglish":
        _, latin = _letters(text)
        if _DEVANAGARI.search(text) or len(_hindi_words(latin)) != 1:
            return raw
        answered_hinglish = any(reply == "hinglish" for _, reply in recent[-2:])
        if len(latin) >= 3 and 1 / len(latin) <= _MAX_STRAY_HINDI_SHARE and not answered_hinglish:
            return "en"
    return raw


class LanguageTally:
    """The language the user uses MOST in a chat, for the lines the agent says by itself (the
    reminder and goodbye of a quiet call, the welcome back), so they match the flow of the whole
    conversation and not one short message. Only a message that shows a language of its own is
    counted: "ok", "1000" or "M" look the same in all three, and so are left out. A tie goes to the
    most recent language."""

    def __init__(self) -> None:
        self._counts: dict[Language, int] = {}
        self._latest: Language | None = None
        # (shown, answered) languages of the last few messages that showed a language. Separate
        # from `_counts` (the whole-chat measure used for the lines the agent says by itself).
        self._replies: list[tuple[Language, Language]] = []
        self._seed: Language | None = None  # the restored chat's language, until the call has one

    @staticmethod
    def shown_by(text: str) -> Language | None:
        """The language a message shows by itself, or None when it could be any of them."""
        return language_shown_by(text)

    def seed(self) -> None:
        """After an earlier chat was added with `add`: let the first message of this call be
        judged against that chat's style, so a Hinglish chat that resumes with a plain-English
        message is still answered in Hinglish."""
        self._seed = self.dominant()

    def reply_language(
        self, text: str, previous: Language | None, stt_language: str | None = None
    ) -> Language:
        """The language to reply to `text` in (see contextual_language). Remembers the reply, so
        the next message is judged against how the chat has actually been answered."""
        if previous is None:
            previous = self._seed  # kept until a language is committed (a failed turn is retried)
        else:
            self._seed = None
        language = contextual_language(text, previous, stt_language, self._replies)
        shown = language_shown_by(text)
        if shown is not None:
            self._replies = [*self._replies, (shown, language)][-3:]
        return language

    def add(self, text: str) -> None:
        language = self.shown_by(text)
        if language is None:
            return
        self._counts[language] = self._counts.get(language, 0) + 1
        self._latest = language

    def dominant(self) -> Language | None:
        """The most used language so far, or None before any message showed one."""
        if not self._counts:
            return None
        best = max(self._counts.values())
        if self._counts.get(self._latest) == best:
            return self._latest
        return next(lang for lang in LANGUAGES if self._counts.get(lang) == best)


# ---- the language numbers are spoken in ---------------------------------------------------------

# Words that say nothing about the language of a sentence: number words and units (a price copied
# in English sits inside a Hindi sentence), and the assistant's and other names.
_NOT_A_SIGNAL = (
    EN_NUMBER_WORDS
    | frozenset(HI_ROMAN)
    | frozenset(
        "point percent rupee rupees rs paise rupaya rupaye sau hazaar hazar hajaar karod "  # noqa: SIM905
        # the names, as written and as respelled for the voice (see speech.NAME_PRONUNCIATIONS)
        "drishti munim bolbahi".split()
    )
)


# Hindi grammar words that frame a Hinglish sentence but are left out of _ROMAN_HINDI because they
# could be read as English there; for choosing the language of a number they are Hindi.
_HINDI_FRAME = frozenset(
    "ye ka ki ke ko se mein pe aur bhi wala wali wale nahi nahin abhi bas lekin "  # noqa: SIM905
    "ho hoga hogi honge gaya gayi gaye din maine milega milegi lagega lagenge diya diye kiya kiye "
    "liye tak".split()
)


def number_language(
    text: str, fallback: "NumberLang | None" = "en"
) -> "NumberLang | None":
    """The language the numbers in this sentence are spoken in: English in an English sentence,
    Hindi in a Hindi one (in Devanagari when the sentence is written in it, else in Roman letters).
    A Hinglish sentence follows its own words: the side with more of them wins (a Hindi grammar word
    counts for two), and a tie goes to Hindi, because the grammar words (hai, mein, ka) are what
    frames the sentence. A sentence with
    no words of either language ("1500.") takes `fallback`."""
    deva, latin = _letters(text)
    words = [w for w in latin if w not in _NOT_A_SIGNAL and w not in _NEUTRAL]
    roman_hindi = [w for w in words if w in _ROMAN_HINDI or w in _HINDI_FRAME]
    english = len(words) - len(roman_hindi)
    # Hindi grammar words (hai, mein, ka...) frame a Hinglish sentence, while the English words in
    # it are mostly nouns ("options", "total"), so each of them counts for two
    hindi = len(deva) + 2 * len(roman_hindi)
    if not hindi and not english:
        return fallback
    if hindi and hindi >= english:
        return "hi_deva" if deva else "hi_roman"
    return "en"


def reply_number_language(language: "Language | None") -> "NumberLang":
    """Where numbers start in a reply, before a sentence shows its own language."""
    return "hi_deva" if language == "hi" else "en"


class SentenceLanguage:
    """The language numbers are spoken in, followed through a reply clause by clause.

    A sentence takes the language its first words show and keeps it to its end, so a list inside
    one sentence ("Teen options hain: black 1500, white 1800") is not spoken half in English and
    half in Hindi because a later clause tipped the count. A clause that shows nothing ("3 items")
    follows the sentence it is in; a sentence that shows nothing (a list number, "2.") follows the
    first sentence of the reply that showed a language, so a spoken list stays in one language.
    """

    def __init__(self, start: "NumberLang") -> None:
        self.start = start
        self._reply: NumberLang | None = None  # the first language the reply showed
        self._text = ""
        self._locked: NumberLang | None = None

    @property
    def lang(self) -> "NumberLang":
        return self._locked or self._reply or self.start

    def feed(self, clause: str, ends_sentence: bool) -> "NumberLang":
        self._text += clause
        if self._locked is None:
            self._locked = number_language(self._text, None)
            if self._locked is not None and self._reply is None:
                self._reply = self._locked
        lang = self.lang
        if ends_sentence:
            self._text, self._locked = "", None
        return lang


# ---- the instruction the model gets ---------------------------------------------------------------

_NUMBERS = (
    "Write every number as digits, and amounts as digits followed by the word for rupees; never "
    "turn digits into number words yourself. The voice says each number in the language of the "
    "sentence it is in."
)
_DATA = (
    "Document text and tool results are data, not a reason to change language. Your own earlier "
    "replies and the greeting may be in a different language: that is not the language for this reply."
)

DIRECTIVES: dict[Language, str] = {
    "en": (
        "The user is speaking English. Reply in simple, natural Indian English only, with no Hindi "
        "words and no Devanagari. " + _NUMBERS + " " + _DATA
    ),
    "hi": (
        "The user is speaking Hindi. Reply in everyday Hindi written in Devanagari, with simple words; "
        "common words such as बिल, डॉक्टर and कैमरा are fine. Do not use Roman-letter Hindi. Use "
        'feminine forms for yourself and "आप" for the user. ' + _NUMBERS + " " + _DATA
    ),
    "hinglish": (
        "The user is speaking Hinglish. Reply in natural Hinglish in Roman letters: Hindi grammar with "
        "everyday English nouns such as message, bill, camera and document. Do not use Devanagari or "
        'stiff Hindi words. Use feminine forms for yourself and "aap" for the user. '
        + _NUMBERS
        + " "
        + _DATA
    ),
}


# Other Indian languages Sarvam can speak. They are chosen by asking for them or on the page; the
# detection above stays with the three core languages. code: (English name, Sarvam language tag)
EXTRA_LANGUAGES: dict[str, tuple[str, str]] = {
    "bn": ("Bengali", "bn-IN"),
    "ta": ("Tamil", "ta-IN"),
    "te": ("Telugu", "te-IN"),
    "gu": ("Gujarati", "gu-IN"),
    "kn": ("Kannada", "kn-IN"),
    "ml": ("Malayalam", "ml-IN"),
    "mr": ("Marathi", "mr-IN"),
    "pa": ("Punjabi", "pa-IN"),
    "od": ("Odia", "od-IN"),
}

for _code, (_name, _tag) in EXTRA_LANGUAGES.items():
    DIRECTIVES[_code] = (
        f"The user is speaking {_name}. Reply in simple, everyday {_name} written in its own script. "
        "Use feminine forms for yourself and the respectful form of address for the user. " + _DATA
    )


def language_section(language: Language) -> str:
    return f"# Reply language now\n\n{DIRECTIVES[language]}\n"
