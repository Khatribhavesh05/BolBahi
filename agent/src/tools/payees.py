"""The sample payees and what counts as an amount. No bank or UPI app is connected."""

import json
import math
from pathlib import Path

from tools.messages import DATA
from tools.text import find_name, name_index

MIN_RUPEES = 1
MAX_RUPEES = 10_000


def whole_amount(raw: object) -> int | None:
    """Whole rupees from 1 to 10,000, or None. Nothing is rounded."""
    if isinstance(raw, bool) or not isinstance(raw, (int, float)) or not math.isfinite(raw):
        return None
    if raw != int(raw) or not MIN_RUPEES <= raw <= MAX_RUPEES:
        return None
    return int(raw)


class PayeeList:
    def __init__(self, entries: list[dict]) -> None:
        self._aliases = name_index(entries)

    @classmethod
    def load(cls, folder: Path = DATA) -> "PayeeList":
        return cls(json.loads((folder / "payees.json").read_text(encoding="utf-8")))

    @property
    def names(self) -> list[str]:
        return list(self._aliases)

    def find(self, said: str) -> str | None:
        return find_name(said, self._aliases)
