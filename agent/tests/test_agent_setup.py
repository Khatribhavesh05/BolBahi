"""The BolBahi-specific pieces: job metadata, the prompt, the greeting and the leak guard."""

import pytest

import agent
from flow import GREETING
from guard import is_internal
from language import DIRECTIVES, LANGUAGES
from languages import ALL_LANGUAGES
from prompts import CORE, build_instructions


@pytest.mark.parametrize("language", ALL_LANGUAGES)
def test_the_language_from_the_page_is_used(language):
    raw = f'{{"sessionId": "abc", "language": "{language}"}}'
    assert agent.parse_job_metadata(raw) == ("abc", language)


@pytest.mark.parametrize("raw", [None, "", "not json", "[1]", '{"language": "fr"}', '{"language": 5}'])
def test_bad_metadata_falls_back_to_hinglish(raw):
    assert agent.parse_job_metadata(raw)[1] == "hinglish"


def test_every_language_has_a_directive():
    assert set(DIRECTIVES) == set(ALL_LANGUAGES)


def test_startup_greeting_is_snappy():
    assert GREETING == "Ji Seth ji, boliye!"


def test_the_instructions_end_with_the_reply_language():
    text = build_instructions("hi").render()
    assert "Munim ji" in text
    assert "Devanagari" in text


def test_a_reply_that_repeats_the_prompt_is_caught():
    assert is_internal(CORE)
    assert is_internal("# Reply language now")
    assert not is_internal("Ji Seth ji, boliye!")


def test_the_agent_has_its_own_name():
    assert agent.AGENT_NAME == "bolbahi-voice-agent"


@pytest.mark.parametrize(
    ("raw", "wake"),
    [('{"wake": true}', True), ('{"wake": "true"}', False), ('{"wake": 1}', False), ("{}", False),
     ("not json", False), ("[true]", False), (None, False)],
)
def test_only_an_exact_true_is_a_wake(raw, wake):
    assert agent.parse_wake(raw) is wake
