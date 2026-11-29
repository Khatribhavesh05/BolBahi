"""A call has a hard maximum length, so an open session cannot run (and spend minutes) for ever."""

import asyncio
import inspect
import re

import pytest

import agent
from agent import DEFAULT_MAX_CALL_S, max_call_seconds, start_max_call_timer


def test_default_is_eight_hours():
    assert DEFAULT_MAX_CALL_S == 28800
    assert max_call_seconds(None) == 28800
    assert max_call_seconds("") == 28800


def test_the_setting_overrides_it():
    assert max_call_seconds("600") == 600
    assert max_call_seconds("90.5") == 90.5


@pytest.mark.parametrize("bad", ["0", "-5", "abc", "nan", "inf"])
def test_a_bad_value_falls_back_to_the_default(bad):
    assert max_call_seconds(bad) == DEFAULT_MAX_CALL_S


@pytest.mark.parametrize(
    ("raw", "expected"), [("0.0001", 0.0001), (" 600 ", 600.0), ("1e3", 1000.0)]
)
def test_unusual_but_valid_values_are_taken(raw, expected):
    assert max_call_seconds(raw) == expected


class FakeCtx:
    def __init__(self):
        self.shutdowns = []
        self.callbacks = []

    def shutdown(
        self, *, reason
    ):  # keyword only, like the real JobContext.shutdown(reason=...)
        self.shutdowns.append(reason)

    def add_shutdown_callback(self, callback):
        self.callbacks.append(callback)


async def test_the_call_is_closed_when_the_time_is_up():
    ctx = FakeCtx()
    await asyncio.wait_for(start_max_call_timer(ctx, 0.01), 1)
    assert ctx.shutdowns == ["maximum call length"]


async def test_the_clock_waits_exactly_the_configured_time(monkeypatch):
    waited = []

    async def fake_sleep(seconds):
        waited.append(seconds)

    monkeypatch.setattr(agent.asyncio, "sleep", fake_sleep)
    ctx = FakeCtx()
    await start_max_call_timer(ctx, 123.5)
    assert waited == [123.5]  # not early, not late
    assert ctx.shutdowns == ["maximum call length"]


async def test_a_call_that_ends_earlier_is_never_closed_again():
    ctx = FakeCtx()
    task = start_max_call_timer(ctx, 3600)
    assert len(ctx.callbacks) == 1  # the call's own shutdown stops the clock
    await ctx.callbacks[0]()
    with pytest.raises(asyncio.CancelledError):
        await task
    assert task.cancelled() and ctx.shutdowns == []


def test_the_entrypoint_starts_the_clock_from_the_setting():
    """The wiring: deleting this call, or misspelling the setting's name, silently removes the cap."""
    source = inspect.getsource(agent.entrypoint)
    assert re.search(
        r'start_max_call_timer\(\s*ctx,\s*max_call_seconds\(os\.getenv\("MAX_CALL_S"\)\)\s*\)',
        source,
    )
