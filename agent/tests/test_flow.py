"""Read, reply, confirm, cancel and stop: code decides, not the model."""

import asyncio

import pytest

from flow import ConversationFlow
from lines import line
from tools.messages import MessageStore


class Speech:
    def __init__(self, text):
        self.text, self.interrupted, self._done, self._callbacks = text, False, False, []

    def done(self):
        return self._done

    def add_done_callback(self, callback):
        self._callbacks.append(callback)

    def finish(self, interrupted=False):
        self.interrupted, self._done = interrupted, True
        for callback in self._callbacks:
            callback(self)


class Call:
    def __init__(self, timeout_s=30.0, language="hinglish"):
        self.said, self.pushed, self.ended, self.dictating, self.idle = [], [], 0, [], 0
        self.store = MessageStore.load()
        self.flow = ConversationFlow(
            self.store,
            say=self._say,
            language=lambda: language,
            push=lambda method, payload: self.pushed.append((method, payload)),
            end=self._end,
            set_dictating=self.dictating.append,
            resume_idle=self._idle,
            timeout_s=timeout_s,
        )

    def _say(self, text):
        self.said.append(Speech(text))
        return self.said[-1]

    def _end(self):
        self.ended += 1

    def _idle(self):
        self.idle += 1

    @property
    def last(self):
        return self.said[-1].text

    def hear(self):
        self.said[-1].finish()

    def sent(self, contact="Beti"):
        return [m["text"] for m in self.store.thread(contact) if m["from"] == "you"]


def drafted(call, text="Main aa raha hoon"):
    assert call.flow.start_reply("Beti") is None
    call.hear()
    assert call.flow.handle_turn(text)
    return call


async def test_reading_speaks_the_exact_message_and_shows_it():
    call = Call()
    assert call.flow.read_latest("meri beti") is None  # nothing left for the model to say
    assert call.store.latest("Beti") in call.last
    assert call.pushed[-1][0] == "drishti.showMessages"
    assert call.pushed[-1][1]["contact"] == "Beti"
    assert not call.flow.busy


async def test_a_scam_message_is_preceded_by_the_warning():
    call = Call()
    call.flow.read_latest("bank")
    warning = line("scam_warning", "hinglish")
    assert call.last.startswith(warning)
    assert "http" not in call.last


async def test_an_unknown_contact_goes_back_to_the_model():
    call = Call()
    answer = call.flow.read_latest("Sunita")
    assert "Beti" in answer and not call.said


async def test_dictation_is_taken_word_for_word_and_read_back():
    call = drafted(Call(), "Haan beta, bas itna hi, ruko mat.")
    assert "Haan beta, bas itna hi, ruko mat." in call.last
    assert call.ended == 0 and call.sent() == []
    assert call.dictating == [True, False]


async def test_only_a_yes_after_the_whole_read_back_sends():
    call = drafted(Call())
    call.hear()
    assert call.flow.handle_turn("Haan")
    assert call.sent() == ["Main aa raha hoon"]
    assert call.last == line("reply_sent", "hinglish")
    assert not call.flow.busy


@pytest.mark.parametrize("state", ["playing", "interrupted"])
async def test_a_yes_over_an_unfinished_read_back_reads_it_again(state):
    call = drafted(Call())
    read_back = call.last
    if state == "interrupted":
        call.said[-1].finish(interrupted=True)
    call.flow.handle_turn("haan")
    assert call.sent() == [] and call.last == read_back and call.flow.busy
    call.hear()
    call.flow.handle_turn("haan")
    assert call.sent() == ["Main aa raha hoon"]


async def test_endless_interruptions_end_in_a_cancel():
    call = drafted(Call())
    for _ in range(3):
        call.said[-1].finish(interrupted=True)
        call.flow.handle_turn("haan")
    assert not call.flow.busy and call.sent() == []


async def test_no_cancels_even_while_the_read_back_plays():
    call = drafted(Call())
    call.flow.handle_turn("nahi")
    assert not call.flow.busy and call.sent() == []
    assert call.last == line("cancelled", "hinglish")


async def test_an_unclear_answer_is_asked_once_more_then_cancelled():
    call = drafted(Call())
    call.hear()
    call.flow.handle_turn("theek hai")
    assert call.flow.busy and line("unclear_yes_no", "hinglish") in call.last
    call.hear()
    call.flow.handle_turn("shayad")
    assert not call.flow.busy and call.sent() == []


async def test_silence_cancels():
    call = drafted(Call(timeout_s=0.01))
    call.hear()
    await asyncio.sleep(0.05)
    assert not call.flow.busy and call.sent() == []
    assert call.last == line("cancelled", "hinglish") and call.idle == 1
    call.flow.handle_turn("haan")  # a late yes confirms nothing
    assert call.sent() == []


async def test_the_wait_starts_after_the_line_has_played():
    call = Call(timeout_s=0.01)
    call.flow.start_reply("Beti")
    await asyncio.sleep(0.05)
    assert call.flow.busy


@pytest.mark.parametrize("stage", ["idle", "dictating", "confirming"])
async def test_stop_ends_from_every_state_and_sends_nothing(stage):
    call = Call()
    if stage == "dictating":
        call.flow.start_reply("Beti")
    if stage == "confirming":
        drafted(call)
        call.hear()
    assert call.flow.handle_turn("Ruko")
    assert call.ended == 1 and not call.flow.busy and call.sent() == []
    call.flow.stop()
    assert call.ended == 1  # once


async def test_after_a_stop_nothing_more_is_started():
    call = Call()
    call.flow.stop()
    call.flow.read_latest("Beti")
    call.flow.start_reply("Beti")
    assert call.said == [] and not call.flow.busy


async def test_words_given_in_the_request_are_used_only_if_the_user_said_them():
    call = Call()
    call.flow.start_reply("Beti", "main kal aaunga", heard="Beti ko bolo main kal aaunga.")
    assert "main kal aaunga" in call.last and call.flow.busy
    call.flow.start_reply("Beti", "I will give you money", heard="Beti ko reply karo")
    assert call.last == line("ask_reply", "hinglish", contact="Beti")


async def test_a_new_task_replaces_the_pending_one():
    call = drafted(Call())
    call.hear()
    call.flow.read_latest("Rahul")
    assert not call.flow.busy
    assert not call.flow.handle_turn("haan")
    assert call.sent() == []


async def test_an_ordinary_turn_is_left_to_the_model():
    assert not Call().flow.handle_turn("Beti ka message padho")


async def test_finishing_says_goodbye_then_ends():
    call = Call()
    call.flow.finish()
    assert call.ended == 0
    call.hear()
    assert call.ended == 1


@pytest.mark.parametrize("late", ["haan", "nahi"])
async def test_a_late_answer_gets_a_fixed_reply_not_a_guess_from_the_model(late):
    call = drafted(Call(timeout_s=0.01))
    call.hear()
    await asyncio.sleep(0.05)
    assert call.flow.takes(late)
    assert call.flow.handle_turn(late)
    assert call.last == line("nothing_waiting", "hinglish") and call.sent() == []


async def test_a_second_yes_after_sending_sends_nothing_more():
    call = drafted(Call())
    call.hear()
    call.flow.handle_turn("haan")
    call.flow.handle_turn("haan")
    assert call.sent() == ["Main aa raha hoon"]
    assert call.last == line("nothing_waiting", "hinglish")


async def test_a_yes_after_the_talk_has_moved_on_is_for_the_model():
    call = drafted(Call())
    call.hear()
    call.flow.handle_turn("nahi")
    assert not call.flow.handle_turn("Rahul ka message padho")
    assert not call.flow.takes("haan")
    assert not call.flow.handle_turn("haan")


def test_a_yes_with_nothing_before_it_is_for_the_model():
    assert not Call().flow.takes("haan")
