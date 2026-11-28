"""The command router: which spoken turns are commands, and which are left to the model."""

import pytest

from commands import NO, STOP, YES, match


def m(text, offering=False, just_resolved=False, reading=False):
    return match(text, offering=offering, just_resolved=just_resolved, reading=reading)


@pytest.mark.parametrize("text", ["ruko", "Band karo", "stop", "Drishti, ruko", "रुको"])
def test_stop_wins_over_everything(text):
    assert m(text) == STOP
    assert m(text, offering=True, reading=True) == STOP


@pytest.mark.parametrize("text", ["haan", "haan ji", "yes please"])
def test_yes_only_while_asked(text):
    assert m(text, offering=True) == YES
    assert m(text, just_resolved=True) == YES
    assert m(text) is None  # nothing was asked: the model answers


@pytest.mark.parametrize("text", ["nahi", "no thanks"])
def test_no(text):
    assert m(text, offering=True) == NO


def test_unclear_answer_is_left_to_the_model():
    assert m("haan, lekin amount badlo", offering=True) is None


def test_reading_commands_apply_only_with_a_document():
    assert m("aage", reading=True) == "next"
    assert m("aage") is None


def test_reading_command_not_taken_while_a_question_waits():
    assert m("aage", offering=True, reading=True) is None


def test_whole_utterance_only():
    assert m("bas itna hi", reading=True) is None
    assert m("mujhe aage ka sochna hai", reading=True) is None


@pytest.mark.parametrize("text", ["dobara sunao", "Wahi dobara sunao", "repeat that", "दोबारा सुनाओ"])
def test_repeat_is_a_whole_command(text):
    assert m(text) == "repeat"


def test_repeat_works_while_a_question_waits():
    assert m("dobara sunao", offering=True) == "repeat"


def test_repeat_inside_a_sentence_is_not_a_command():
    assert m("mujhe dobara ek bill ke baare mein batao") is None


@pytest.mark.parametrize("text", ["photo lo", "Photo lijiye", "camera kholo", "फ़ोटो लो"])
def test_photo_words(text):
    assert m(text) == "camera"


def test_photo_works_while_a_question_waits():
    assert m("photo lo", offering=True) == "camera"


@pytest.mark.parametrize("text", ["madad chahiye", "Madad", "SOS", "मदद चाहिए"])
def test_emergency_words(text):
    assert m(text) == "emergency"


def test_emergency_words_inside_a_sentence_are_not_a_command():
    assert m("mujhe madad chahiye tha kal") is None
