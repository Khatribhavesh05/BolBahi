"""Only a whole, explicit yes confirms."""

import pytest

from tools.confirm import classify_answer


@pytest.mark.parametrize(
    "text",
    ["Haan.", "haan haan", "Ji haan", "हाँ", "हां।", "जी हाँ", "Yes.", "yes please", "यस",
     "haan bhej do", "Bhej do", "भेज दो", "send it", "Yes, send it.", "Haan Munim ji", "Haan Drishti"],
)
def test_explicit_yes(text):
    assert classify_answer(text) == "yes"


@pytest.mark.parametrize(
    "text",
    ["Nahi.", "nahin", "ji nahi", "नहीं", "No.", "nope", "mat bhejo", "मत भेजो", "don't send", "नो",
     "nahi nahi", "nahi mat bhejo"],
)
def test_explicit_no(text):
    assert classify_answer(text) == "no"


@pytest.mark.parametrize(
    "text",
    ["", "hmm", "ok", "theek hai", "haan lekin amount badlo", "yes but change it", "no wait send it",
     "हाँ पर पहले सुनो", "shayad", "haan nahi", "kya?", "send it tomorrow", "yesterday"],
)
def test_anything_else_is_unclear(text):
    assert classify_answer(text) == "unclear"
