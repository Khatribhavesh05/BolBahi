"""The voice pipeline settings: what is configured, and that it stays configured."""

import pytest

import agent
from speech import speak_transform


@pytest.fixture(autouse=True)
def _clean_env(monkeypatch):
    for name in (
        "VAD_THRESHOLD", "VAD_MIN_SPEECH", "VAD_MIN_SILENCE", "INTERRUPTION_MODE",
        "INTERRUPTION_MIN_DURATION", "INTERRUPTION_MIN_WORDS", "ENDPOINT_MIN_DELAY",
        "TTS_PACE", "TTS_LOUDNESS", "TTS_TEMPERATURE", "SARVAM_DICT_ID",
        "TTS_MIN_BUFFER", "TTS_MAX_CHUNK", "TTS_SPEAKER",
    ):  # fmt: skip
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("SARVAM_API_KEY", "test-key")


def test_there_is_a_voice_activity_detector_with_a_threshold_above_the_default():
    vad = agent.build_vad()
    assert vad._opts.activation_threshold == 0.6  # silero's own default is 0.5
    assert (
        vad._opts.min_speech_duration == 0.12 and vad._opts.min_silence_duration == 0.5
    )


def test_the_vad_is_loaded_once_per_process_by_prewarm():
    proc = type("Proc", (), {"userdata": {}})()
    agent.prewarm(proc)
    assert proc.userdata["vad"] is not None
    assert agent.server.setup_fnc is agent.prewarm


def test_a_short_stop_can_interrupt_and_noise_is_left_to_the_vad_and_the_adaptive_model():
    i = agent.build_turn_handling()["interruption"]
    assert i["mode"] == "adaptive"
    # Sarvam sends no interim transcript, so a word requirement would delay "ruko" until the
    # user had finished speaking: speech is judged by the VAD and the adaptive model instead.
    assert i["min_words"] == 0
    assert 0.2 <= i["min_duration"] <= 0.6  # a quick "ruko" or "stop" still counts
    assert (
        i["resume_false_interruption"] is True
    )  # a false alarm: it carries on after 2 s
    assert i["false_interruption_timeout"] == 2.0


def test_turns_still_end_on_the_speech_to_text_signal():
    t = agent.build_turn_handling()
    assert t["turn_detection"] == "stt"
    assert t["endpointing"]["min_delay"] == 0.9 and t["endpointing"]["max_delay"] == 3.0
    assert t["preemptive_generation"] == {"enabled": True}


def test_settings_can_be_tuned_from_the_environment(monkeypatch):
    monkeypatch.setenv("INTERRUPTION_MODE", "vad")
    monkeypatch.setenv("INTERRUPTION_MIN_WORDS", "2")
    monkeypatch.setenv("INTERRUPTION_MIN_DURATION", "0.8")
    monkeypatch.setenv("ENDPOINT_MIN_DELAY", "0.5")
    t = agent.build_turn_handling()
    assert (
        t["interruption"]["mode"],
        t["interruption"]["min_words"],
        t["interruption"]["min_duration"],
    ) == ("vad", 2, 0.8)
    assert t["endpointing"]["min_delay"] == 0.5


def test_a_bad_setting_falls_back_to_the_default(monkeypatch):
    monkeypatch.setenv("VAD_THRESHOLD", "loud")
    monkeypatch.setenv("TTS_PACE", "")
    assert agent._env_float("VAD_THRESHOLD", 0.6) == 0.6
    assert agent._env_float("TTS_PACE", 1.0) == 1.0


def test_the_default_voice_is_female_and_the_speaker_can_be_changed(monkeypatch):
    assert agent.build_tts()._opts.speaker == "ishita_enhi_companion"
    monkeypatch.setenv("TTS_SPEAKER", "shubh_enhi_companion")
    assert agent.build_tts()._opts.speaker == "shubh_enhi_companion"


def test_a_male_speaker_logs_a_warning(monkeypatch, caplog):
    monkeypatch.setenv("TTS_SPEAKER", "shubh_enhi_companion")
    with caplog.at_level("WARNING", logger="agent"):
        agent.build_tts()
    assert "male voice" in caplog.text
    caplog.clear()
    monkeypatch.setenv("TTS_SPEAKER", "ishita_enhi_companion")
    with caplog.at_level("WARNING", logger="agent"):
        agent.build_tts()
    assert "male voice" not in caplog.text


def test_the_voice_is_the_same_for_every_language():
    tts = agent.build_tts()
    opts = tts._opts
    assert (opts.pace, opts.loudness) == (1.0, 1.0)
    assert opts.temperature == 0.4
    assert (
        opts.target_language_code == "hi-IN"
    )  # one voice for Hindi, Hinglish and English


def test_the_pace_and_dictionary_come_from_the_environment(monkeypatch):
    monkeypatch.setenv("TTS_PACE", "0.9")
    monkeypatch.setenv("SARVAM_DICT_ID", "dict-123")
    opts = agent.build_tts()._opts
    assert opts.pace == 0.9
    assert opts.dict_id == "dict-123"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("1.38", 1.25),
        ("1.25", 1.25),
        ("0.5", 0.8),
        ("0.8", 0.8),
        ("1.1", 1.1),
        ("nan", 1.0),
        ("inf", 1.0),
    ],
)
def test_an_extreme_pace_is_held_to_a_steady_one(monkeypatch, raw, expected):
    monkeypatch.setenv("TTS_PACE", raw)  # 1.38 is what made the voice rush
    assert agent.build_tts()._opts.pace == expected


@pytest.mark.parametrize(
    ("name", "raw", "attr", "expected"),
    [
        ("TTS_MIN_BUFFER", "9999", "min_buffer_size", 200),
        ("TTS_MIN_BUFFER", "1", "min_buffer_size", 30),
        ("TTS_MIN_BUFFER", "100", "min_buffer_size", 100),
        ("TTS_MAX_CHUNK", "300", "max_chunk_length", 300),
        ("TTS_MIN_BUFFER", "inf", "min_buffer_size", 80),
        ("TTS_MAX_CHUNK", "1", "max_chunk_length", 80),  # never below the buffer
        ("TTS_MAX_CHUNK", "9999", "max_chunk_length", 500),
        ("TTS_MAX_CHUNK", "nan", "max_chunk_length", 200),
    ],
)
def test_the_chunk_sizes_are_held_inside_the_plugins_limits(
    monkeypatch, name, raw, attr, expected
):
    monkeypatch.setenv(name, raw)
    assert getattr(agent.build_tts()._opts, attr) == expected


def test_a_reply_is_synthesised_in_few_large_chunks_by_default():
    opts = agent.build_tts()._opts
    assert (opts.min_buffer_size, opts.max_chunk_length) == (80, 200)


def test_spoken_text_is_rewritten_for_the_voice_after_markdown_is_stripped():
    names = agent.TTS_TEXT_TRANSFORMS
    assert names[:2] == [
        "filter_markdown",
        "filter_emoji",
    ]  # replacing the list drops the defaults
    assert names[2] is speak_transform


def test_google_gemini_is_the_default_llm(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    llm = agent.build_llm()
    assert llm.model == "gemini-3.8-flash"
    assert llm._opts.thinking_config == {"thinking_level": "low"}


def test_google_gemini_works_with_gemini_api_key(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.delenv("LLM_MODEL", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    llm = agent.build_llm()
    assert llm.model == "gemini-3.8-flash"


def test_google_gemini_thinking_budget_for_gemini_2_5(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("LLM_MODEL", "gemini-2.5-flash")
    monkeypatch.delenv("LLM_THINKING_BUDGET", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    llm = agent.build_llm()
    assert llm._opts.thinking_config == {"thinking_budget": 0}


def test_google_gemini_thinking_budget_from_env_for_gemini_2_5(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("LLM_MODEL", "gemini-2.5-flash")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    monkeypatch.setenv("LLM_THINKING_BUDGET", "50")
    llm = agent.build_llm()
    assert llm._opts.thinking_config == {"thinking_budget": 50}


def test_check_llm_startup_detects_404(monkeypatch, caplog):
    monkeypatch.setenv("LLM_PROVIDER", "google")
    monkeypatch.setenv("LLM_MODEL", "gemini-invalid-model")
    monkeypatch.setenv("GOOGLE_API_KEY", "test-key")

    class FakeClient:
        def __init__(self, *args, **kwargs):
            self.models = self

        def generate_content(self, *args, **kwargs):
            raise Exception("404 NOT_FOUND: models/gemini-invalid-model is not found")

    with caplog.at_level("ERROR", logger="agent"):
        agent.check_llm_startup(client_factory=FakeClient)

    assert "CRITICAL LLM ERROR" in caplog.text
    assert "gemini-invalid-model" in caplog.text
    assert "gemini-3.8-flash" in caplog.text


def _anthropic_llm(monkeypatch, **env):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    monkeypatch.setenv("LLM_MODEL", "claude-haiku-5-5")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "test-key")
    monkeypatch.delenv("ANTHROPIC_WORKSPACE_ID", raising=False)
    monkeypatch.delenv("ANTHROPIC_STRICT_TOOLS", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return agent.build_llm()


def test_anthropic_gets_the_ordinary_tool_schema_not_the_strict_one(monkeypatch):
    llm = _anthropic_llm(monkeypatch)
    assert llm._opts.strict_tool_schema is False


def test_strict_tools_can_be_switched_back_on(monkeypatch):
    assert (
        _anthropic_llm(monkeypatch, ANTHROPIC_STRICT_TOOLS="1")._opts.strict_tool_schema
        is True
    )




def test_the_buffer_never_exceeds_the_chunk(monkeypatch):
    monkeypatch.setenv("TTS_MIN_BUFFER", "200")
    monkeypatch.setenv("TTS_MAX_CHUNK", "50")
    opts = agent.build_tts()._opts
    assert opts.min_buffer_size <= opts.max_chunk_length


def test_an_in_range_pace_is_not_logged(monkeypatch, caplog):
    monkeypatch.setenv("TTS_PACE", "1.1")
    with caplog.at_level("WARNING", logger="agent"):
        agent.build_tts()
    assert "TTS_PACE" not in caplog.text


def test_the_smallest_chunk_setting_with_the_smallest_buffer(monkeypatch):
    monkeypatch.setenv("TTS_MIN_BUFFER", "30")
    monkeypatch.setenv("TTS_MAX_CHUNK", "1")
    assert agent.build_tts()._opts.max_chunk_length == 50


def test_a_clamped_pace_is_logged(monkeypatch, caplog):
    monkeypatch.setenv("TTS_PACE", "1.38")
    with caplog.at_level("WARNING", logger="agent"):
        agent.build_tts()
    assert "TTS_PACE" in caplog.text
