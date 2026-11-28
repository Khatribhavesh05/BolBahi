"""The reply language follows the user's latest message, and numbers follow their sentence.

Root cause covered here: the prompt said "Hindi or Hinglish in, Hinglish out", the greeting is
Hinglish, and nothing decided the language per turn, so the model kept whatever the history and
the English tool results suggested. Now code detects the language of each message, puts it in the
prompt as "Reply language now", and the voice text is normalised so every number is spoken in the
language of the sentence it is in (English words in English, Hindi words in Hindi).
"""

import asyncio
import os
import re
from types import SimpleNamespace

import pytest
from livekit.agents.llm import ChatContext, ChatMessage, FunctionCallOutput

from language import (
    DIRECTIVES,
    LANGUAGES,
    detect_language,
    language_section,
    requested_language,
)
from speech import speakable

DEVANAGARI = re.compile(r"[ऀ-ॿ]")

# ---- detection ------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "I'm looking for women's wear.",
        "A blue jacket, size M, under 1,000.",
        "Show me some shoes.",
        "Do you have this in a larger size?",
        "Tell me about the list, what is the total?",
        "Main street delivery, is that possible?",
        "Hi, can you help me find a dress",
    ],
)
def test_english_is_english(text):
    assert detect_language(text) == "en"
    assert detect_language(text, previous="hi") == "en"  # the latest message wins


@pytest.mark.parametrize(
    "text",
    [
        "मुझे महिलाओं के कपड़े चाहिए।",
        "नीला कुर्ता, साइज़ एम, एक हज़ार रुपये तक।",
        "कार्ट में क्या है?",
        "हाँ, ठीक है",
    ],
)
def test_devanagari_is_hindi(text):
    assert detect_language(text) == "hi"
    assert detect_language(text, previous="en") == "hi"


@pytest.mark.parametrize(
    "text",
    [
        "Mujhe women wear chahiye.",
        "Blue jacket, M size, 1000 ke under.",
        "kya yeh list mein add kar do",
        "mujhe kapde chahiye",  # Hindi in Roman letters: reply in Roman Hinglish
        "मुझे blue jacket चाहिए",  # speech-to-text mixes scripts for Hinglish
        "aapke paas red dress hai kya",
    ],
)
def test_roman_hindi_and_mixed_scripts_are_hinglish(text):
    assert detect_language(text) == "hinglish"
    assert detect_language(text, previous="en") == "hinglish"


@pytest.mark.parametrize("text", ["M", "yes", "ok", "1000", "XL", "thanks", ""])
def test_an_answer_with_no_language_keeps_the_previous_one(text):
    for prev in ("en", "hi", "hinglish"):
        assert detect_language(text, previous=prev) == prev
    assert detect_language(text) == "en"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Ab Hindi mein batao.", "hi"),
        ("hindi me baat karo", "hi"),
        ("हिंदी में बताइए", "hi"),
        ("Can you speak in Hindi please?", "hi"),
        ("English mein bolo", "en"),
        ("Please speak English", "en"),
        ("अंग्रेज़ी में बताओ", "en"),
        ("Hinglish mein baat karo", "hinglish"),
    ],
)
def test_asking_for_a_language_switches_to_it(text, expected):
    assert requested_language(text) == expected
    assert (
        detect_language(text, previous="en" if expected != "en" else "hi") == expected
    )


def test_a_product_word_is_not_a_request():
    assert requested_language("Do you have English cotton shirts?") is None
    assert detect_language("Do you have English cotton shirts?", previous="hi") == "en"


def test_language_switching_mid_conversation():
    turns = [
        ("Show me some shoes.", "en"),
        ("Size 9, under 2000", "en"),
        ("Ab Hindi mein batao.", "hi"),
        ("नौ नंबर", "hi"),
        ("M", "hi"),  # an answer with no language keeps Hindi
        ("Mujhe red wala chahiye", "hinglish"),
        ("Add it to my list please", "en"),
    ]
    language = None
    for text, expected in turns:
        language = detect_language(text, language)
        assert language == expected, text


# ---- the instruction the model gets ---------------------------------------------------------------














# ---- the hook that applies it ---------------------------------------------------------------


def _turn(assistant, state, ctx, text):
    msg = ChatMessage(role="user", content=[text])
    ctx.items.append(msg)
    asyncio.run(assistant.on_user_turn_completed(ctx, new_message=msg))
    return state.language


def _dynamic(ctx):
    return [m.text_content for m in ctx.items if getattr(m, "role", "") == "system"]




















# ---- numbers are spoken in the language of the sentence they are in ---------------------------


def _stream(pieces: list[str]) -> str:
    from speech import _speak_pieces

    async def chunks():
        for piece in pieces:
            yield piece

    async def run():
        return "".join([p async for p in _speak_pieces(chunks())])

    return asyncio.run(run())


_EN_1500 = "one thousand five hundred rupees"
_HI_ROMAN_1500 = "ek hazaar paanch sau rupaye"
_HI_DEVA_1500 = "एक हज़ार पाँच सौ रुपये"


@pytest.mark.parametrize(
    "written",
    [
        "Your total is ₹1,500.",
        "Your total is 1500 rupees.",
        "Your total is Rs. 1,500.",
        "Your total is one thousand five hundred rupees.",
    ],
)
def test_a_price_in_an_english_sentence_is_spoken_in_english(written):
    spoken = speakable(written)
    assert _EN_1500 in spoken
    assert not re.search(r"\d|₹|रुपये|rupaye|hazaar", spoken)


@pytest.mark.parametrize(
    "written",
    [
        "आपका कुल ₹1,500 है।",
        "आपका कुल 1,500 रुपये है।",
        "आपका कुल १५०० रुपये है।",
        "आपका कुल पंद्रह सौ रुपये है।",
        "आपका कुल एक हज़ार पाँच सौ रुपये है।",
        # the model copied the English words into a Hindi sentence
        "आपका कुल one thousand five hundred rupees है।",
    ],
)
def test_a_price_in_a_hindi_sentence_is_spoken_in_hindi(written):
    assert speakable(written) == f"आपका कुल {_HI_DEVA_1500} है।"


@pytest.mark.parametrize(
    "written",
    [
        "Aapka total ₹1,500 hai.",
        "Aapka total 1500 rupaye hai.",
        "Aapka total ek hazaar paanch sau rupaye hai.",
        "Aapka total pandrah sau rupaye hai.",
        "Aapka total one thousand five hundred rupees hai.",
    ],
)
def test_a_price_in_a_hinglish_sentence_with_a_hindi_frame_is_spoken_in_hindi(written):
    assert speakable(written) == f"Aapka total {_HI_ROMAN_1500} hai."


def test_a_hinglish_reply_follows_the_language_of_each_sentence():
    # one reply, two sentences: the numbers follow the sentence they are in
    assert (
        _stream(["Here are 3 options under 1500 rupees. ", "Aapko 3 options mile hain, 1500 rupees tak."])
        == "Here are three options under one thousand five hundred rupees. "
        "Aapko teen options mile hain, ek hazaar paanch sau rupaye tak."
    )


def test_a_clause_is_judged_with_the_words_before_it_in_its_sentence():
    # "3 items" alone shows no language; it follows "List mein ... hain" before it
    assert _stream(["List mein, ", "3 items hain."]) == "List mein, teen items hain."


def test_a_number_alone_keeps_the_language_of_the_reply_so_far():
    assert _stream(["Aapka total hai. ", "1500."]) == "Aapka total hai. ek hazaar paanch sau."
    assert _stream(["Your total is ready. ", "1500."]) == "Your total is ready. one thousand five hundred."


def test_the_value_is_preserved_not_recomputed():
    assert speakable("कीमत 2,499 रुपये") == "कीमत दो हज़ार चार सौ निन्यानवे रुपये"
    assert speakable("Price is ₹12.50") == "Price is twelve rupees and fifty paise"
    assert speakable("मूल्य ₹12.50 है") == "मूल्य बारह रुपये और पचास पैसे है"
    assert speakable("तीन सौ निन्यानवे रुपये") == "तीन सौ निन्यानवे रुपये"
    assert speakable("1 रुपया") == "एक रुपया"
    assert speakable("एक लाख रुपये") == "एक लाख रुपये"
    assert speakable("Your price is 399 rupees") == "Your price is three hundred ninety nine rupees"


@pytest.mark.parametrize(
    "written, spoken",
    [
        # English
        ("50% off", "fifty percent off"),
        ("4.2 out of 5", "four point two out of five"),
        ("You have 2 items in the list", "You have two items in the list"),
        ("Call 98765 43210 today", "Call nine eight seven six five, four three two one zero today"),
        ("Size 32 is available", "Size thirty two is available"),
        ("Delivery in 3 to 5 days", "Delivery in three to five days"),
        # Hindi (Devanagari)
        ("५० प्रतिशत की छूट", "पचास प्रतिशत की छूट"),
        ("आपके कार्ट में 2 items हैं", "आपके कार्ट में दो items हैं"),
        ("रेटिंग 4.2 में से 5 है", "रेटिंग चार दशमलव दो में से पाँच है"),
        ("डिलीवरी 3 से 5 दिन में होगी", "डिलीवरी तीन से पाँच दिन में होगी"),
        # Hinglish (Roman letters), Hindi frame
        ("Aapko 20 percent off milega", "Aapko bees pratishat off milega"),
        ("List mein 2 items hain", "List mein do items hain"),
        ("Rating 4.2 mein se 5 hai", "Rating chaar dashamlav do mein se paanch hai"),
        ("Delivery 3 se 5 din mein hogi", "Delivery teen se paanch din mein hogi"),
    ],
)
def test_other_numbers_are_spoken_in_the_language_of_their_sentence(written, spoken):
    assert speakable(written) == spoken


def test_words_that_are_not_amounts_are_left_alone():
    for text in (
        "मुझे दो कुर्ते चाहिए",
        "ek jacket chahiye",
        "सौ प्रतिशत कॉटन है",
        "teen colour hain",
    ):
        assert speakable(text) == text


def test_a_streamed_hindi_price_is_rewritten_whole():
    from speech import _speak_pieces

    async def chunks():
        for piece in ["आपका कुल 1,", "500 रुप", "ये है। ", "ठीक है।"]:
            yield piece

    async def run():
        return "".join([p async for p in _speak_pieces(chunks())])

    assert asyncio.run(run()) == f"आपका कुल {_HI_DEVA_1500} है। ठीक है।"


def test_a_hindi_waiting_line_is_not_spoken():
    from speech import drop_waiting_line

    assert drop_waiting_line("एक सेकंड, देखती हूँ। यह कुर्ता नीला है।") == "यह कुर्ता नीला है।"
    assert drop_waiting_line("एक मिनट, मैं चेक करती हूँ। हाँ है।") == "हाँ है।"


@pytest.mark.parametrize(
    "text",
    [
        "do you have a door mat under 500",
        "show me English breakfast tea",
        "Do you have a Hindi print jacket please",
        "I want Hindi movie posters in cotton",
    ],
)
def test_product_words_do_not_switch_the_language(text):
    assert detect_language(text) == "en"


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("talk in English", "en"),
        ("Hindi mein batao", "hi"),
        ("speak Hindi", "hi"),
        ("Hinglish me baat karo", "hinglish"),
    ],
)
def test_real_language_requests_still_work(text, expected):
    assert detect_language(text) == expected








# ---- Roman Hindi and the speech-to-text hint ------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "Mujhe blue top chahiye.",
        "Isme navy blue available hai?",
        "Ye mujhe pasand aaya.",
        "Bhaiya aur options dikhao.",
        "Konsa colour better hai?",
        "Isme blue lao",
        "Pasand aaya",
        "Bhaiya",
        "Lao",
        "Isme",
        "Kaunsa better rahega, black or white?",
        "Is jacket ka rang naya hai?",
    ],
)
def test_roman_hindi_shopping_phrases_are_hinglish(text):
    assert detect_language(text) == "hinglish"
    assert detect_language(text, "en") == "hinglish"


@pytest.mark.parametrize(
    "text",
    [
        "Show me red T-shirts.",
        "Do you have Example1 cotton shirts in navy blue?",
        "I want to buy this one, is it available in size L?",
        "What is the total with delivery?",
        "Show me options under 1500",
    ],
)
def test_english_shopping_with_brands_stays_english(text):
    assert detect_language(text) == "en"
    assert detect_language(text, "hinglish") == "en"
    # the speech-to-text hint never turns clear English into Hinglish
    assert detect_language(text, "hinglish", "hi-IN") == "en"


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Hindi mein batao.", "hi"),
        ("Speak in English please", "en"),
        ("Hinglish mein baat karo", "hinglish"),
        ("अब इंग्लिश में बोलो", "en"),
    ],
)
def test_explicit_switch_commands_still_win(text, expected):
    assert detect_language(text, "hinglish", "hi-IN") == expected


def test_devanagari_and_mixed_unchanged():
    assert detect_language("मुझे नीला टॉप चाहिए") == "hi"
    assert detect_language("मुझे blue top दिखाओ") == "hinglish"


@pytest.mark.parametrize("word", sorted(__import__("language")._ROMAN_HINDI_MORE))
def test_every_new_roman_hindi_word_alone_makes_hinglish(word):
    # one word per case, so a deleted word fails by name
    assert detect_language(f"{word} blue", "en") == "hinglish"


def test_negative_control_the_same_sentence_without_the_hindi_word_is_english():
    assert detect_language("blue shirt", "hinglish") == "en"
    assert detect_language("blue", None) == "en"


@pytest.mark.parametrize(
    "text",
    [
        "Le Creuset pan",
        "Lo-fi speaker",
        "Lo and behold, show me shirts",
        "The phone rang",
        "It is a mile away",
        "Fir wood table",
        "Mila Kunis poster",
        "Do you have Kal Tshirt",
        "Agar agar powder",
        "Dost brand shirt",
        "Sundar Pichai book",
        "Bina shoes",
    ],
)
def test_english_with_look_alike_words_and_names_stays_english(text):
    assert detect_language(text, "en") == "en"
    assert detect_language(text) == "en"


def test_the_list_has_no_common_english_words():
    from language import _ROMAN_HINDI_MORE

    dictionary = "/usr/share/dict/american-english"
    if not os.path.exists(dictionary):
        pytest.skip("no system dictionary")
    with open(dictionary) as f:
        english = {w.strip() for w in f if w.strip().islower()}
    # real Hindi words that are also (rare) dictionary entries
    allowed = {"bade", "lao", "matlab", "purana", "wale"}
    assert not ((_ROMAN_HINDI_MORE & english) - allowed)


@pytest.mark.parametrize(
    "text, previous, hint, expected",
    [
        ("Dupatta", None, "hi-IN", "hinglish"),
        ("Dupatta", None, "en-IN", "en"),
        ("Dupatta", None, "hi", "hinglish"),
        ("Dupatta", None, "HI_IN".replace("_", "-"), "hinglish"),
        ("Dupatta", None, "", "en"),
        ("Dupatta", None, "ta-IN", "en"),
        # a call that already has a language keeps it: the hint is least reliable on one word
        ("Black", "en", "hi-IN", "en"),
        ("Cotton", "hinglish", "en-IN", "hinglish"),
        # nothing meaningful: the previous language
        ("yes", "hinglish", "en-IN", "hinglish"),
        ("ok", None, "hi-IN", "en"),
        ("M", "en", "hi-IN", "en"),
        ("1000", "hinglish", "en-IN", "hinglish"),
        # two real English words are English whatever the hint says
        ("Blue shirt", None, "hi-IN", "en"),
        ("Blue shirt", "hinglish", "hi-IN", "en"),
        # explicit commands beat the hint in both directions
        ("Hindi mein batao", "en", "en-IN", "hi"),
        ("Speak in English", "hinglish", "hi-IN", "en"),
    ],
)
def test_stt_hint_rules(text, previous, hint, expected):
    assert detect_language(text, previous, hint) == expected


def test_no_hint_means_the_old_behaviour():
    assert detect_language("Dupatta", None) == "en"
    assert detect_language("Dupatta", "hinglish") == "hinglish"


# ---- the wiring: transcript event -> state.stt_language -> detect_language --------------------
















# ---- typed messages follow the same language rules as speech ------------------------------------




async def _spoken(assistant, text, stt_language=None):
    assistant._state.stt_language = stt_language
    await assistant.on_user_turn_completed(
        ChatContext.empty(), ChatMessage(role="user", content=[text])
    )




def _directive_language(assistant):
    """The language the agent's instructions currently ask for ("Reply language now")."""
    dynamic = getattr(assistant.instructions, "dynamic", "")
    for language in LANGUAGES:
        if dynamic.endswith(language_section(language)):
            return language
    return None
















# ---- the shared instruction switch and the failure path -----------------------------------------
















