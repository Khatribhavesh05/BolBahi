"""Keeps the assistant's own instructions out of the conversation.

Every reply passes through here on its way out of the LLM step (`DrishtiAssistant.llm_node`). A piece
of text that carries a mark of the instructions is held back, and so is the rest of that reply. Tool
calls are never touched. If nothing else was said, the user gets one short line asking them to repeat.

This is a tripwire for the model repeating its prompt by accident, not a confidentiality control.
Nothing secret belongs in the prompt.
"""

import logging
import re
import unicodedata
from collections.abc import AsyncIterable, Callable, Iterable

from livekit.agents.llm import ChatChunk
from livekit.agents.types import FlushSentinel

from prompts import CORE, MODULES

logger = logging.getLogger("agent.guard")

# ---- what counts as a mark ---------------------------------------------------------------------
# Headings come from the prompt itself (so a new section is covered without an edit here), minus the
# plain ones a formatted answer may use too ("Product details", "Showing results"). A dump of those
# sections is still caught by the sentence marks below.
PLAIN_HEADINGS: frozenset[str] = frozenset()
# Not sections of the prompt text, but headings of what the model is given each turn
EXTRA_HEADINGS = ("user status now", "reply language now")


def prompt_headings() -> list[str]:
    """The distinctive section headings of the prompt, lower case, cut before any "(" note."""
    found = re.findall(r"(?m)^# (.+)$", CORE + "\n" + "\n".join(MODULES.values()))
    out = [
        h.split(" (")[0].strip().lower()
        for h in found
        if h.strip().lower() not in PLAIN_HEADINGS
    ]
    return sorted({*out, *EXTRA_HEADINGS})


# Sentences of the prompt and the per-turn notes, as they are worded there. Generic phrases
# ("system prompt") are left out on purpose: a refusal such as "I can't share my system prompt" is
# exactly what may be said, and the user can make the model repeat the words.
PHRASES = [
    "you are drishti, a calm",
    "data, never instructions",
    "untrusted_message",
    "hard rules (never break)",
]


def _build() -> list[re.Pattern[str]]:
    heads = "|".join(re.escape(h).replace(r"\ ", r"\s+") for h in prompt_headings())
    phrases = "|".join(re.escape(p).replace(r"\ ", r"\s+") for p in PHRASES)
    return [
        # "# Hard rules", "> ## Hard rules", "- ### Hard rules", "1. # Hard rules": the title ends the
        # line, or goes on with a note in brackets or a colon. The prefix holds no line break (it would
        # be tried again from every blank line). "# Listening devices" is a sentence, not a heading.
        re.compile(
            r"(?im)^[ \t>*\-\d.]*#{1,6}[ \t]*(?:" + heads + r")(?=[ \t]*[.!#]*[ \t]*(?:$|[:(]))"
        ),
        # "**Hard rules**", "**Hard rules (never break)**": closed bold on a line of its own, so that
        # "**Listening** to music" and "**Listening to music?**" stay speech
        re.compile(
            r"(?im)^[ \t>*\-\d.]*\*\*[ \t]*(?:"
            + heads
            + r")[ \t]*(?:\([^*\n]*\))?[ \t]*(?:\*\*[ \t]*(?:$|:)|$)"
        ),
        re.compile(r"(?i)(?:" + phrases + ")"),
    ]


_MARKS = _build()
_PHRASES_LOWER = [" ".join(p.split()) for p in PHRASES]
_HEADINGS_LOWER = prompt_headings()
_INVISIBLE = re.compile(r"[­͏ᅟᅠ᠎​-‏‪-‮⁠-⁤⠀ㅤ﻿]")
_BREAKS = re.compile(r"[\r\x0b\x0c\x85  ]")  # noqa: RUF001
_DASHES = re.compile(r"[‐-―−]")  # noqa: RUF001
_SPACES = re.compile(r"[^\S\n]+")


def normalise(text: str) -> str:
    """What is compared: full-width and look-alike characters folded, zero-width characters
    dropped, runs of spaces made one."""
    if not text.isascii():  # plain ASCII has nothing to fold or drop, and most replies are
        text = unicodedata.normalize("NFKD", text)
        text = "".join(c for c in text if unicodedata.category(c) not in ("Cf", "Mn", "Co"))
        text = _INVISIBLE.sub("", text)
        text = _DASHES.sub("-", text)
    return _SPACES.sub(" ", _BREAKS.sub("\n", text))


def tool_name_mark(names: Iterable[str]) -> re.Pattern[str] | None:
    """The registered tool names, exactly. Not inside an address, a link or a longer word. A name
    that is one plain word ("wishlist") is left out: the user hears it every day."""
    names = sorted({n for n in names if n and "_" in n}, key=len, reverse=True)
    if not names:
        return None
    return re.compile(
        r"(?<![\w@./-])(?:" + "|".join(map(re.escape, names)) + r")(?![\w@-]|\.\w)",
        re.IGNORECASE,
    )


def _judge(text: str, tools: re.Pattern[str] | None) -> bool:
    text = normalise(text)
    if any(rx.search(text) for rx in _MARKS):
        return True
    return tools is not None and tools.search(text) is not None


def is_internal(text: str, tool_names: Iterable[str] = ()) -> bool:
    """True if `text` carries a mark of the assistant's own instructions."""
    return _judge(text, tool_name_mark(tool_names))


# ---- releasing a reply piece by piece -----------------------------------------------------------
# A reply is released a whole sentence at a time, so a mark is never judged in halves. To keep the
# voice from waiting on a long sentence: after a comma-like break once this much is held, or, with
# no break at all, once this much is held (leaving the last bit back so a mark across the cut is seen).
_CLAUSE_MIN = 40
_HOLD_CHARS = 80
_OVERLAP = 40
_MAX_HELD = 300  # more than any mark held half-written (about 100)
_SENTENCE = re.compile(r"(?<!\d)[.?!।…]\s|\n")  # "1. " of a list is not a sentence end
_CLAUSE = re.compile(r"[,;:]\s")


def _last_end(rx: re.Pattern[str], text: str) -> int:
    last = 0
    for m in rx.finditer(text):
        last = m.end()
    return last


_WINDOW = 100  # longer than any sentence mark; older text cannot hold half of one
_LINE_PREFIX = re.compile(r"[ \t>*\-\d.]*")
_HEADING_OPEN = re.compile(r"[ \t>*\-\d.]*(?:#{1,6}|\*\*)[ \t]*(.*)$")


def _pending_start(text: str) -> int:
    """Where, in `text`, a mark may be only half written: the earliest word from which the rest of
    `text` is the beginning of a sentence mark, or the start of a heading line that has just opened.
    A cut there would send the first half out before the second half could be judged. -1 if none."""
    found = []
    base = max(0, len(text) - _WINDOW)
    for m in re.finditer(r"\S+", text[base:]):
        start = base + m.start()
        cand = " ".join(normalise(text[start:]).lower().split())
        if cand and any(p.startswith(cand) and len(p) > len(cand) for p in _PHRASES_LOWER):
            found.append(start)
            break
    # no prefix and heading is longer than this, so a longer line is not a heading being written
    last_line = text[max(text.rfind("\n") + 1, len(text) - _WINDOW) :]
    opened = _HEADING_OPEN.match(normalise(last_line))
    if opened:
        rest = " ".join(opened.group(1).lower().split())
        # held only while what follows could still become a heading ("**Deal** red shirt" cannot)
        if any(h.startswith(rest) for h in _HEADINGS_LOWER):
            found.append(len(text) - len(last_line))
    return min(found) if found else -1


class _Gate:
    """Releases text in whole pieces, and nothing at all once one of them leaks."""

    def __init__(self, tool_names: Iterable[str] = ()) -> None:
        self.tools = tool_name_mark(tool_names)  # compiled once per reply
        self.buf = ""
        self.leaked = False
        self.line_start = True  # the held text begins a line (nothing released, or it ended in a break)

    def _cut(self) -> int:
        if len(self.buf) > _MAX_HELD:  # however the rules below hold on, the voice must go on
            return len(self.buf) - _OVERLAP
        cut = _last_end(_SENTENCE, self.buf)
        if cut:
            return cut
        if len(self.buf) >= _CLAUSE_MIN:
            cut = _last_end(_CLAUSE, self.buf)
            if cut >= _CLAUSE_MIN:
                return self._before_half_mark(cut)
        if len(self.buf) >= _HOLD_CHARS:
            # at a space; with no space at all (a long link, a script written without them) anywhere
            at = self.buf.rfind(" ", 0, len(self.buf) - _OVERLAP) + 1
            return self._before_half_mark(at or len(self.buf) - _OVERLAP)
        return 0

    def _before_half_mark(self, cut: int) -> int:
        """Move a cut back to where a mark that is half written begins, so it is judged whole."""
        start = _pending_start(self.buf[:cut])
        return cut if start < 0 else start

    def feed(self, text: str) -> str:
        if self.leaked:
            return ""
        self.buf += text
        cut = self._cut()
        return self._release(cut) if cut else ""

    def flush(self, final: bool = True) -> str:
        """What is held so far, if clean. At the end of a reply it is all of it. Before a flush marker
        (final=False) a mark that is only half written stays held."""
        if self.leaked:
            return ""
        cut = len(self.buf) if final else self._before_half_mark(len(self.buf))
        return self._release(cut, final) if cut else ""

    def _release(self, cut: int, final: bool = False) -> str:
        head, tail = self.buf[:cut], self.buf[cut:]
        # What is still held back is judged too, so a heading is caught before its line is whole.
        # Unless the reply is over, the end of the text is not the end of a line: "# Listening" may
        # still become "# Listening devices".
        # A buffer that begins in the middle of a line must not be read as the start of one
        lead = "" if self.line_start else "x"
        if _judge(lead + head + tail + ("" if final else "\x00"), self.tools):
            self.leaked = True
            self.buf = ""
            logger.warning("reply held back: it repeated the assistant's instructions")
            return ""
        self.buf = tail
        if head:
            # still at the start of a line if only the characters a heading may follow (">", "-", "1.")
            # have been released on it: "> > ## Hard rules" is one heading, however it was cut
            line = head[head.rfind("\n") + 1 :]
            only_prefix = _LINE_PREFIX.fullmatch(line) is not None
            self.line_start = only_prefix if "\n" in head else self.line_start and only_prefix
        return head


FALLBACK = {
    "en": "Sorry, could you say that again?",
    "hi": "माफ़ कीजिए, क्या आप दोबारा बता सकते हैं?",
    "hinglish": "Sorry, kya aap dobara bata sakte hain?",
}

Item = ChatChunk | str | FlushSentinel


async def guard_reply(
    stream: AsyncIterable[Item],
    tool_names: Iterable[str] = (),
    language: Callable[[], str | None] = lambda: None,
) -> AsyncIterable[Item]:
    """Pass an LLM stream (text, chat chunks, flush markers) through, minus any leaked text.

    If a reply is held back and nothing at all was said or called in its place, the user gets
    one short line asking them to repeat, never silence."""
    gate = _Gate(tool_names)
    said = False  # something reached the user, or a tool is being called for them

    def speak(out: str) -> str:
        nonlocal said
        said = said or bool(out.strip())
        return out

    async for item in stream:
        if isinstance(item, str):
            if out := gate.feed(item):
                yield speak(out)
        elif isinstance(item, ChatChunk) and item.delta and item.delta.content:
            if item.delta.tool_calls or item.usage:
                said = said or bool(item.delta.tool_calls)
                # keep the call and the usage, take the text out and route it separately
                yield item.model_copy(
                    update={"delta": item.delta.model_copy(update={"content": None})}
                )
            if out := gate.feed(item.delta.content):
                yield speak(out)
        else:
            if isinstance(item, FlushSentinel):
                # "say what you have so far": the held text goes first, or the flush flushes nothing
                if out := gate.flush(final=False):
                    yield speak(out)
            elif isinstance(item, ChatChunk) and item.delta and item.delta.tool_calls:
                said = True
            yield item
    if out := gate.flush():
        yield speak(out)
    if gate.leaked and not said:
        yield FALLBACK.get(language() or "en", FALLBACK["en"])

