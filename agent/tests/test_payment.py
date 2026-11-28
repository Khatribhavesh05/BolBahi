"""The practice payment: who and how much, one clear yes, and a PIN the agent never sees."""

import asyncio

import pytest
from test_flow import Speech

from flow import ConversationFlow
from lines import line
from speech import speakable
from tools.messages import MessageStore
from tools.payees import PayeeList, whole_amount

SHARMA = "Sharma General Store"


@pytest.mark.parametrize(
    "said",
    ["Sharma store", "sharma general store", "Sharma ji", "शर्मा स्टोर", "शर्मा जनरल स्टोर", "Sharma store ko"],
)
def test_the_payee_is_found_by_the_names_people_say(said):
    assert PayeeList.load().find(said) == SHARMA


@pytest.mark.parametrize("said", ["", "Verma store", "store", "Sharm", "Sharma and Gupta"])
def test_an_unknown_or_double_payee_is_not_guessed(said):
    assert PayeeList.load().find(said) is None


@pytest.mark.parametrize(("raw", "amount"), [(240, 240), (240.0, 240), (1, 1), (10_000, 10_000)])
def test_whole_rupees_in_range(raw, amount):
    assert whole_amount(raw) == amount


@pytest.mark.parametrize("raw", [0, -5, 240.5, 10_001, None, "240", True, float("nan"), float("inf")])
def test_other_amounts_are_refused(raw):
    assert whole_amount(raw) is None


class Call:
    def __init__(self, pin="submitted", language="hinglish", timeout_s=30.0):
        self.said, self.pushed, self.mic, self.opened, self.ended, self.idle = [], [], [], [], 0, 0
        self.answer: asyncio.Future | None = None
        self.pin = pin  # "submitted", "cancelled", None, an Exception, or "wait"
        self.flow = ConversationFlow(
            MessageStore.load(),
            payees=PayeeList.load(),
            say=self._say,
            language=lambda: language,
            push=lambda method, payload: self.pushed.append((method, payload)),
            end=self._end,
            set_mic=self.mic.append,
            open_pin=self._open_pin,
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

    async def _open_pin(self, details):
        self.opened.append(details)
        if self.pin == "wait":
            self.answer = asyncio.get_running_loop().create_future()
            return await self.answer
        if isinstance(self.pin, Exception):
            raise self.pin
        return self.pin

    @property
    def last(self):
        return self.said[-1].text

    def hear(self):
        self.said[-1].finish()

    @property
    def status(self):
        return [p for m, p in self.pushed if m == "drishti.showPayment"][-1]["status"]


async def settle():
    for _ in range(5):
        await asyncio.sleep(0)


async def confirmed(**kwargs):
    call = Call(**kwargs)
    call.flow.start_payment("Sharma store", 240, heard="Sharma store ko 240 rupaye bhejo")
    call.hear()
    call.flow.handle_turn("haan")
    return call


async def test_the_payee_and_amount_are_read_back_before_anything():
    call = Call()
    assert call.flow.start_payment("Sharma store", 240) is None
    assert call.last == line("confirm_payment", "hinglish", payee=SHARMA, amount="240")
    assert call.flow.busy and call.mic == [] and call.opened == []
    assert call.status == "waiting"


@pytest.mark.parametrize(
    ("payee", "amount", "heard"),
    [("", 240, ""), ("Verma", 240, ""), ("Sharma store", None, ""), ("Sharma store", 0, ""),
     ("Sharma store", 99999, ""), ("Sharma store", 240.5, ""),
     ("Sharma store", 2400, "Sharma store ko 240 rupaye bhejo")],
)
async def test_missing_or_wrong_details_go_back_to_the_model(payee, amount, heard):
    call = Call()
    assert isinstance(call.flow.start_payment(payee, amount, heard=heard), str)
    assert not call.flow.busy and call.said == []


async def test_an_amount_written_with_a_comma_matches():
    call = Call()
    assert call.flow.start_payment("Sharma store", 1200, heard="Sharma store ko 1,200 bhejo") is None


@pytest.mark.parametrize("answer", ["theek hai", "haan lekin 200 karo", "hmm", "ok"])
async def test_a_vague_answer_opens_nothing(answer):
    call = Call()
    call.flow.start_payment("Sharma store", 240)
    call.hear()
    call.flow.handle_turn(answer)
    await settle()
    assert call.opened == [] and call.mic == []


async def test_no_cancels():
    call = Call()
    call.flow.start_payment("Sharma store", 240)
    call.hear()
    call.flow.handle_turn("nahi")
    assert not call.flow.busy and call.status == "cancelled" and call.opened == []


async def test_silence_cancels():
    call = Call(timeout_s=0.01)
    call.flow.start_payment("Sharma store", 240)
    call.hear()
    await asyncio.sleep(0.05)
    assert not call.flow.busy and call.status == "cancelled" and call.opened == []


async def test_a_yes_over_the_read_back_opens_nothing():
    call = Call()
    call.flow.start_payment("Sharma store", 240)
    call.flow.handle_turn("haan")
    await settle()
    assert call.opened == [] and call.mic == []


async def test_yes_turns_the_mic_off_at_once_and_opens_the_pin_after_the_warning():
    call = await confirmed(pin="wait")
    assert call.mic == [False]
    assert call.last == line("pin_prompt", "hinglish")
    await settle()
    assert call.opened == []  # not before the warning has played
    call.hear()
    await settle()
    assert call.opened == [{"payee": SHARMA, "amount": 240}]
    assert call.flow.busy and call.mic == [False]
    call.answer.set_result("submitted")
    await settle()
    assert call.mic == [False, True]
    assert call.last == line("payment_ok", "hinglish")
    assert call.status == "success" and not call.flow.busy and call.idle == 1


@pytest.mark.parametrize("pin", ["cancelled", None, "", "ok", "ignored", "4821", RuntimeError("rpc")])
async def test_anything_but_submitted_is_a_cancel(pin):
    call = await confirmed(pin=pin)
    call.hear()
    await settle()
    assert call.status == "cancelled" and call.mic == [False, True]
    assert call.last == line("cancelled", "hinglish") and not call.flow.busy


async def test_words_arriving_during_the_pin_are_ignored():
    call = await confirmed(pin="wait")
    call.hear()
    await settle()
    said = len(call.said)
    for words in ["haan", "nahi", "chaar aath do ek", "Rahul ka message padho"]:
        assert call.flow.takes(words) and call.flow.handle_turn(words)
    assert len(call.said) == said and call.flow.busy
    assert call.flow.start_payment("Gupta", 10) is None and call.flow.read_latest("Beti") is None
    assert len(call.said) == said
    call.answer.set_result("submitted")


async def test_stopping_during_the_pin_ends_and_confirms_nothing():
    call = await confirmed(pin="wait")
    call.hear()
    await settle()
    call.flow.stop()
    assert call.ended == 1
    call.answer.set_result("submitted")
    await settle()
    assert call.last == line("pin_prompt", "hinglish") and call.status != "success"


async def test_a_second_yes_does_not_pay_twice():
    call = await confirmed()
    call.hear()
    await settle()
    call.flow.handle_turn("haan")
    await settle()
    assert len(call.opened) == 1 and call.last == line("nothing_waiting", "hinglish")


@pytest.mark.parametrize(
    ("language", "words"),
    [("hinglish", "do sau chaalees rupaye"), ("hi", "दो सौ चालीस रुपये"), ("en", "two hundred forty rupees")],
)
def test_the_amount_is_spoken_in_words(language, words):
    text = line("confirm_payment", language, payee=SHARMA, amount="240")
    spoken = speakable(text)
    assert "240" not in spoken
    if language == "en":
        assert words in spoken
