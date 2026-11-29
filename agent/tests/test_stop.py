"""A stop word counts only as the whole utterance."""

import pytest

from tools.stop import is_stop


@pytest.mark.parametrize(
    "text",
    ["Ruko.", "ruk jao", "रुको", "रुक जाओ", "Band karo", "बंद करो।", "bas", "बस!", "Stop.", "स्टॉप",
     "cancel", "कैंसल", "Munim ji ruko", "stop Munim", "Drishti ruko", "stop Drishti", "दृष्टि रुको", "ruko ruko", "बस करो"],
)
def test_stop_words(text):
    assert is_stop(text)


@pytest.mark.parametrize(
    "text",
    ["", "Bas itna hi", "बस इतना ही", "main bus stop pe hoon", "ruko main aa raha hoon",
     "cancel mat karna", "band karo darwaza", "Munim ji", "Drishti", "haan", "nahi"],
)
def test_a_stop_word_inside_a_sentence_is_not_a_stop(text):
    assert not is_stop(text)
