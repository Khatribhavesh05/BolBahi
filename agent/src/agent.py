"""Drishti, the DrishtiPath voice agent: speech in, a reply in the user's language, speech out.

Drishti reads and explains documents. What happens to a document, reading aloud
and the stop command are handled in flow.py.
"""

import asyncio
import contextlib
import json
import logging
import math
import os
import re
import time
from collections.abc import AsyncIterable, Callable

from dotenv import load_dotenv
from livekit import rtc
from livekit.agents import (
    Agent,
    AgentServer,
    AgentSession,
    ConversationItemAddedEvent,
    JobContext,
    JobProcess,
    MetricsCollectedEvent,
    StopResponse,
    TurnHandlingOptions,
    UserStateChangedEvent,
    cli,
    room_io,
)
from livekit.agents.llm import ChatChunk, ChatContext, ChatMessage, Tool
from livekit.agents.types import NOT_GIVEN, FlushSentinel
from livekit.agents.utils import is_given
from livekit.agents.voice.agent import ModelSettings
from livekit.agents.voice.generation import update_instructions
from livekit.plugins import ai_coustics, anthropic, deepgram, google, sarvam, silero

from audiobook import nearest_rate
from documents import MAX_CHARS, make_document
from flow import ConversationFlow
from guard import guard_reply
from idle import REMINDER_AFTER_S, IdleWatch
from language import EXTRA_LANGUAGES, Language
from languages import ALL_LANGUAGES, SPEAKERS, next_language, speech_tag
from prompts import build_instructions
from provider_notice import NoticeOnce
from provider_notice import classify as classify_error
from reader import Reader, llm_ask
from speech import make_speak_transform, speak_transform
from state import CallState
from tools.agent_tools import build_tools
from tools.stop import is_stop
from ui import UiBridge

logger = logging.getLogger("agent")

# .env.local first (it wins), then .env; neither overrides a variable already set
load_dotenv(".env.local")
load_dotenv(".env")

AGENT_NAME = "drishti-voice-agent"
DEFAULT_LANGUAGE: Language = "hinglish"
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


_UUID = re.compile(
    r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}", re.IGNORECASE
)

_IDENTITY = re.compile(r"[A-Za-z0-9_.:-]{1,128}")

# How long to wait for the user's expected name to appear in the room before taking the first
# user who did (a name the page and the agent no longer agree on must not leave a silent call).
IDENTITY_WAIT_S = 3.0

# A call is closed after this long however it is going: every call spends speech and model minutes,
# and the page can open one without logging in, so a client that keeps audio flowing must not hold
# a session open for ever. MAX_CALL_S overrides it; 0 or a bad value falls back to the default.
DEFAULT_MAX_CALL_S = 30 * 60.0

def max_call_seconds(raw: str | None) -> float:
    """The longest a call may last, from the MAX_CALL_S setting (seconds)."""
    try:
        value = float(raw) if raw not in (None, "") else DEFAULT_MAX_CALL_S
    except ValueError:
        return DEFAULT_MAX_CALL_S
    return value if math.isfinite(value) and value > 0 else DEFAULT_MAX_CALL_S


def user_identity_for(session_id: str) -> str | None:
    """The room identity the page's token gave the user ("user-<sessionId>", a UUID), or None when
    the job carries no usable sessionId. Only used when the job metadata names no identity."""
    return f"user-{session_id}" if _UUID.fullmatch(session_id or "") else None

def parse_user_identity(raw: str | None, session_id: str) -> str | None:
    """The user's room identity: the `userIdentity` the token API put in the dispatch metadata
    (one name, written once by the token API, used for both the token and this job), or, when it is
    not sent, the name derived from the sessionId. None when neither is usable."""
    try:
        data = json.loads(raw or "{}")
    except json.JSONDecodeError:
        data = {}
    named = data.get("userIdentity") if isinstance(data, dict) else None
    if isinstance(named, str) and _IDENTITY.fullmatch(named):
        return named
    return user_identity_for(session_id)

async def resolve_user_identity(
    ctx: JobContext, expected: str | None, wait_s: float = IDENTITY_WAIT_S
) -> str:
    """The identity of the user to pin the call to.

    The expected name is used when that participant is in the room (it normally already is: the
    job is dispatched when they join). If it does not appear within `wait_s`, or the job named
    nobody, the first ordinary participant is taken instead, as before, and the mismatch is
    logged: the call is never left listening to nobody."""
    if expected is not None:
        if any(p.identity == expected for p in ctx.room.remote_participants.values()):
            return expected
        try:
            joined = await asyncio.wait_for(
                ctx.wait_for_participant(identity=expected), timeout=wait_s
            )
            return joined.identity
        except TimeoutError:
            logger.warning(
                "expected user identity did not join within %ss; taking the first participant",
                wait_s,
            )
    user = await ctx.wait_for_participant(
        kind=rtc.ParticipantKind.PARTICIPANT_KIND_STANDARD
    )
    return user.identity


class StartupTimer:
    """Milliseconds from the start of a call's job to each step of its start-up, logged as one
    "startup" line so connection time can be compared between versions."""

    def __init__(self, clock=time.monotonic) -> None:
        self._clock = clock
        self._t0 = clock()
        self._marks: dict[str, int] = {}
        self._spans: dict[str, int] = {}

    def mark(self, step: str) -> None:
        self._marks[step] = round((self._clock() - self._t0) * 1000)

    def summary(self) -> dict[str, int]:
        return dict(self._marks)

    def start_span(self, step: str) -> Callable[[], None]:
        """For work that runs beside the other steps (the room connection, the history read): call
        the returned function when it finishes to record how long it took in all. The marks only
        show how long the call waited for it, which can be far less."""
        began = self._clock()

        def done() -> None:
            self._spans.setdefault(step, round((self._clock() - began) * 1000))

        return done

    def spans(self) -> dict[str, int]:
        return dict(self._spans)

# The join time the team aims for: from the job starting to Drishti being ready to listen. A call
# slower than this is logged as a warning with the step that took longest. JOIN_TARGET_S overrides.
DEFAULT_JOIN_TARGET_S = 3.0

def join_target_seconds(raw: str | None) -> float:
    """The join-time target from the JOIN_TARGET_S setting (seconds); a bad value falls back."""
    try:
        value = float(raw) if raw not in (None, "") else DEFAULT_JOIN_TARGET_S
    except ValueError:
        return DEFAULT_JOIN_TARGET_S
    return value if math.isfinite(value) and value > 0 else DEFAULT_JOIN_TARGET_S

def join_report(
    marks: dict[str, int], target_s: float, spans: dict[str, int] | None = None
) -> dict[str, object]:
    """How long Drishti took to be ready to listen ("ready" mark, ms), against the target, and the
    start-up step that took longest: the gap between two marks (the order they were made), or the
    full length of a step that ran beside the others (`spans`), whichever is longer."""
    ready = marks.get("ready")
    if ready is None:
        return {
            "ready_ms": None,
            "target_ms": round(target_s * 1000),
            "over_target": False,
        }
    slowest, slowest_ms, previous = None, -1, 0
    for step, at in marks.items():
        if step == "ready":
            break
        if at - previous > slowest_ms:
            slowest, slowest_ms = step, at - previous
        previous = at
    for step, took in (spans or {}).items():
        if took > slowest_ms:
            slowest, slowest_ms = step, took
    return {
        "ready_ms": ready,
        "target_ms": round(target_s * 1000),
        "over_target": ready > target_s * 1000,
        "slowest_step": slowest,
        "slowest_ms": max(slowest_ms, 0),
    }

def log_join_time(timings: StartupTimer, raw_target: str | None) -> int:
    """Log the join time (a warning when over the target) and return the level it was logged at."""
    spans = timings.spans()
    report = join_report(timings.summary(), join_target_seconds(raw_target), spans)
    report["spans"] = (
        spans  # how long the overlapping work took in all, for whoever reads the log
    )
    level = logging.WARNING if report["over_target"] else logging.INFO
    logger.log(level, "join time %s", json.dumps(report))
    return level


def parse_job_metadata(raw: str | None) -> tuple[str, Language]:
    """Read {"sessionId", "language"} from the dispatch metadata, trusting nothing.

    Returns (session_id safe to log, starting language). A bad value never crashes the job.
    """
    try:
        data = json.loads(raw or "{}")
    except json.JSONDecodeError:
        logger.warning("job metadata is not valid JSON; ignoring it")
        data = {}
    if not isinstance(data, dict):
        logger.warning("job metadata is not an object; ignoring it")
        data = {}
    language = data.get("language")
    if language not in ALL_LANGUAGES:
        language = DEFAULT_LANGUAGE
    return _CONTROL.sub("", str(data.get("sessionId", "")))[:64], language


class VoiceClaude(anthropic.LLM):
    """Claude with low effort on every request.

    Haiku 5.5 defaults to medium effort with adaptive thinking, which adds
    latency before the first spoken word. The plugin has no init option for it,
    so it is passed per request.
    """

    def chat(self, *, extra_kwargs=NOT_GIVEN, **kwargs):
        extra = {"output_config": {"effort": os.environ.get("LLM_EFFORT", "low")}}
        if is_given(extra_kwargs):
            extra.update(extra_kwargs)
        return super().chat(extra_kwargs=extra, **kwargs)

def build_llm():
    """Pick the LLM from LLM_PROVIDER (google | anthropic | openai); LLM_MODEL names the model."""
    provider = os.environ.get("LLM_PROVIDER", "google")
    model = os.environ.get("LLM_MODEL")
    if not model:
        raise ValueError("LLM_MODEL is not set")
    if provider == "google":
        # No sampling params (temperature, top_p, ...): Gemini 3.x+ rejects them.
        # Low thinking keeps voice latency down. gemini-3.8-flash rejects "minimal"
        # (400 INVALID_ARGUMENT); override with LLM_THINKING_LEVEL if that changes.
        level = os.environ.get("LLM_THINKING_LEVEL", "low")
        if level == "none":  # models without thinking levels, e.g. gemini-2.5-*
            return google.LLM(model=model)
        return google.LLM(model=model, thinking_config={"thinking_level": level})
    if provider == "anthropic":
        # LLM_MODEL=claude-haiku-5-5 is the cheapest current Claude model.
        kwargs = {}
        workspace_id = os.environ.get("ANTHROPIC_WORKSPACE_ID")
        if workspace_id:
            # Needed when the API key is not scoped to a workspace.
            import anthropic as anthropic_sdk

            kwargs["client"] = anthropic_sdk.AsyncAnthropic(
                default_headers={"anthropic-workspace-id": workspace_id}
            )
        # Anthropic's "strict" tool mode caps a request at 20 strict tools and at 16 parameters
        # with a union type, and strict mode turns every optional parameter into one. This
        # assistant has 18 tools and more optional parameters than that, so a logged-in
        # user's first turn failed with HTTP 400. The tools check their own arguments, so
        # the ordinary schema is used (ANTHROPIC_STRICT_TOOLS=1 switches strict back on).
        kwargs["_strict_tool_schema"] = os.environ.get("ANTHROPIC_STRICT_TOOLS") == "1"
        return VoiceClaude(model=model, caching="ephemeral", **kwargs)
    if provider == "openai":
        from livekit.plugins import openai

        return openai.LLM(model=model)  # reads OPENAI_API_KEY, e.g. gpt-4o-mini
    raise ValueError(f"Unknown LLM_PROVIDER: {provider!r}")

def _env_int(name: str) -> int | None:
    """An optional int env var: None (Sarvam's own default) unless explicitly set."""
    value = os.environ.get(name, "").strip()
    if not value:
        return None
    try:
        return int(value)
    except ValueError:
        return None

def build_stt(language: Language = DEFAULT_LANGUAGE):
    """Sarvam by default; STT_PROVIDER=deepgram is the Hinglish fallback.

    A plain "Hi." or "Hello." at the very start of a call is sometimes not transcribed at all
    (the user is answered only after the idle timeout, as if nothing was said). Sarvam's own
    VAD has a dedicated, lower threshold for a call's first utterance
    (first_turn_min_speech_frames) plus a high_vad_sensitivity toggle for quiet or very short
    speech in general; both are off by default. high_vad_sensitivity is turned on here since it
    is a documented, low-risk toggle for exactly this symptom. The frame-count knobs are left to
    Sarvam's own defaults (STT_FIRST_TURN_MIN_SPEECH_FRAMES / STT_MIN_SPEECH_FRAMES let the team
    tune them from Sarvam support's guidance without a code change, once real call data confirms
    a direction)."""
    if os.environ.get("STT_PROVIDER", "sarvam") == "deepgram":
        return deepgram.STT(model="nova-3", language="multi")
    return sarvam.STT(
        language=stt_tag(language),
        model="saaras:v4",
        mode="codemix",
        high_vad_sensitivity=os.environ.get("STT_HIGH_VAD_SENSITIVITY", "true") == "true",
        first_turn_min_speech_frames=_env_int("STT_FIRST_TURN_MIN_SPEECH_FRAMES"),
        min_speech_frames=_env_int("STT_MIN_SPEECH_FRAMES"),
    )

def stt_tag(language: Language) -> str:
    """Speech-to-text listens in the extra language chosen, else in Hindi mixed with English."""
    if language in EXTRA_LANGUAGES:
        return speech_tag(language)
    return os.environ.get("STT_LANGUAGE", "hi-IN")


def set_voice(stt, tts, language: Language) -> None:
    """Point the voice, and speech-to-text, at a language."""
    default = os.environ.get("TTS_SPEAKER", "ishita_enhi_companion")
    try:
        tts.update_options(
            target_language_code=speech_tag(language),
            speaker=SPEAKERS.get(language, default),
        )
        if hasattr(stt, "_streams"):  # Sarvam: the open stream reconnects in the new language
            stt._opts.language = stt_tag(language)
            for stream in list(stt._streams):
                stream.update_options(language=stt_tag(language), model="saaras:v4", mode="codemix")
    except Exception:
        logger.warning("could not switch the voice to %s", language, exc_info=True)


def _env_float(name: str, default: float) -> float:
    try:
        value = float(os.environ.get(name, default))
    except ValueError:
        return default
    return value if math.isfinite(value) else default


# Outside this range speech rushes or drags and the pitch drifts between replies; a value from
# the environment is held inside it (bulbul accepts 0.5 to 2.0, but only the middle sounds steady).
STEADY_PACE = (0.8, 1.25)

def steady_pace(raw: float) -> float:
    pace = min(max(raw, STEADY_PACE[0]), STEADY_PACE[1])
    if pace != raw:
        logger.warning("TTS_PACE %s is outside %s; using %s", raw, STEADY_PACE, pace)
    return pace

def build_tts():
    """Sarvam voice. An "_enhi_" speaker on bulbul:v4-flash is an English+Hindi voice, meant for
    Hinglish. The default is the female ishita_enhi_companion; other female options are sanchita,
    shalini, simran (_enhi_companion; ishita also has _customer), and shubh_enhi_companion is the
    male voice. Override via TTS_MODEL / TTS_SPEAKER. The prompt writes the assistant's own
    Hindi in feminine forms, so change both together.

    The same speaker, pace and loudness are used for every reply in every language, so the
    voice does not change speed or tone when the user switches between English, Hindi and
    Hinglish. Sarvam synthesises the text in chunks, and each chunk gets its own pace and
    intonation, so many short chunks (the default is 50 characters) sound uneven; larger chunks
    (TTS_MIN_BUFFER, TTS_MAX_CHUNK) keep a whole reply in one or two. The pace is held inside
    STEADY_PACE. Tune with TTS_PACE, TTS_TEMPERATURE, TTS_LOUDNESS; SARVAM_DICT_ID names a
    pronunciation dictionary kept on Sarvam's side (see tests/LIVE_TESTING.md).
    """
    min_buffer = min(max(int(_env_float("TTS_MIN_BUFFER", 80)), 30), 200)
    speaker = os.environ.get("TTS_SPEAKER", "ishita_enhi_companion")
    if speaker.startswith("shubh"):
        logger.warning(
            "TTS_SPEAKER %s is a male voice but the prompt speaks in feminine forms; "
            "unset TTS_SPEAKER or pick a female speaker",
            speaker,
        )
    return sarvam.TTS(
        target_language_code="hi-IN",
        model=os.environ.get("TTS_MODEL", "bulbul:v4-flash"),
        speaker=speaker,
        pace=steady_pace(_env_float("TTS_PACE", 1.0)),
        loudness=_env_float("TTS_LOUDNESS", 1.0),
        temperature=_env_float("TTS_TEMPERATURE", 0.4),
        min_buffer_size=min_buffer,
        max_chunk_length=max(
            min(max(int(_env_float("TTS_MAX_CHUNK", 200)), 50), 500), min_buffer
        ),
        dict_id=os.environ.get("SARVAM_DICT_ID") or None,
    )

def build_vad():
    """Silero voice activity detection. It was missing, so a barge-in was judged only from
    interim transcripts, which background talk and noise also produce; and LiveKit's adaptive
    interruption model (which tells a real interruption from background sound and from
    "haan", "ok") needs a VAD to run. The threshold is a little above the default (0.5) so
    quiet background sound is not taken for speech, and a speech burst must last 0.12 s.
    """
    return silero.VAD.load(
        activation_threshold=_env_float("VAD_THRESHOLD", 0.6),
        min_speech_duration=_env_float("VAD_MIN_SPEECH", 0.12),
        min_silence_duration=_env_float("VAD_MIN_SILENCE", 0.5),
    )

def text_output_options() -> room_io.TextOutputOptions:
    """The agent's text on the page, timed to its voice.

    The text follows the speech word by word, so the card highlight on the page changes when the
    agent says a product's name, not before. The voice has no word timestamps, so the text is paced
    by an estimate; the estimate assumes a normal speaking rate unless told the voice is faster,
    so the voice's own pace (TTS_PACE) is passed on. Without it the text and the highlight trail
    behind a fast voice."""
    return room_io.TextOutputOptions(
        sync_transcription=True,
        transcription_speed_factor=steady_pace(_env_float("TTS_PACE", 1.0)),
    )

def build_turn_handling() -> TurnHandlingOptions:
    """When the user has finished, and what counts as an interruption.

    Turns end on Sarvam's own end-of-speech signals (the hosted LiveKit turn detector would use
    inference credits). Sarvam sends no interim transcript, only a final one after the user
    stops, so requiring a word before an interruption would make "stop" or "ruko" wait until
    the sentence was over. Interruption therefore starts from speech detected by the VAD
    (threshold 0.6, at least 0.4 s), and LiveKit's adaptive model (`mode`) decides whether it is
    a real barge-in or background sound / "haan, ok". If the agent was cut off and no words
    follow (a false alarm), it carries on from where it was after 2 s. Set INTERRUPTION_MIN_WORDS=1
    to also require a word, at the cost of the delay above.
    """
    return TurnHandlingOptions(
        turn_detection="stt",
        endpointing={
            "min_delay": _env_float("ENDPOINT_MIN_DELAY", 0.4),
            "max_delay": 3.0,
        },
        interruption={
            "mode": os.environ.get("INTERRUPTION_MODE", "adaptive"),
            "min_duration": _env_float("INTERRUPTION_MIN_DURATION", 0.4),
            "min_words": int(_env_float("INTERRUPTION_MIN_WORDS", 0)),
            "resume_false_interruption": True,
            "false_interruption_timeout": 2.0,
        },
        preemptive_generation={"enabled": True},
    )


# What goes to the voice, in order: strip markdown and emoji, then re-spell amounts, phone numbers,
# dates and abbreviations so they are read properly. The transcript is not changed (see speech.py).
# Replacing this list drops LiveKit's defaults, so the first two stay.
TTS_TEXT_TRANSFORMS = ["filter_markdown", "filter_emoji", speak_transform]


def parse_wake(raw: str | None) -> bool:
    """True when the page started the call with the simulated "Hey Drishti"."""
    try:
        data = json.loads(raw or "{}")
    except json.JSONDecodeError:
        return False
    return isinstance(data, dict) and data.get("wake") is True


class DrishtiAssistant(Agent):
    """The reply language is decided in code, every turn, from the user's latest message and how they
    have been speaking (see language.contextual_language), and put at the end of the instructions."""

    def __init__(self, state: CallState, flow: ConversationFlow, tools: list[Tool] | None = None) -> None:
        super().__init__(instructions=build_instructions(state.language), tools=tools or [])
        self._state = state
        self._flow = flow

    async def llm_node(
        self,
        chat_ctx: ChatContext,
        tools: list[Tool],
        model_settings: ModelSettings,
    ) -> AsyncIterable[ChatChunk | str | FlushSentinel]:
        """The model's reply, minus anything that repeats the assistant's own instructions."""
        stream = Agent.default.llm_node(self, chat_ctx, tools, model_settings)
        if asyncio.iscoroutine(stream):
            stream = await stream
        if not hasattr(stream, "__aiter__"):
            if stream is not None:
                yield stream
            return
        names = [t.info.name for t in tools if hasattr(t, "info")]
        async for item in guard_reply(stream, names, lambda: self._state.language):
            yield item

    async def on_user_turn_completed(
        self, turn_ctx: ChatContext, new_message: ChatMessage
    ) -> None:
        state = self._state
        text = new_message.text_content or ""
        if self._flow.takes(text):
            # An answer, a dictated reply or a stop: code deals with it and the model does not
            # reply. It is still added to the history, which an ignored turn is not by itself.
            history = self.chat_ctx.copy()
            history.add_message(role="user", content=text)
            await self.update_chat_ctx(history)
            self._flow.handle_turn(text)
            raise StopResponse()
        self._flow.handle_turn(text)  # the model's turn: the talk has moved on
        state.last_user_text = text
        language = next_language(text, state.language, state.tally, state.stt_language)
        if language == state.language:
            return
        # Agent.update_instructions() only takes a plain string, which would put the changing
        # section inside the cached prompt. So the Instructions object goes into the agent's
        # chat context and this turn's context directly, as the framework does for a string.
        instructions = build_instructions(language)
        logger.info("reply language %s -> %s", state.language, language)
        self._instructions = instructions  # what Agent.update_instructions stores
        agent_ctx = self.chat_ctx.copy()
        update_instructions(agent_ctx, instructions=instructions, add_if_missing=True)
        await self.update_chat_ctx(agent_ctx)
        update_instructions(turn_ctx, instructions=instructions, add_if_missing=True)
        # Only after it worked, so a failure is retried on the next turn, not skipped.
        state.language = language
        self._flow.language_changed(language)

    async def use_language(self, language: Language) -> None:
        """The user chose a language (by tool or on the page): change the instructions too."""
        instructions = build_instructions(language)
        self._instructions = instructions
        context = self.chat_ctx.copy()
        update_instructions(context, instructions=instructions, add_if_missing=True)
        await self.update_chat_ctx(context)


class UsageLog:
    """Counts what a call costs, from LiveKit's own metrics: LLM calls and tokens (and how many
    prompt tokens came from the cache), TTS characters, and time to first token. Logged at the end
    of the call as one "usage" line, so before/after runs can be compared. Nothing is estimated."""

    def __init__(self) -> None:
        self.llm_calls = 0
        self.prompt_tokens = 0
        self.cached_tokens = 0
        self.completion_tokens = 0
        self.tts_characters = 0
        self.tts_calls = 0
        self.ttft: list[float] = []
        self.user_turns = 0
        # How often each tool ran, and the tool sets that ran together in one turn: shows which
        # tool chains cost a second model call (the largest part of the reply delay)
        self.tool_counts: dict[str, int] = {}
        self.tool_chains: dict[str, int] = {}

    def add_tools(self, names: list[str]) -> None:
        for n in names:
            self.tool_counts[n] = self.tool_counts.get(n, 0) + 1
        if names:
            key = "+".join(names)
            self.tool_chains[key] = self.tool_chains.get(key, 0) + 1

    def add(self, metrics: object) -> None:
        kind = getattr(metrics, "type", "")
        if kind == "llm_metrics" and not getattr(metrics, "cancelled", False):
            self.llm_calls += 1
            self.prompt_tokens += metrics.prompt_tokens
            self.cached_tokens += metrics.prompt_cached_tokens
            self.completion_tokens += metrics.completion_tokens
            self.ttft.append(metrics.ttft)
        elif kind == "tts_metrics":
            self.tts_calls += 1
            self.tts_characters += metrics.characters_count

    def summary(self) -> dict[str, object]:
        turns = max(self.user_turns, 1)
        return {
            "user_turns": self.user_turns,
            "llm_calls": self.llm_calls,
            "llm_calls_per_turn": round(self.llm_calls / turns, 2),
            "prompt_tokens": self.prompt_tokens,
            "cached_prompt_tokens": self.cached_tokens,
            "completion_tokens": self.completion_tokens,
            "tool_counts": self.tool_counts,
            "tool_chains": self.tool_chains,
            "tts_characters": self.tts_characters,
            "tts_characters_per_turn": round(self.tts_characters / turns, 1),
            "mean_llm_ttft_s": round(sum(self.ttft) / len(self.ttft), 3)
            if self.ttft
            else None,
        }


async def _cancel(task: asyncio.Task) -> None:
    task.cancel()

async def end_call_after(shutdown, seconds: float) -> None:
    """Close the call once `seconds` have passed."""
    await asyncio.sleep(seconds)
    logger.info("call reached its maximum length")
    shutdown(reason="maximum call length")

def start_max_call_timer(ctx, seconds: float) -> asyncio.Task:
    """Start the clock that ends the call at its maximum length; it stops when the call ends."""
    task = asyncio.ensure_future(end_call_after(ctx.shutdown, seconds))
    ctx.add_shutdown_callback(lambda: _cancel(task))
    return task


# `lk agent dev` keeps no warm worker process, so each call starts one (about 4 s). IDLE_PROCESSES=1
# in the local .env keeps one ready. Unset, the library default stands (several in production).
_idle = os.environ.get("IDLE_PROCESSES", "").strip()
server = (
    AgentServer(num_idle_processes=int(_idle)) if _idle.isdigit() else AgentServer()
)


def prewarm(proc: JobProcess) -> None:
    """Load the VAD model before the first call, so it does not delay the greeting."""
    proc.userdata["vad"] = build_vad()


server.setup_fnc = prewarm


@server.rtc_session(agent_name=AGENT_NAME)
async def entrypoint(ctx: JobContext):
    ctx.log_context_fields = {"room": ctx.room.name}
    timings = StartupTimer()
    session_id, language = parse_job_metadata(ctx.job.metadata)
    logger.info("session started", extra={"session_id": session_id})

    connect_task = asyncio.ensure_future(ctx.connect())
    ctx.add_shutdown_callback(lambda: _cancel(connect_task))
    await asyncio.sleep(0)
    state = CallState(language=language)
    tts = build_tts()
    stt = build_stt(state.language)
    llm = build_llm()
    set_voice(stt, tts, state.language)
    with contextlib.suppress(Exception):  # a failed warm-up only costs the saving
        tts.prewarm()

    session = AgentSession(
        stt=stt,
        llm=llm,
        tts=tts,
        # Loaded once per worker process in prewarm(); loaded here if that did not run.
        vad=ctx.proc.userdata.get("vad") or build_vad(),
        turn_handling=build_turn_handling(),
        tts_text_transforms=[
            *TTS_TEXT_TRANSFORMS[:2],
            make_speak_transform(reply_language=lambda: state.language),
        ],
        user_away_timeout=REMINDER_AFTER_S,
    )
    timings.mark("built")

    await connect_task
    timings.mark("room_connected")
    # The call is for one user. Pin to them so no other participant can speak for them.
    user_identity = await resolve_user_identity(
        ctx, parse_user_identity(ctx.job.metadata, session_id)
    )
    timings.mark("user_known")
    ui = UiBridge(ctx.room, user_identity)
    ctx.add_shutdown_callback(ui.drain)

    stopping: list[asyncio.Task] = []

    async def _tell_page_and_close() -> None:
        await ui.push("drishti.stop", {})  # the page releases the microphone at once
        ctx.shutdown(reason="stopped by the user")

    def _end_call() -> None:
        session.interrupt(force=True)
        stopping.append(asyncio.create_task(_tell_page_and_close()))

    base_pace = steady_pace(_env_float("TTS_PACE", 1.0))

    def _set_pace(rate: float | None) -> None:
        # the reading speed (0.75 to 1.5), or the normal pace again
        with contextlib.suppress(Exception):
            tts.update_options(pace=rate if rate is not None else base_pace)

    def _say(text, record: bool = True):
        return session.say(text, add_to_chat_ctx=record)

    background: set[asyncio.Task] = set()

    def _spawn(coro) -> None:
        task = asyncio.get_running_loop().create_task(coro)
        background.add(task)
        task.add_done_callback(background.discard)

    def _change_language(code: str) -> None:
        state.language = code
        set_voice(stt, tts, code)
        _spawn(assistant.use_language(code))

    flow = ConversationFlow(
        Reader(llm_ask(llm)),
        say=_say,
        language=lambda: state.language,
        push=ui.send,
        end=_end_call,
        change_language=_change_language,
        set_pace=_set_pace,
        resume_idle=session.reset_away_timer,
    )

    def _heard_language(code: str) -> None:  # the user's own words changed the reply language
        set_voice(stt, tts, code)
        ui.send("drishti.language", {"language": code})

    flow.language_changed = _heard_language
    assistant = DrishtiAssistant(state, flow, build_tools(flow, lambda: state.last_user_text))
    idle: IdleWatch | None = None
    ready = asyncio.Event()

    # ---- what the page sends: a document, and its buttons ------------------------------------

    async def _load_document(reader: rtc.TextStreamReader) -> None:
        parts: list[str] = []
        size = 0
        async for piece in reader:
            if size <= MAX_CHARS:  # the rest is read off and dropped
                parts.append(piece)
                size += len(piece)
        sent = reader.info.attributes or {}
        document = make_document(
            "".join(parts), sent.get("docType"), sent.get("docId"), sent.get("truncated") == "true"
        )
        if document is None:
            return
        await ready.wait()
        if idle is not None:
            idle.cancel()
        position = sent.get("position", "")
        if flow.document is not None:  # a first document waits for the greeting to finish
            session.interrupt(force=True)
        flow.load(
            document,
            position=int(position) if position.isdigit() else 0,
            rate=nearest_rate(sent.get("rate")),
            action=sent.get("action", ""),
        )

    def _on_document(reader: rtc.TextStreamReader, sender: str) -> None:
        if sender == user_identity:  # nobody else can give Drishti a document
            _spawn(_load_document(reader))

    async def _on_control(data: rtc.RpcInvocationData) -> str:
        if data.caller_identity != user_identity:
            return "ignored"
        await ready.wait()
        try:
            request = json.loads(data.payload or "{}")
            action = request.get("action")
        except (json.JSONDecodeError, AttributeError):
            return "ignored"
        if idle is not None:
            idle.cancel()
        if action == "language":
            code = request.get("language")
            if code not in ALL_LANGUAGES:
                return "ignored"
            session.interrupt(force=True)
            flow.set_language(code)
            return "ok"
        if action in ("explain", "read", "scam", "unclear"):
            session.interrupt(force=True)
        return "ok" if flow.control(action) else "ignored"

    ctx.room.register_text_stream_handler("drishti.document", _on_document)
    ctx.room.local_participant.register_rpc_method("drishti.control", _on_control)

    async def _close_flow() -> None:
        flow.close()

    ctx.add_shutdown_callback(_close_flow)

    @session.on("user_input_transcribed")
    def _on_transcribed(ev):
        if not ev.is_final:
            return
        state.stt_language = str(ev.language) if ev.language else None
        # A short "ruko" over Drishti's voice may not be taken as a turn of its own: act at once.
        if session.agent_state == "speaking" and is_stop(ev.transcript):
            flow.stop()

    usage = UsageLog()

    @session.on("metrics_collected")
    def _on_metrics(ev: MetricsCollectedEvent):
        usage.add(ev.metrics)

    @session.on("conversation_item_added")
    def _count_turns(ev: ConversationItemAddedEvent):
        if isinstance(ev.item, ChatMessage) and ev.item.role == "user":
            usage.user_turns += 1

    async def _log_usage():
        logger.info("usage %s", json.dumps(usage.summary()))

    ctx.add_shutdown_callback(_log_usage)

    notices = NoticeOnce()

    @session.on("error")
    def _on_provider_error(ev):
        notice = classify_error(ev)
        if notice is None or not notices.fresh(notice):
            return
        logger.error(
            "PROVIDER_%s provider=%s service=%s status=%s",
            notice["kind"].upper(),
            notice["provider"],
            notice["service"],
            notice["status"],
        )
        ui.provider_notice(notice)

    async def _say_and_wait(text: str) -> None:
        if state.language in EXTRA_LANGUAGES:
            text = await flow.reader.translate(text, state.language) or text
        await session.say(text).wait_for_playout()

    # Quiet user: a reminder after a few seconds, then hang up if nothing comes (see idle.py).
    idle = IdleWatch(
        _say_and_wait,
        lambda: ctx.shutdown(reason="idle timeout"),
        language=lambda: "en" if state.language in EXTRA_LANGUAGES else state.language,
    )

    async def _stop_idle() -> None:
        idle.cancel()

    ctx.add_shutdown_callback(_stop_idle)

    @session.on("user_state_changed")
    def _on_user_state(ev: UserStateChangedEvent):
        if flow.busy or flow.stopped:
            idle.cancel()  # the flow has its own time limit for an answer
            return
        idle.on_user_state(ev.new_state)

    start_max_call_timer(ctx, max_call_seconds(os.getenv("MAX_CALL_S")))

    await session.start(
        agent=assistant,
        room=ctx.room,
        # Nothing of the call is recorded: it can hold private documents (SYSTEM_DESIGN.md)
        record=False,
        room_options=room_io.RoomOptions(
            participant_identity=user_identity,
            text_input=False,  # voice only: nothing typed reaches the model
            text_output=text_output_options(),
            audio_input=room_io.AudioInputOptions(
                noise_cancellation=ai_coustics.audio_enhancement(
                    model=ai_coustics.EnhancerModel.QUAIL_VF_S
                ),
            ),
        ),
    )
    timings.mark("ready")
    log_join_time(timings, os.getenv("JOIN_TARGET_S"))
    opening = "wake" if parse_wake(ctx.job.metadata) else "greeting"
    flow.speak(opening)
    ready.set()  # a document or button press that arrived early is dealt with after the greeting


if __name__ == "__main__":
    cli.run_app(server)
