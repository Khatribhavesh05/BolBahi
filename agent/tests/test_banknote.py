"""The banknote check: only a clear, known value is named, and never a guess."""

import asyncio
import json

import pytest
from test_flow import Speech

from flow import ConversationFlow
from lines import line
from speech import speakable
from tools.banknote import read_result
from tools.messages import MessageStore


def result(**values):
    return json.dumps(values)


@pytest.mark.parametrize("value", [10, 20, 50, 100, 200, 500])
def test_a_known_value_is_accepted(value):
    assert read_result(result(status="identified", denomination=value)) == ("identified", value)


@pytest.mark.parametrize(
    "raw",
    [None, "", "ignored", "not json", "[1]", result(status="identified"),
     result(status="identified", denomination=2000), result(status="identified", denomination=1),
     result(status="identified", denomination="500"), result(status="identified", denomination=500.5),
     result(status="identified", denomination=True), result(status="ok", denomination=500)],
)
def test_anything_else_names_no_note(raw):
    status, value = read_result(raw)
    assert status != "identified" and value is None


@pytest.mark.parametrize("status", ["uncertain", "error", "denied", "cancelled"])
def test_the_other_answers_are_kept(status):
    assert read_result(result(status=status, denomination=500)) == (status, None)


class Call:
    def __init__(self, answer=None, language="hinglish"):
        self.said, self.asked, self.mic, self.ended, self.idle = [], 0, [], 0, 0
        self.future: asyncio.Future | None = None
        self.answer = answer if answer is not None else result(status="identified", denomination=500)
        self.flow = ConversationFlow(
            MessageStore.load(),
            say=self._say,
            language=lambda: language,
            push=lambda *_: None,
            end=self._end,
            set_mic=self.mic.append,
            capture_note=self._capture,
            resume_idle=self._idle,
        )

    def _say(self, text):
        self.said.append(Speech(text))
        return self.said[-1]

    def _end(self):
        self.ended += 1

    def _idle(self):
        self.idle += 1

    async def _capture(self):
        self.asked += 1
        if self.answer == "wait":
            self.future = asyncio.get_running_loop().create_future()
            return await self.future
        if isinstance(self.answer, Exception):
            raise self.answer
        return self.answer

    @property
    def last(self):
        return self.said[-1].text


async def settle():
    for _ in range(5):
        await asyncio.sleep(0)


async def looking(**kwargs):
    call = Call(**kwargs)
    assert call.flow.identify_note() is None
    call.said[-1].finish()
    await settle()
    return call


async def test_the_camera_opens_only_after_it_is_announced():
    call = Call()
    call.flow.identify_note()
    await settle()
    assert call.last == line("camera_on", "hinglish") and call.asked == 0 and call.flow.busy


async def test_a_clear_note_is_named():
    call = await looking()
    assert call.asked == 1 and call.last == line("note_result", "hinglish", amount="500")
    assert not call.flow.busy and call.idle == 1
    assert call.mic == []  # the mic stays on, so "ruko" works while the camera is on


@pytest.mark.parametrize(
    ("answer", "key"),
    [(result(status="uncertain"), "note_unsure"), (result(status="error"), "note_error"),
     (result(status="denied"), "camera_denied"), (result(status="cancelled"), "cancelled"),
     ("garbage", "note_error"), (result(status="identified", denomination=999), "note_unsure"),
     (RuntimeError("rpc"), "note_error")],
)
async def test_every_other_outcome_says_so_and_names_nothing(answer, key):
    call = await looking(answer=answer)
    assert call.last == line(key, "hinglish") and not call.flow.busy


async def test_other_words_are_ignored_while_the_camera_is_on():
    call = await looking(answer="wait")
    said = len(call.said)
    assert call.flow.takes("kitne ka hai") and call.flow.handle_turn("kitne ka hai")
    assert call.flow.read_latest("Beti") is None and call.flow.start_payment("Sharma", 10) is None
    assert call.flow.identify_note() is None
    assert len(call.said) == said and call.asked == 1
    call.future.set_result(result(status="uncertain"))


async def test_stop_while_the_camera_is_on_names_nothing():
    call = await looking(answer="wait")
    call.flow.handle_turn("ruko")
    assert call.ended == 1
    call.future.set_result(result(status="identified", denomination=500))
    await settle()
    assert call.last == line("camera_on", "hinglish")


async def test_a_new_check_replaces_a_waiting_confirmation():
    call = Call()
    call.flow.start_payment("Sharma store", 240)
    call.flow.identify_note()
    call.said[-1].finish()
    await settle()
    assert not call.flow.busy and call.asked == 1


@pytest.mark.parametrize(
    ("language", "words"),
    [("hinglish", "paanch sau rupaye"), ("hi", "पाँच सौ रुपये"), ("en", "five hundred rupee")],
)
def test_the_value_is_spoken_in_words(language, words):
    spoken = speakable(line("note_result", language, amount="500"))
    assert "500" not in spoken and words in spoken
