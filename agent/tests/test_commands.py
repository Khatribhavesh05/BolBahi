"""The command router: which spoken turns are commands, and which are left to the model."""

import pytest

from commands import NO, REPEAT, STOP, YES, match


def m(text, confirming=False, just_resolved=False):
    return match(text, confirming=confirming, just_resolved=just_resolved)


@pytest.mark.parametrize("text", ["ruko", "Band karo", "stop", "Munim ji, ruko", "रुको"])
def test_stop_wins_over_everything(text):
    assert m(text) == STOP
    assert m(text, confirming=True) == STOP


@pytest.mark.parametrize("text", ["haan", "haan ji", "yes please"])
def test_yes_only_while_asked(text):
    assert m(text, confirming=True) == YES
    assert m(text, just_resolved=True) == YES
    assert m(text) is None  # nothing was asked: the model answers


@pytest.mark.parametrize("text", ["nahi", "no thanks"])
def test_no(text):
    assert m(text, confirming=True) == NO


def test_unclear_answer_is_left_to_the_model():
    assert m("haan, lekin rate galat hai", confirming=True) is None


@pytest.mark.parametrize("text", ["dobara bolo", "dobara sunao", "repeat that", "दोबारा बोलो"])
def test_repeat_is_a_whole_command(text):
    assert m(text) == REPEAT


def test_repeat_works_while_confirmation_waits():
    assert m("dobara bolo", confirming=True) == REPEAT


def test_repeat_inside_a_sentence_is_not_a_command():
    assert m("mujhe dobara ek bill ke baare mein batao") is None
