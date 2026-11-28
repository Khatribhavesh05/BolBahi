"""The user says "No" to "Is there anything else I can help you with?": a fixed goodbye, then the
call closes. Anything else (a "no" to another question, "no, show me jeans") carries on as before."""

import asyncio
from types import SimpleNamespace

import pytest
from livekit.agents.llm import ChatContext, ChatMessage

from closing import (
    CLOSING,
    OFFER_LINES,
    ConversationCloser,
    asks_anything_else,
    closing_for,
    says_nothing_more,
)

ASK = "Is there anything else I can help you with?"


# ---- Drishti's question -----------------------------------------------------------------------------


@pytest.mark.parametrize("language", ["en", "hi", "hinglish"])
def test_the_question_the_prompt_pins_is_recognised(language):
    assert asks_anything_else(OFFER_LINES[language])
    assert asks_anything_else(f"Added to your list. {OFFER_LINES[language]}")




@pytest.mark.parametrize(
    "text",
    [
        "Your order is placed for 1188 rupees, pay on delivery. Anything else?",
        "Anything more I can do for you?",
        "Is there something else I can help you with?",
        "Kya main aapki aur kuch madad kar sakti hoon?",
        "क्या मैं आपकी और कुछ मदद कर सकती हूँ?",
        "Is there anything else I can help you with? 😊",
        'Is there anything else I can help you with?"',
        "Is there anything else I can help you with?)",
        "Anything else? 🙏",
    ],
)
def test_other_ways_of_offering_more_help_are_recognised(text):
    assert asks_anything_else(text)


@pytest.mark.parametrize(
    "text",
    [
        "Shall I place this order?",
        "Which size would you like?",
        "Added to your list.",
        "Here are some tops. Let me know if you want anything else",  # not a question
        "Is there anything else I can help you with? Which size would you like?",  # the last question is the size
        "I can show something else.",
        "Would you like to see more tees?",
        "",
        # questions that narrow the sale: a "no" to them is not goodbye
        "Want to see something else in red?",
        "Would you like to add something else to the list?",
        "Do you want anything else in blue?",
        "Shall I add anything else to the list?",
        "Is there anything else you want to know about this shirt?",
        "Is there anything else you'd like to change in the order?",
        "Aur kuch dikhaun?",
        "Aur kuch chahiye?",  # not the pinned wording: a miss is safe
        "क्या आपको कुछ और चाहिए?",
    ],
)
def test_other_messages_are_not_the_offer(text):
    assert not asks_anything_else(text)


def test_only_the_end_of_a_long_message_is_looked_at():
    filler = (
        "Here is a long description of the tops that were found for you today. " * 4
    )
    assert len(filler) > 200
    assert asks_anything_else(
        filler + OFFER_LINES["en"]
    )  # the offer is last, after plenty of text
    assert not asks_anything_else(
        OFFER_LINES["en"] + " " + filler + "Shall I add it to your list?"
    )
    assert not asks_anything_else(
        OFFER_LINES["en"] + " " + filler.strip()
    )  # not a question at the end


# ---- the user's answer ---------------------------------------------------------------------


@pytest.mark.parametrize(
    "text",
    [
        "No", "no.", "No!", "nope", "Nope.", "nah", "No thanks", "no thank you", "No, thank you.",
        "nothing else", "Nothing", "that's all", "That is all", "that's it", "no that's all",
        "no, that is all", "no that's all for now", "ok no", "no more", "no, nothing else, thanks",
        "no drishti", "bye", "goodbye", "okay thanks bye",
        "nahi", "Nahi.", "nahi, dhanyavaad", "nahi bas", "bas itna hi", "kuch nahi",
        "nahi aur kuch nahi", "aur kuch nahi", "nahi ji", "nahi chahiye", "kuch nahi chahiye",
        "aur kuch nahi chahiye", "नहीं", "नहीं, धन्यवाद", "बस इतना ही", "कुछ नहीं", "नहीं चाहिए",
        "no no no no no no no",  # exactly seven words
    ],
)  # fmt: skip
def test_a_plain_no_is_the_end(text):
    assert says_nothing_more(text)


@pytest.mark.parametrize(
    "text",
    [
        "yes", "yes please", "ok", "thanks", "thank you", "sure", "haan",
        "no, show me jeans", "no wait", "no I want blue", "no, add a red one", "not that one",
        "no?", "nahi?", "nahi lekin red dikhao", "नहीं, लाल दिखाओ", "kuch dikhao", "bas",
        "what about shoes", "I want to buy a shirt", "no the red one is too big", "nahi mujhe jeans chahiye",
        "no I will take two", "", "   ", "...",
        # a no that is followed by something wanted
        "nahi, aur kuch chahiye", "nahi mujhe chahiye", "nahi aur kuch", "aur kuch chahiye", "mujhe kuch chahiye",
        "chahiye", "no it is", "no I am", "no I just", "no the", "no that is right", "no that's right",
        "nahi hai", "nahi to", "no, I also want a belt", "no that is all for now but",
        "not right now", "not now", "no I don't", "no it", "no hi",
        "no no no no no no no no",  # eight words
    ],
)  # fmt: skip
def test_anything_else_carries_on(text):
    assert not says_nothing_more(text)


def test_the_goodbye_follows_the_language_and_defaults_to_english():
    assert closing_for("en") == "You're welcome! Take care."
    assert (
        closing_for("hi") == CLOSING["hi"]
        and closing_for("hinglish") == CLOSING["hinglish"]
    )
    assert closing_for(None) == closing_for("klingon") == CLOSING["en"]


# ---- the assistant: the reply and the closing ---------------------------------------------------


class _Closer:
    """Records what the assistant asks of the closer."""

    def __init__(self):
        self.begun = []
        self.cancelled = 0

    def begin(self, goodbye):
        self.begun.append(goodbye)

    def cancel(self):
        self.cancelled += 1




def _ctx(*messages):
    ctx = ChatContext.empty()
    for role, text in messages:
        ctx.add_message(role=role, content=text)
    return ctx






















# ---- the closer ----------------------------------------------------------------------------------


class _Calls:
    def __init__(self):
        self.closed = []
        self.idle_stopped = 0

    def closer(self, grace_s=0.05, max_s=5.0):
        return ConversationCloser(
            self.closed.append,
            lambda: setattr(self, "idle_stopped", self.idle_stopped + 1),
            grace_s,
            max_s,
        )


async def test_the_call_closes_a_moment_after_the_goodbye_and_not_before():
    calls = _Calls()
    closer = calls.closer(grace_s=0.3)
    closer.begin("Bye!")
    assert closer.active and calls.idle_stopped == 1
    closer.on_assistant_message("Bye!")
    await asyncio.sleep(0.05)
    assert calls.closed == []
    await asyncio.sleep(0.4)
    assert calls.closed == ["the user has nothing more to ask"]


async def test_only_the_whole_uninterrupted_goodbye_closes_the_call():
    calls = _Calls()
    closer = calls.closer()
    closer.on_assistant_message("Bye!")  # before anyone is done: nothing
    closer.begin("Bye!")
    closer.on_assistant_message("Here are some tops.")
    closer.on_assistant_message("Bye", interrupted=False)
    closer.on_assistant_message("Bye!", interrupted=True)
    await asyncio.sleep(0.2)
    assert calls.closed == []
    closer.on_assistant_message("  Bye!  ")  # spacing does not matter
    await asyncio.sleep(0.2)
    assert len(calls.closed) == 1


async def test_a_goodbye_that_never_finishes_closes_the_call_at_the_latest_time():
    calls = _Calls()
    closer = calls.closer(grace_s=5.0, max_s=0.05)
    closer.begin("Bye!")
    await asyncio.sleep(0.3)
    assert len(calls.closed) == 1


async def test_standing_down_cancels_both_timers():
    calls = _Calls()
    closer = calls.closer(grace_s=0.05, max_s=0.1)
    closer.begin("Bye!")
    closer.on_assistant_message("Bye!")
    closer.cancel()
    assert not closer.active
    await asyncio.sleep(0.3)
    assert calls.closed == []


async def test_beginning_again_starts_over_and_closes_once():
    calls = _Calls()
    closer = calls.closer(grace_s=0.05, max_s=0.2)
    closer.begin("Bye!")
    closer.begin("Bye!")
    closer.on_assistant_message("Bye!")
    await asyncio.sleep(0.4)
    assert len(calls.closed) == 1


# ---- following what Drishti says -----------------------------------------------------------------------


class _Session:
    def __init__(self):
        self.handlers = {}

    def on(self, event):
        def register(fn):
            self.handlers[event] = fn
            return fn

        return register




def _said(role, text):
    return SimpleNamespace(item=ChatMessage(role=role, content=[text]))






