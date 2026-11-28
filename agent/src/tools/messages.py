"""The sample messages. Nothing is really received or sent: a reply is added to this call's copy."""

import copy
import json
import re
from pathlib import Path

from tools.text import find_name, name_index

DATA = Path(__file__).resolve().parents[2] / "data"

_SCAM = re.compile(
    r"(?<![a-z])(?:otp|kyc|police|lottery|block|blocked)(?![a-z])|ओटीपी|केवाईसी|पुलिस|लॉटरी|ब्लॉक",
    re.IGNORECASE,
)
_LINK = re.compile(
    r"(?:https?://|www\.)\S+|(?<![@\w.])[\w-]+(?:\.[\w-]+)*\.(?:com|in|org|net|co)(?:/\S*)?(?![\w-])",
    re.IGNORECASE,
)


def is_scam(text: str) -> bool:
    return bool(_SCAM.search(text or ""))


def without_links(text: str) -> str:
    return _LINK.sub("link", text)


class MessageStore:
    def __init__(self, contacts: list[dict], threads: dict[str, list[dict]]) -> None:
        self._aliases = name_index(contacts)
        self._threads = copy.deepcopy(threads)

    @classmethod
    def load(cls, folder: Path = DATA) -> "MessageStore":
        read = lambda name: json.loads((folder / name).read_text(encoding="utf-8"))  # noqa: E731
        return cls(read("contacts.json"), read("messages.json"))

    @property
    def names(self) -> list[str]:
        return list(self._threads)

    def find(self, said: str) -> str | None:
        """The one contact whose name appears, as whole words, in what was said; else None."""
        return find_name(said, self._aliases)

    def thread(self, name: str) -> list[dict]:
        return list(self._threads[name])

    def latest(self, name: str) -> str:
        """The newest message received from this contact."""
        return next(m["text"] for m in reversed(self._threads[name]) if m["from"] == "them")

    def send(self, name: str, text: str) -> None:
        self._threads[name].append({"from": "you", "text": text})
