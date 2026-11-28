"""Tell the user's chat when a speech or language provider stops working for lack of credit.

A provider that has run out of credit (or whose key is no longer accepted) fails every request,
and the user only hears silence. This reads the session's error events, works out whether it
is a credit or key problem, and gives the page one short notice to show: which provider, which
part (hearing, speaking, replying) and why, so the team can top it up or switch to another one.
Nothing here is secret: it never carries the key or the provider's raw reply.
"""

import re
from typing import Any

# Words providers use when the account has no credit left, whatever the status code.
_CREDIT_WORDS = re.compile(
    r"insufficient|exhaust|out of credit|no credit|credits?\b.*(finish|over|left|low|expired)"
    r"|balance|quota|billing|payment required|subscription|limit reached|top.?up|upgrade",
    re.IGNORECASE,
)

_SERVICE_BY_ERROR = {"STTError": "stt", "TTSError": "tts", "LLMError": "llm"}
_PROVIDERS = {
    "sarvam": "Sarvam",
    "deepgram": "Deepgram",
    "anthropic": "Anthropic",
    "openai": "OpenAI",
    "google": "Google",
}
_WHAT = {
    "stt": ("hear the user", "I can't hear you by voice right now"),
    "tts": ("speak", "I can't speak right now"),
    "llm": ("reply", "I can't reply right now"),
}


def _causes(error: BaseException | None):
    seen: set[int] = set()
    while error is not None and id(error) not in seen:
        seen.add(id(error))
        yield error
        error = error.__cause__ or error.__context__


def _status(error: BaseException | None) -> int | None:
    for e in _causes(error):
        code = getattr(e, "status_code", None)
        if isinstance(code, int) and code > 0:
            return code
    return None


def _text(error: BaseException | None) -> str:
    parts: list[str] = []
    for e in _causes(error):
        parts.append(str(e))
        body = getattr(e, "body", None)
        if body:
            parts.append(str(body))
    return " ".join(parts)[:2000]


def _provider(event: Any) -> str:
    source = getattr(event, "source", None)
    raw = str(getattr(source, "provider", "") or getattr(source, "label", "") or "")
    raw = raw.lower()
    for key, name in _PROVIDERS.items():
        if key in raw:
            return name
    return raw.split(".")[-1].title() or "A provider"


def classify(event: Any) -> dict[str, Any] | None:
    """The notice for a session error event, or None when it is not a credit or key problem
    (a dropped connection or a slow reply is not worth telling the user)."""
    info = getattr(event, "error", None)
    service = _SERVICE_BY_ERROR.get(type(info).__name__)
    if service is None:
        return None
    error = getattr(info, "error", None)
    status = _status(error)
    text = _text(error)
    if status == 402 or (status in (None, 400, 403, 429) and _CREDIT_WORDS.search(text)):
        kind = "credits"
    elif status in (401, 403):
        kind = "key"
    else:
        return None
    provider = _provider(event)
    action, effect = _WHAT[service]
    reason = (
        f"{provider} credits have run out"
        if kind == "credits"
        else f"The {provider} key was not accepted"
    )
    typing_ok = service != "llm"
    return {
        "kind": kind,
        "provider": provider,
        "service": service,
        "status": status,
        "title": f"{effect}: {reason}.",
        "detail": (
            f"The team needs to top up {provider} or switch to another provider."
            if kind == "credits"
            else f"The team needs to check the {provider} key."
        )
        + (" You can keep typing your messages." if typing_ok else ""),
        "can_type": typing_ok,
        "action": action,
    }


class NoticeOnce:
    """Sends each kind of notice once per call, so a failing provider does not repeat itself."""

    def __init__(self) -> None:
        self._sent: set[tuple[str, str, str]] = set()

    def fresh(self, notice: dict[str, Any]) -> bool:
        key = (notice["provider"], notice["service"], notice["kind"])
        if key in self._sent:
            return False
        self._sent.add(key)
        return True
