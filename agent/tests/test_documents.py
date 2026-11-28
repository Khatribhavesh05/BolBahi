"""What code decides about a document's words without a model."""

import pytest
from fakes import BILL, MEDICINE, SCAM

from documents import (
    MAX_CHARS,
    looks_like_medicine,
    make_document,
    printed,
    safe_to_say,
    scam_flags,
    warn_unasked,
)
from language import LanguageTally
from languages import find_language, needs_translation, next_language, source_language
from tools.stop import is_stop


def test_empty_text_is_no_document():
    assert make_document("   ") is None


def test_an_unknown_type_is_other_and_long_text_is_marked():
    document = make_document("a" * (MAX_CHARS + 5), "invoice", "../etc")
    assert document.doc_type == "other" and document.truncated
    assert len(document.text) == MAX_CHARS and document.doc_id.isalnum()


def test_a_medicine_label_is_medicine_whatever_the_page_said():
    assert make_document(MEDICINE, "other").doc_type == "medicine"
    assert not looks_like_medicine(BILL)


@pytest.mark.parametrize(
    ("text", "flag"),
    [("Share the OTP with our agent", "secret"), ("आपका ओटीपी भेजें", "secret"),
     ("Update your KYC", "kyc"), ("You have won a lottery", "prize"),
     ("Open www.offer-now.xyz", "link"), ("Pay immediately or police will come", "urgency")],
)
def test_each_scam_sign_is_found(text, flag):
    assert flag in scam_flags(text)


def test_a_due_date_or_a_pin_code_is_not_a_scam_sign():
    assert scam_flags(BILL) == []
    assert scam_flags("Pune, PIN code 411001") == []


def test_what_is_warned_about_unasked():
    assert warn_unasked(scam_flags(SCAM))
    assert not warn_unasked(["link"])
    assert warn_unasked(["link", "urgency"])


def test_links_and_secret_codes_are_never_read_out():
    said = safe_to_say(SCAM)
    assert "http" not in said and "445566" not in said
    assert safe_to_say("PIN code 411001. Amount 1240.") == "PIN code 411001. Amount 1240."


def test_only_words_really_on_the_label_count_as_printed():
    assert printed("12/2027", MEDICINE) == "12/2027"
    assert printed("50 mg", MEDICINE) is None  # a piece of "500 mg"
    assert printed("one daily", MEDICINE) is None
    assert printed(5, MEDICINE) is None


@pytest.mark.parametrize(
    ("said", "code"),
    [("Tamil", "ta"), ("தமிழ்", "ta"), ("hi", "hi"), ("Hinglish", "hinglish"), ("odia", "od"), ("French", None), ("", None)],
)
def test_languages_are_found_by_code_or_name(said, code):
    assert find_language(said) == code


@pytest.mark.parametrize(
    ("text", "code"),
    [("The meeting is on Monday morning.", "en"), ("यह आपका बिल है।", "hi"), ("हे तुमचे बिल आहे.", "mr"),
     ("இது உங்கள் பில்.", "ta"), ("এটি আপনার বিল।", "bn"), ("1234", "en")],
)
def test_the_language_of_a_document(text, code):
    assert source_language(text) == code


def test_translation_is_only_for_a_different_spoken_language():
    assert not needs_translation("hi", "hinglish")
    assert needs_translation("en", "hi") and needs_translation("ta", "hinglish")


def test_an_extra_language_stays_until_another_is_asked_for():
    tally = LanguageTally()
    assert next_language("explain this", "ta", tally) == "ta"
    assert next_language("speak in English", "ta", tally) == "en"
    assert next_language("இது என்ன", "hinglish", tally) == "ta"


@pytest.mark.parametrize("word", ["ஸ்டாப்", "থামো", "ஸ்டாப் drishti", "థాంక్స్"])
def test_stop_in_another_script(word):
    assert is_stop(word) is (word != "థాంక్స్")
