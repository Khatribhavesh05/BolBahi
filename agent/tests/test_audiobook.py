"""Reading aloud: chunks, place, speed, pause and the spoken commands."""

import pytest
from fakes import Call

from audiobook import RATES, nearest_rate
from documents import CHUNK_CHARS, chunk, command
from lines import line

STORY = "The first sentence is about a river. The second one is about a mountain. The third sentence is about the sea."


def test_text_is_cut_by_sentence_and_nothing_is_lost():
    pieces = chunk(STORY)
    assert len(pieces) == 3
    assert " ".join(pieces) == STORY


def test_hindi_sentences_and_amounts_with_rs_are_kept_whole():
    assert len(chunk("यह पहला वाक्य है और काफ़ी लंबा है। यह दूसरा वाक्य है और यह भी लंबा है।")) == 2
    assert chunk("Please pay Rs. 500 before the end of this month.") == ["Please pay Rs. 500 before the end of this month."]


def test_a_very_long_sentence_is_cut_at_spaces():
    pieces = chunk("word " * 200)
    assert all(len(p) <= CHUNK_CHARS for p in pieces)
    assert " ".join(pieces).split() == ["word"] * 200


@pytest.mark.parametrize(
    ("said", "action"),
    [("aage", "next"), ("Peeche", "back"), ("dheere", "slower"), ("तेज़", "faster"),
     ("pause", "pause"), ("chalu karo", "play"), ("aage kya likha hai", None), ("ruko", None)],
)
def test_only_a_whole_utterance_is_a_command(said, action):
    assert command(said) == action


@pytest.mark.parametrize(("raw", "rate"), [("1.25", 1.25), (9, 1.5), (0.1, 0.75), ("x", 1.0), (None, 1.0), ("nan", 1.0)])
def test_the_speed_stays_in_range(raw, rate):
    assert nearest_rate(raw) == rate


async def reading(**options):
    call = Call(language="en")
    call.load(STORY, action="read", **options)
    return call


async def test_chunks_are_read_in_order_to_the_end():
    call = await reading()
    heard = []
    for _ in range(3):
        heard.append(await call.last())
        call.said[-1].finish()
    assert heard == chunk(STORY)
    assert await call.last() == line("book_end", "en")
    assert call.flow.book.index == 0 and not call.flow.reading


async def test_the_saved_place_and_speed_are_used():
    call = await reading(position=2, rate=0.75)
    assert await call.last() == chunk(STORY)[2]
    assert call.paces[-1] == 0.75


async def test_speaking_over_it_keeps_the_place():
    call = await reading()
    call.said[-1].finish(interrupted=True)
    assert not call.flow.reading and call.flow.book.index == 0


async def test_next_and_back_move_one_chunk():
    call = await reading()
    call.flow.handle_turn("aage")
    assert await call.last() == chunk(STORY)[1]
    call.flow.handle_turn("peeche")
    assert await call.last() == chunk(STORY)[0]
    call.flow.handle_turn("peeche")
    assert call.flow.book.index == 0


async def test_faster_and_slower_step_within_the_limits():
    call = await reading()
    for _ in range(5):
        call.flow.handle_turn("tez")
    assert call.flow.book.rate == max(RATES) == 1.5
    for _ in range(5):
        call.flow.handle_turn("dheere")
    assert call.flow.book.rate == min(RATES) == 0.75
    assert call.flow.reading


async def test_pause_and_play_and_the_normal_pace_returns():
    call = await reading()
    call.flow.handle_turn("pause")
    assert not call.flow.reading and call.paces[-1] is None
    call.flow.control("faster")
    assert not call.flow.reading  # a speed button leaves a paused book paused
    call.flow.control("play")
    assert call.flow.reading and call.paces[-1] == 1.25


async def test_a_question_pauses_the_reading():
    call = await reading()
    assert call.flow.handle_turn("what is this about") is False
    assert not call.flow.reading


async def test_the_page_is_told_the_place():
    call = await reading()
    call.said[-1].finish()
    last = call.pushes("drishti.reader")[-1]
    assert (last["index"], last["total"], last["playing"]) == (1, 3, True)
    assert "text" not in last


async def test_another_language_is_translated_before_it_is_spoken():
    call = Call(language="hi", translate="पहला वाक्य नदी के बारे में है।")
    call.load(STORY, action="read")
    assert await call.last() == "पहला वाक्य नदी के बारे में है।"


async def test_hindi_text_needs_no_translation_for_a_hinglish_listener():
    call = Call()
    call.load("यह चिट्ठी आपके लिए है।", action="read")
    assert await call.last() == "यह चिट्ठी आपके लिए है।"
    assert not call.model.requests


async def test_a_failed_translation_is_said_and_the_original_read():
    call = Call(language="hi", translate=None)
    call.load(STORY, action="read")
    said = await call.last()
    assert line("no_translation", "hi") in said and chunk(STORY)[0] in said


async def test_a_failed_translation_is_said_only_once():
    call = Call(language="hi", translate=None)
    call.load(STORY, action="read")
    await call.last()
    call.said[-1].finish()
    assert await call.last() == chunk(STORY)[1]
