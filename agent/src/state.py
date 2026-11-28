"""What one call remembers. Pending confirmations and dictation are in flow.py."""

from dataclasses import dataclass, field

from language import Language, LanguageTally


@dataclass
class CallState:
    language: Language = "hinglish"  # the language of the next reply
    stt_language: str | None = None  # what speech-to-text heard in the latest message
    last_user_text: str = ""  # what the model is answering: a reply's words must come from it
    tally: LanguageTally = field(default_factory=LanguageTally)
