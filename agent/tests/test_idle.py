"""A quiet call: reminder, then goodbye and hang up; any sign of the user cancels it."""

import asyncio

import pytest

from idle import GOODBYE, REMINDER, IdleWatch


def make(spoken, hung, hangup_after_s=0.05):
    async def say(text):
        spoken.append(text)

    return IdleWatch(say, lambda: hung.append(True), 0.05, hangup_after_s)


async def test_silence_gives_a_reminder_then_a_goodbye_and_hangs_up():
    spoken, hung = [], []
    watch = make(spoken, hung)
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    assert spoken == [REMINDER] and not hung  # reminded, not hung up yet
    await asyncio.sleep(0.15)
    assert spoken == [REMINDER, GOODBYE] and hung == [True]


async def test_the_user_coming_back_cancels_the_hang_up():
    spoken, hung = [], []
    watch = make(spoken, hung, hangup_after_s=0.1)
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    watch.on_user_state("speaking")
    await asyncio.sleep(0.2)
    assert spoken == [REMINDER] and not hung


async def test_a_second_silence_starts_again_from_the_reminder():
    spoken, hung = [], []
    watch = make(spoken, hung, hangup_after_s=0.1)
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    watch.on_user_state("listening")
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    assert spoken == [REMINDER, REMINDER] and not hung


async def test_a_line_that_fails_still_ends_the_call():
    hung = []

    async def broken(_text):
        raise RuntimeError("tts down")

    watch = IdleWatch(broken, lambda: hung.append(True), 0.05, 0.05)
    watch.on_user_state("away")
    await asyncio.sleep(0.05)
    assert hung == [True]




async def test_typing_during_the_reminder_wait_stops_the_hang_up():
    spoken, hung = [], []
    watch = make(spoken, hung, hangup_after_s=0.1)
    watch.on_user_state("away")
    await asyncio.sleep(
        0.02
    )  # the reminder has been said, the hang-up is counting down
    watch.cancel()  # what the typing message does
    await asyncio.sleep(0.2)
    assert spoken == [REMINDER] and not hung


def test_the_lines_follow_the_users_language_and_default_to_hinglish():
    import re

    from idle import GOODBYE, LINES, REMINDER, lines_for

    assert lines_for("en")[0].startswith("Are you still there?")
    assert re.search("[ऀ-ॿ]", lines_for("hi")[0]) and re.search(
        "[ऀ-ॿ]", lines_for("hi")[1]
    )
    for language in (
        "en",
        "hinglish",
    ):  # Latin script only: English, and Hindi in Roman letters
        assert not re.search("[ऀ-ॿ]", "".join(lines_for(language)))
    # not known yet (nothing said), or not a language we have: Hinglish, like the greeting
    assert (
        lines_for(None)
        == lines_for("klingon")
        == (REMINDER, GOODBYE)
        == LINES["hinglish"]
    )
    # every line is short enough to be said in a few seconds
    assert all(len(line) < 140 for pair in LINES.values() for line in pair)


async def test_the_reminder_and_goodbye_are_said_in_the_language_of_the_moment():
    from idle import lines_for

    spoken, hung = [], []
    language = ["en"]

    async def say(text):
        spoken.append(text)

    watch = IdleWatch(
        say, lambda: hung.append(True), 0.05, 0.05, language=lambda: language[0]
    )
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    language[0] = "hi"  # the user's language is read again when the goodbye is said
    await asyncio.sleep(0.15)
    assert spoken == [lines_for("en")[0], lines_for("hi")[1]] and hung == [True]




MEN_RED = {"category": "Men", "colour": "red", "sub_category": "T-Shirts"}






async def test_the_watch_says_the_contextual_reminder_and_falls_back_when_it_fails():
    from idle import lines_for

    spoken = []

    async def say(text):
        spoken.append(text)

    watch = IdleWatch(
        say, lambda: None, 0.05, 0.05, language=lambda: "en", reminder=lambda: "CONTEXT"
    )
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    assert spoken == ["CONTEXT"]
    watch.cancel()

    def broken():
        raise RuntimeError("state is half built")

    spoken.clear()
    watch = IdleWatch(
        say, lambda: None, 0.05, 0.05, language=lambda: "en", reminder=broken
    )
    watch.on_user_state("away")
    await asyncio.sleep(0.02)
    assert spoken == [lines_for("en")[0]]  # a reminder is never missed
    watch.cancel()


# ---- a call opened ahead of the first message (standby) ---------------------------------------








