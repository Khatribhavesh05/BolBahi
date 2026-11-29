import asyncio
import json
import logging
from typing import Any

try:
    from livekit import rtc
except ImportError:
    class _MockRtc:
        Room = Any
        RemoteParticipant = Any
    rtc = _MockRtc()  # type: ignore

logger = logging.getLogger("agent.ui")

# A purely cosmetic push must not hold up the voice turn, so keep this short.
RPC_TIMEOUT_S = 2.0


class UiBridge:
    """Pushes data to the user's browser over RPC.

    The browser registers the handlers (bolbahi.*). A missing handler or a browser that already left
    must never break the voice call, so failures are logged only. Pushes go only to the user this
    bridge was created for, never to another participant who happens to be in the room.
    """

    def __init__(self, room: rtc.Room, user_identity: str) -> None:
        self._room = room
        self._user_identity = user_identity
        self._tasks: set[asyncio.Task] = set()

    def send(self, method: str, payload: Any) -> None:
        """Push to the page without waiting."""
        self._spawn(self.push(method, payload))

    async def ask(self, method: str, payload: Any, timeout_s: float) -> str | None:
        """Ask the page something that can take a while (a person is answering)."""
        return await self._rpc(method, payload, timeout_s)

    def provider_notice(self, notice: dict[str, Any]) -> None:
        """Tell the page a provider has run out of credit or lost its key, without waiting."""
        self._spawn(self.push("bolbahi.providerNotice", notice))

    def _spawn(self, coro) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def drain(self) -> None:
        """Wait for pushes in flight (used at shutdown and in tests)."""
        if self._tasks:
            await asyncio.gather(*self._tasks, return_exceptions=True)

    def _user(self) -> rtc.RemoteParticipant | None:
        for p in self._room.remote_participants.values():
            if p.identity == self._user_identity:
                return p
        return None

    async def push(self, method: str, payload: Any) -> bool:
        return await self._rpc(method, payload) is not None

    async def _rpc(self, method: str, payload: Any, timeout_s: float = RPC_TIMEOUT_S) -> str | None:
        """The page's answer, or None when it could not be asked or did not answer."""
        user = self._user()
        if user is None:
            logger.info("user is not in the room; skipped %s", method)
            return None
        try:
            reply = await self._room.local_participant.perform_rpc(
                destination_identity=user.identity,
                method=method,
                payload=json.dumps(payload, ensure_ascii=False),
                response_timeout=timeout_s,
            )
            return reply if isinstance(reply, str) else ""
        except Exception as e:
            logger.warning("rpc %s failed: %s", method, e)
            return None
