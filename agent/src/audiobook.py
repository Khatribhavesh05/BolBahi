"""Reading a document aloud, one sentence chunk at a time, with a place, a speed and a pause."""

from collections.abc import AsyncIterator, Awaitable, Callable
from typing import Any

RATES = (0.75, 1.0, 1.25, 1.5)


def nearest_rate(raw: object) -> float:
    try:
        value = float(raw)
    except (TypeError, ValueError):
        return 1.0
    return min(RATES, key=lambda r: abs(r - value)) if value == value else 1.0


class Audiobook:
    def __init__(
        self,
        chunks: list[str],
        *,
        say: Callable[[AsyncIterator[str]], Any],
        prepare: Callable[[str], Awaitable[str]],
        set_pace: Callable[[float | None], Any],
        changed: Callable[[], Any],
        finished: Callable[[], Any],
        position: int = 0,
        rate: float = 1.0,
    ) -> None:
        self.chunks = chunks
        self.index = position if 0 <= position < len(chunks) else 0
        self.rate = nearest_rate(rate)
        self.playing = False
        self._say = say
        self._prepare = prepare
        self._set_pace = set_pace
        self._changed = changed
        self._finished = finished
        self._speech: Any = None

    @property
    def current(self) -> str:
        return self.chunks[self.index] if self.chunks else ""

    def play(self) -> None:
        if not self.playing and self.chunks:
            self.playing = True
            self._speak()

    def pause(self) -> None:
        if not self.playing and self._speech is None:
            return
        speech, self._speech = self._speech, None
        self.playing = False
        if speech is not None:
            if not speech.done():
                speech.interrupt(force=True)
            self._set_pace(None)
        self._changed()

    def act(self, action: str, resume: bool = True) -> None:
        """next, back, slower, faster, play, pause. A spoken command also resumes reading; a speed
        button on the page (`resume=False`) leaves a paused book paused."""
        if action == "pause":
            return self.pause()
        if action == "play":
            return self.play()
        was_playing = self.playing
        self.pause()
        if action == "next":
            self.index = min(self.index + 1, len(self.chunks) - 1)
        elif action == "back":
            self.index = max(self.index - 1, 0)
        elif action in ("slower", "faster"):
            at = RATES.index(self.rate) + (1 if action == "faster" else -1)
            self.rate = RATES[min(max(at, 0), len(RATES) - 1)]
        else:
            return None
        if resume or was_playing:
            self.play()
        else:
            self._changed()
        return None

    def _speak(self) -> None:
        text = self.current

        async def words() -> AsyncIterator[str]:
            yield await self._prepare(text)

        self._set_pace(self.rate)
        self._changed()
        speech = self._speech = self._say(words())
        speech.add_done_callback(self._done)

    def _done(self, speech: Any) -> None:
        if speech is not self._speech:
            return  # paused or moved on
        self._speech = None
        self._set_pace(None)
        if speech.interrupted:  # the user spoke over it: keep the place
            self.playing = False
            self._changed()
        elif self.index + 1 < len(self.chunks):
            self.index += 1
            self._speak()
        else:
            self.playing = False
            self.index = 0
            self._changed()
            self._finished()
