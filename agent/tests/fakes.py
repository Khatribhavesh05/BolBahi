"""Fakes and test harness for BolBahi voice agent and Munim ji flow."""

import asyncio
from typing import Any

from flow import BolBahiFlow


class FakeUi:
    def __init__(self, rpc_handler=None):
        self.rpc_handler = rpc_handler or self.default_rpc
        self.calls = []

    async def default_rpc(self, method: str, data: dict[str, Any]) -> str:
        return '{"ok": true, "spoken_hint": "Ho gaya"}'

    async def ask(self, method: str, data: dict[str, Any], timeout_s: float = 8.0) -> str:
        self.calls.append((method, data))
        return await self.rpc_handler(method, data)

    def send(self, method: str, data: dict[str, Any]) -> None:
        self.calls.append((method, data))


class FakeCall:
    def __init__(self, rpc_handler=None):
        self.said = []
        self.interrupted = 0
        self.ended = 0
        self.language = "hinglish"
        self.ui = FakeUi(rpc_handler)

        self.flow = BolBahiFlow(
            say=self._say,
            interrupt=self._interrupt,
            language=lambda: self.language,
            ui=self.ui,
            end_call=self._end,
        )

    def _say(self, text, record=True):
        self.said.append(text)

    def _interrupt(self):
        self.interrupted += 1

    def _end(self):
        self.ended += 1
