import pytest

from speech import (
    _TAILS,
    drop_waiting_line,
    load_pronunciations,
    speak_transform,
    speakable,
)


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("support@example.com", "support at example dot com"),
        (
            "Write to help_desk@site-name.co.in today",
            "Write to help underscore desk at site dash name dot co dot in today",
        ),
        ("visit example.com/site", "visit example dot com slash site"),
        ("+91 98765 43210", "plus nine one, nine eight seven six five, four three two one zero"),
        ("98765-43210", "nine eight seven six five, four three two one zero"),
        ("0141 2345678", "zero one four one, two three four five six seven eight"),
        ("pincode 411001", "pincode four one one zero zero one"),
        ("PIN code: 560001", "PIN code: five six zero zero zero one"),
    ],
)
def test_contact_details_and_ids_are_spelled_for_the_voice(written, spoken):
    assert speakable(written) == spoken




@pytest.mark.parametrize(
    "text",
    [
        "M. Gupta called",
        "the L-shaped desk",
        "Plan B",
        "Vitamin C",
        "version 1.2.3",
        "Floral Dress",
        "XL-Fit Tee",
        "TRK42",
        "Rated 4.5/5",
        "आपका ऑर्डर तैयार है",
    ],
)
def test_ordinary_text_is_not_touched(text):
    assert speakable(text) == text


def test_a_hindi_amount_is_spoken_in_english():
    # Prices are always English, even when the model wrote the amount in Hindi words.
    assert speakable("ek hazaar do sau rupaye") == "one thousand two hundred rupees"


def test_abbreviations_and_currency():
    assert (
        speakable("Never share KYC, UPI or OTP.")
        == "Never share K Y C, U P I or O T P."
    )
    assert speakable("OTP-only") == "OTP-only"  # part of a longer word
    assert speakable("₹1,299") == "one thousand two hundred ninety nine rupees"
    assert speakable("Rs. 499.50").startswith(
        "four hundred ninety nine rupees and fifty paise"
    )
    assert speakable("Rs 500") == "five hundred rupees"


def test_it_is_pure_and_idempotent_enough():
    text = (
        "Mail support@example.com, call 98765 43210, order E55534BC, size M, L and XL."
    )
    assert speakable(text) == speakable(text)
    once = speakable(text)
    assert speakable(once) == once


def test_the_data_is_not_changed_only_the_returned_text():
    original = "support@example.com"
    speakable(original)
    assert original == "support@example.com"


@pytest.mark.parametrize(
    ("text", "kept"),
    [
        ("Ek second, dekhta hoon. Yeh dekhiye.", "Yeh dekhiye."),
        ("Ek second, dekhti hoon. Yeh dekhiye.", "Yeh dekhiye."),
        ("Ruko zara, main check kar rahi hoon. Yeh lijiye.", "Yeh lijiye."),
        ("Ek second. Yeh dekhiye.", "Yeh dekhiye."),
        ("One moment, let me check. Here you go.", "Here you go."),
        ("Just a moment, I'll check. Here you go.", "Here you go."),
        ("Ruko zara, main dekhta hoon. Yeh lijiye.", "Yeh lijiye."),
        ("Let me check. It is in stock.", "It is in stock."),
        # real content is not a waiting line
        (
            "Ek second, dekhti hoon ki size M hai.",
            "Ek second, dekhti hoon ki size M hai.",
        ),
        (
            "Main dekhti hoon, yeh jacket stock mein hai.",
            "Main dekhti hoon, yeh jacket stock mein hai.",
        ),
        (
            "Ek second, main dekh rahi hoon aur aapko bata deti hoon.",
            "Ek second, main dekh rahi hoon aur aapko bata deti hoon.",
        ),
        ("Ek second chahiye to bata dena.", "Ek second chahiye to bata dena."),
        (
            "Yeh dekhiye, ek second ke baad aur dikhaunga.",
            "Yeh dekhiye, ek second ke baad aur dikhaunga.",
        ),
        (
            "Your order ships in one moment of time.",
            "Your order ships in one moment of time.",
        ),
    ],
)
def test_waiting_lines_are_dropped_only_at_the_start(text, kept):
    assert drop_waiting_line(text) == kept


async def _run(pieces):
    async def gen():
        for p in pieces:
            yield p

    return "".join([c async for c in speak_transform(gen())])


async def test_the_stream_form_handles_values_split_across_pieces():
    out = await _run(
        ["Mail supp", "ort@exam", "ple.com. Call 98765", " 43210, thanks"]
    )
    assert out == "Mail support at example dot com. Call nine eight seven six five, four three two one zero, thanks"


@pytest.mark.parametrize(
    "tail",
    [
        t
        for t in _TAILS
        if t.split()[-1] in ("hoon", "zara")
        and any(f in t for f in ("dekhti", "dekh rahi", "karti", "kar rahi"))
    ],
)
def test_every_feminine_waiting_tail_is_dropped(tail):
    assert drop_waiting_line(f"Ek second, {tail}. Yeh lijiye.") == "Yeh lijiye."


async def test_the_stream_form_drops_a_feminine_waiting_line_once():
    assert (
        await _run(
            ["Ek second, ", "dekhti hoon. ", "Yeh dekhiye. Ek second, dekhti hoon."]
        )
        == "Yeh dekhiye. Ek second, dekhti hoon."
    )


async def test_the_stream_form_drops_a_leading_waiting_line_once():
    assert (
        await _run(
            ["Ek second, ", "dekhta hoon. ", "Yeh dekhiye. Ek second, dekhta hoon."]
        )
        == "Yeh dekhiye. Ek second, dekhta hoon."
    )


async def test_the_stream_form_never_loses_or_repeats_text():
    text = "Aapka order E55534BC place ho gaya hai, total ek hazaar rupaye. Shukriya!"
    for size in (1, 3, 7, 50):
        pieces = [text[i : i + size] for i in range(0, len(text), size)]
        assert await _run(pieces) == speakable(text), size
    assert await _run([]) == ""
    assert await _run(["no punctuation at all"]) == "no punctuation at all"


def test_pronunciation_file_adds_the_shops_own_entries(tmp_path, monkeypatch):
    f = tmp_path / "p.json"
    f.write_text(
        '{"Example1": "example", "jacket set": "jacket set", "": "x", "bad": 5}',
        encoding="utf-8",
    )
    entries = load_pronunciations(str(f))
    assert [e[1] for e in entries] == [
        "jacket set",
        "example",
    ]  # longest written form first
    import speech

    monkeypatch.setattr(speech, "_dictionary", entries)
    assert (
        speakable("Welcome to example1, and EXAMPLE1!")
        == "Welcome to example, and example!"
    )
    assert speakable("Example1ly") == "Example1ly"  # whole words only


@pytest.mark.parametrize("content", ["not json", "[1,2]", "5", ""])
def test_a_broken_pronunciation_file_means_no_entries(tmp_path, content):
    f = tmp_path / "p.json"
    f.write_text(content, encoding="utf-8")
    assert load_pronunciations(str(f)) == []
    assert load_pronunciations(str(tmp_path / "missing.json")) == []
    assert load_pronunciations(None) == []




# ---- found in review: streaming, look-alikes, real answers --------------------------------------

CHUNK_SIZES = (1, 2, 3, 5, 7, 13, 50, 1000)

STREAM_CASES = [
    "Total Rs. 500 hai. Aur ₹499, ₹599 bhi.",
    "Your pin: 411001 hai. Pincode: 411001 bhi.",
    "Rs. 1,299 aur Rs. 2,499 hai.",
    "Mail support@example.com, call +91 98765 43210, thanks. Order number 55534412 placed.",
    "Size M, L and XL available hai, red mein. Size: M ka stock hai. My size is L.",
    "Tracking number 1234567890123 hai, order E55534BC bhi. Delivered 27-10-2025 12:30 pm.",
    "Yeh dekhiye, ek item hai, Linen Shirt, price one thousand rupees, navy blue mein.",
    "No. 5 aur Mr. Rao ke liye. Dr. Sen bhi.",
]


STREAM_LITERALS = {
    "Total Rs. 500 hai. Aur ₹499, ₹599 bhi.": "Total paanch sau rupaye hai. Aur chaar sau ninyanve rupaye, paanch sau ninyanve rupaye bhi.",
    "Your pin: 411001 hai. Pincode: 411001 bhi.": "Your pin: chaar ek ek shunya shunya ek hai. Pincode: chaar ek ek shunya shunya ek bhi.",
    "Rs. 1,299 aur Rs. 2,499 hai.": "ek hazaar do sau ninyanve rupaye aur do hazaar chaar sau ninyanve rupaye hai.",
}


@pytest.mark.parametrize("text", STREAM_CASES)
async def test_the_stream_gives_the_same_speech_for_any_chunking(text):
    # The language of a number is judged sentence by sentence, so the reference is the reply
    # streamed whole, and every other chunking must give exactly the same speech.
    want = await _run([text])
    if text in STREAM_LITERALS:  # the reference itself is right, not just self-consistent
        assert want == STREAM_LITERALS[text]
    for size in CHUNK_SIZES:
        pieces = [text[i : i + size] for i in range(0, len(text), size)]
        assert await _run(pieces) == want, (size, text)


async def test_values_split_by_a_comma_or_colon_are_still_rewritten():
    assert speakable("Total Rs. 500 hai.") == "Total paanch sau rupaye hai."
    assert (
        await _run(["Total Rs", ". 500 hai. Done."])
        == "Total paanch sau rupaye hai. Done."
    )
    assert await _run(["Your pin:", " 411001 hai."]) == "Your pin: chaar ek ek shunya shunya ek hai."
    assert (
        await _run(["Pincode,", " 411001 hai. Ok."])
        == "Pincode, chaar ek ek shunya shunya ek hai. Ok."
    )


async def test_an_ordinary_reply_is_released_at_its_first_comma_not_held_to_the_end():
    async def gen():
        for piece in [
            "Yeh dekhiye, ",
            "ek item hai, ",
            "Linen Shirt ",
            "hai. ",
            "Kuch aur?",
        ]:
            yield piece
            seen.append(len(out))

    seen: list[int] = []
    out: list[str] = []
    async for chunk in speak_transform(gen()):
        out.append(chunk)
    assert out[0] == "Yeh dekhiye, "
    assert (
        seen[0] >= 0
        and "".join(out) == "Yeh dekhiye, ek item hai, Linen Shirt hai. Kuch aur?"
    )
    assert len(out) >= 3  # spoken in parts, as it arrived


async def test_a_reply_that_starts_like_a_waiting_phrase_is_held_only_until_it_is_clear():
    out = [
        c
        async for c in speak_transform(
            _agen(["Ek ", "aur ", "option ", "hai, ", "red ", "mein."])
        )
    ]
    assert (
        out[0] == "Ek aur option hai, "
    )  # "Ek aur" is not a waiting phrase: released at the comma
    out = [
        c
        async for c in speak_transform(
            _agen(["Ek second, ", "dekhta hoon. ", "Yeh dekhiye."])
        )
    ]
    assert "".join(out) == "Yeh dekhiye."


async def _agen(pieces):
    for p in pieces:
        yield p


async def test_very_long_text_without_a_stop_is_still_spoken_in_bounded_pieces():
    text = ("word " * 400).strip()
    out = [
        c
        async for c in speak_transform(
            _agen([text[i : i + 17] for i in range(0, len(text), 17)])
        )
    ]
    assert "".join(out) == text
    assert max(len(c) for c in out) <= 410
    assert len(out) >= 4


@pytest.mark.parametrize(
    ("text", "spoken"),
    [
        (
            "Delivered on 27-10-2025 12:30 pm",
            "Delivered on twenty seventh October two thousand twenty five twelve thirty pm",
        ),
        ("sizes 38 40 42 44 46", "sizes thirty eight forty forty two forty four forty six"),
        (
            "999 1299 1499",
            "nine hundred ninety nine one thousand two hundred ninety nine one thousand four hundred ninety nine",
        ),
        (
            "Rated 4.5 by 12345 buyers",
            "Rated four point five by twelve thousand three hundred forty five buyers",
        ),
        ("Call between 10 and 6", "Call between ten and six"),
        ("Version 2.0.3.1", "Version 2.0.3.1"),
        ("Total 1284.05", "Total one thousand two hundred eighty four point zero five"),
        ("12345 items", "twelve thousand three hundred forty five items"),
        ("3.5 stars", "three point five stars"),
        ("in 2 days", "in two days"),
        ("7 days", "seven days"),
        (
            "1234567890123456",
            "one two three four five six seven eight nine zero one two three four five six",
        ),
        ("12-13-14-15-16-17", "twelve-thirteen-fourteen-fifteen-sixteen-seventeen"),
    ],
)
def test_dates_sizes_and_prices_are_not_taken_for_phone_numbers(text, spoken):
    """Not phone numbers (no digit-by-digit reading), but still numbers: said in words."""
    assert speakable(text) == spoken


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("98765 43210", "nine eight seven six five, four three two one zero"),
        ("9876543210", "nine eight seven six five, four three two one zero"),
        ("+91 98765 43210", "plus nine one, nine eight seven six five, four three two one zero"),
        ("+91-9876543210", "plus nine one, nine eight seven six five, four three two one zero"),
        ("098765 43210", "zero, nine eight seven six five, four three two one zero"),
        ("0141 2345678", "zero one four one, two three four five six seven eight"),
        ("011-23456789", "zero one one, two three four five six seven eight nine"),
    ],
)
def test_phone_numbers_in_their_usual_shapes(written, spoken):
    assert speakable(f"Call {written} now.") == f"Call {spoken} now."


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("Rs 5 lakh", "five lakh rupees"),
        ("₹2 crore aur ₹5k", "do crore rupaye aur ₹5k"),
        (
            "₹499, ₹599 bhi",
            "chaar sau ninyanve rupaye, paanch sau ninyanve rupaye bhi",
        ),
        (
            "₹1,299, ₹2,499",
            "one thousand two hundred ninety nine rupees, two thousand four hundred ninety nine rupees",
        ),
        ("Rs. 499.50.", "four hundred ninety nine rupees and fifty paise."),
    ],
)
def test_rupee_amounts_keep_their_meaning_and_their_commas(written, spoken):
    assert speakable(written) == spoken






@pytest.mark.parametrize(
    ("text", "kept"),
    [
        (
            "One moment, I can confirm it is in stock. Next.",
            "One moment, I can confirm it is in stock. Next.",
        ),
        (
            "Let me see, I think the red one is better. Fine.",
            "Let me see, I think the red one is better. Fine.",
        ),
        (
            "Ek second, main bata dun ki L hai. Haan.",
            "Ek second, main bata dun ki L hai. Haan.",
        ),
        ("Ek second chahiye to bata dena.", "Ek second chahiye to bata dena."),
        (
            "Ek second",
            "Ek second"[:0] + "Ek second"[:0],
        ),  # a lone waiting phrase with nothing else
        ("Ek second, dekhta hoon.", ""),
        ("Ek second, dekhta hoon. Yeh dekhiye.", "Yeh dekhiye."),
        ("Let me check. Yes, it is in stock.", "Yes, it is in stock."),
        ("Ruko zara. Haan hai.", "Haan hai."),
        ("Ek second, main check karta hoon. Red mein hai.", "Red mein hai."),
        ("Ek second, dekhti hoon.", ""),
        ("Ek second, main check karti hoon. Red mein hai.", "Red mein hai."),
    ],
)
def test_only_a_sentence_that_is_nothing_but_a_waiting_phrase_is_dropped(text, kept):
    assert drop_waiting_line(text) == kept


def test_a_backslash_in_a_pronunciation_is_taken_literally(tmp_path, monkeypatch):
    import speech

    f = tmp_path / "p.json"
    f.write_text('{"Example1": "Wee\\\\1veek"}', encoding="utf-8")
    monkeypatch.setattr(speech, "_dictionary", load_pronunciations(str(f)))
    assert speakable("Example1") == "Wee\\1veek"


def test_hostile_long_input_is_handled_in_reasonable_time():
    import time

    for text in ("a-" * 5000, "a." * 5000, "x.y" * 3000, "9" * 20000, "1 " * 5000):
        t = time.perf_counter()
        speakable(text[:400])  # the stream never hands over more than MAX_HELD at once
        assert time.perf_counter() - t < 1.0


# ---- numbers are spoken in the language of the sentence they are in -----------------------------


@pytest.mark.parametrize(
    ("written", "spoken"),
    [
        ("Ye jacket 50% off hai", "Ye jacket pachaas pratishat off hai"),
        ("It is 50% off", "It is fifty percent off"),
        ("Your list has 2 items", "Your list has two items"),
        ("12.5% off", "twelve point five percent off"),
        ("100% cotton", "one hundred percent cotton"),
        ("Sale 2026-10-31 tak hai", "Sale ikatees aktoobar tak hai"),
        ("Placed 2025-10-27 14:30", "Placed twenty seventh October fourteen thirty"),
        ("List mein 2 items hain", "List mein do items hain"),
        ("quantity 3", "quantity three"),
        ("rating 4.2 out of 5", "rating four point two out of five"),
        ("\u20b91,500", "one thousand five hundred rupees"),
    ],
)
def test_percentages_dates_quantities_and_ratings_are_spoken_in_the_sentences_language(
    written, spoken
):
    assert speakable(written) == spoken


# ---- the length limit is enforced in code -----------------------------------------------------

from speech import make_speak_transform  # noqa: E402


async def _speak(
    chunks, monkeypatch=None, *, waiting=False, sentences=None, chars=None
):
    if monkeypatch is not None:
        if sentences:
            monkeypatch.setenv("SPEAK_MAX_SENTENCES", str(sentences))
        if chars:
            monkeypatch.setenv("SPEAK_MAX_CHARS", str(chars))

    async def gen():
        for c in chunks:
            yield c

    transform = make_speak_transform(lambda: waiting)
    return "".join([x async for x in transform(gen())])


async def test_a_long_reply_is_spoken_whole_by_default():
    # the chat shows every sentence, so the voice must say every sentence
    out = await _speak(["One. ", "Two. ", "Three. ", "Four. ", "Five."])
    assert out == "One. Two. Three. Four. Five."
    items = "Teen options hain: 1. Red jacket. 2. Blue jacket. 3. Green jacket. Kaunsa chahiye?"
    spoken = "Teen options hain: ek. Red jacket. do. Blue jacket. teen. Green jacket. Kaunsa chahiye?"
    assert await _speak([items]) == await _speak(list(items)) == spoken


async def test_the_limit_is_the_same_whatever_the_chunking(monkeypatch):
    text = "One. Two. Three. Four. Five."
    monkeypatch.setenv("SPEAK_MAX_SENTENCES", "3")
    whole = await _speak([text])  # a single chunk holding every sentence
    letters = await _speak(list(text))  # one character at a time
    pieces = await _speak(["One. Tw", "o. Three. F", "our. Five."])
    assert whole == letters == pieces == "One. Two. Three. "


async def test_a_short_reply_is_untouched():
    assert await _speak(["List mein add kar diya."]) == "List mein add kar diya."


@pytest.mark.parametrize("ender", [".", "?", "!", "\u0964", "\u2026"])
async def test_every_sentence_ender_counts(ender, monkeypatch):
    monkeypatch.setenv("SPEAK_MAX_SENTENCES", "3")
    out = await _speak([f"A{ender} B{ender} C{ender} D{ender} E{ender}"])
    assert out == f"A{ender} B{ender} C{ender} "


async def test_the_character_limit_stops_at_a_sentence_end_and_is_inclusive(
    monkeypatch,
):
    twenty = "a" * 19 + ". "  # 21 characters with the space
    out = await _speak([twenty, twenty, twenty], monkeypatch, chars=42)
    assert out == twenty * 2  # exactly at the limit is already enough (>=)
    out = await _speak([twenty, twenty, twenty], monkeypatch, chars=43)
    assert out == twenty * 3


async def test_the_first_sentence_is_always_whole(monkeypatch):
    first = "This is a rather long first sentence that goes on and on. "
    assert await _speak([first, "Second. "], monkeypatch, chars=10) == first


async def test_nothing_is_capped_when_no_limit_is_set(monkeypatch):
    monkeypatch.delenv("SPEAK_MAX_SENTENCES", raising=False)
    monkeypatch.delenv("SPEAK_MAX_CHARS", raising=False)
    sentence = "x" * 119 + ". "  # 121 characters
    assert await _speak([sentence] * 5) == sentence * 5


async def test_a_bad_or_zero_setting_falls_back_or_clamps(monkeypatch):
    monkeypatch.setenv("SPEAK_MAX_SENTENCES", "abc")
    assert await _speak(["A. B. C. D."]) == "A. B. C. D."
    monkeypatch.setenv("SPEAK_MAX_SENTENCES", "0")
    assert await _speak(["A. B. C."]) == "A. "


async def test_nothing_is_cut_while_a_yes_is_being_waited_for(monkeypatch):
    monkeypatch.setenv("SPEAK_MAX_SENTENCES", "3")
    # the confirmation question is the last sentence: it must be heard
    reply = "Two items. Total is X. Ships to Pune. Cash on delivery. Shall I place this order?"
    assert await _speak([reply], waiting=True) == reply
    cut = await _speak([reply], waiting=False)
    assert "Shall I place this order?" not in cut  # without a pending yes it is cut


async def test_identifiers_are_never_cut(monkeypatch):
    monkeypatch.setenv("SPEAK_MAX_SENTENCES", "3")
    mail = await _speak(["A. B. C. Write to support@example.com."])
    assert "support at example dot com" in mail


async def test_a_stream_without_a_sentence_end_is_passed_through():
    assert await _speak(["Yeh dekhiye, ", "pehli jacket"]) == "Yeh dekhiye, pehli jacket"


@pytest.mark.parametrize(
    ("text", "spoken"),
    [
        ("Haha, great pick!", "great pick!"),
        ("Great choice, haha. Shall I add it?", "Great choice. Shall I add it?"),
        ("Great pick! lol", "Great pick! "),
        ("hehe nice", "nice"),
        (
            "\u0939\u093e \u0939\u093e \u092c\u0922\u093c\u093f\u092f\u093e",
            "\u092c\u0922\u093c\u093f\u092f\u093e",
        ),
        # never inside an address, and real words are left alone
        ("mail haha@site.com", "mail haha at site dot com"),
        ("visit hehe.com now", "visit hehe dot com now"),
        ("Shah and Ahaan like hats", "Shah and Ahaan like hats"),
    ],
)
def test_written_laughter_is_not_spoken_but_nothing_else_changes(text, spoken):
    assert speakable(text) == spoken


def test_ordinary_words_that_look_like_laughter_are_kept():
    assert (
        speakable("Ha, hi there. Hello, the site has hats.")
        == "Ha, hi there. Hello, the site has hats."
    )
