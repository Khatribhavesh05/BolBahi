from types import SimpleNamespace

from provider_notice import NoticeOnce, classify


class STTError:
    def __init__(self, error):
        self.error = error


class TTSError(STTError):
    pass


class LLMError(STTError):
    pass


class ApiError(Exception):
    def __init__(self, message, status_code=None, body=None):
        super().__init__(message)
        self.status_code = status_code
        self.body = body


def event(info, provider="livekit.plugins.sarvam"):
    return SimpleNamespace(error=info, source=SimpleNamespace(provider=provider))


def test_a_402_from_the_voice_provider_is_a_credits_notice():
    n = classify(event(TTSError(ApiError("Sarvam API Error (402)", 402)), "Sarvam"))
    assert n["kind"] == "credits" and n["provider"] == "Sarvam" and n["service"] == "tts"
    assert "credits have run out" in n["title"] and "can't speak" in n["title"]
    assert n["can_type"] is True and "keep typing" in n["detail"]


def test_a_429_that_says_the_quota_is_used_up_is_credits_but_a_plain_429_is_not():
    quota = ApiError("rate", 429, "Insufficient credits. Please top up your account")
    assert classify(event(STTError(quota)))["kind"] == "credits"
    assert classify(event(STTError(ApiError("slow down", 429, "too many requests")))) is None


def test_the_reason_is_found_in_the_cause_of_the_error():
    try:
        try:
            raise ApiError("inner", 400, "your balance is exhausted")
        except ApiError as inner:
            raise RuntimeError("wrapped") from inner
    except RuntimeError as outer:
        assert classify(event(STTError(outer)))["kind"] == "credits"


def test_a_rejected_key_is_its_own_notice():
    n = classify(event(STTError(ApiError("bad key", 401))))
    assert n["kind"] == "key" and "key was not accepted" in n["title"]


def test_a_language_model_failure_does_not_say_to_keep_typing():
    n = classify(event(LLMError(ApiError("no credit", 402)), "anthropic"))
    assert n["provider"] == "Anthropic" and n["can_type"] is False
    assert "keep typing" not in n["detail"]


def test_ordinary_errors_make_no_notice():
    assert classify(event(TTSError(ApiError("down", 503)))) is None
    assert classify(event(TTSError(ConnectionError("reset")))) is None
    assert classify(event(SimpleNamespace(error="x"))) is None


def test_each_notice_is_sent_once_per_call():
    n = classify(event(TTSError(ApiError("no credit", 402)), "Sarvam"))
    once = NoticeOnce()
    assert once.fresh(n) is True and once.fresh(n) is False
    other = classify(event(STTError(ApiError("no credit", 402)), "Sarvam"))
    assert once.fresh(other) is True  # hearing and speaking are separate problems
