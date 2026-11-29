"""One way of comparing what was said: case, punctuation and the assistant's name do not matter."""

import re
import unicodedata

# Devanagari vowel signs are not "word characters" to `re`, so the block is listed. The danda
# (। ॥) sits inside it and is punctuation.
_PUNCTUATION = re.compile(r"[^\w\sऀ-ॿ]|[।॥_]")
_NAMES = {
    "drishti", "दृष्टि", "दृष्टी",
    "munim", "munimji", "मुनीम", "मुनीमजी",
    "ji", "जी",
    "hey", "arrey", "arre", "हे", "अरे",
}


def normalise(text: str) -> str:
    """Lower case, no punctuation, single spaces. Apostrophes join ("don't" -> "dont")."""
    text = unicodedata.normalize("NFC", text or "").lower().replace("'", "").replace("’", "")  # noqa: RUF001
    return " ".join(_PUNCTUATION.sub(" ", text).split())


def utterance(text: str) -> str:
    """The whole utterance, ready to be matched: also without assistant names at either end, and with a
    repeated word said once ("haan haan")."""
    words = normalise(text).split()
    while len(words) > 1 and words[0] in _NAMES:
        words = words[1:]
    while len(words) > 1 and words[-1] in _NAMES:
        words = words[:-1]
    return " ".join(w for i, w in enumerate(words) if i == 0 or w != words[i - 1])


def name_index(entries: list[dict]) -> dict[str, list[str]]:
    """{"name": ..., "aliases": [...]} entries as name -> aliases ready to be matched."""
    return {e["name"]: [normalise(a) for a in e["aliases"]] for e in entries}


def find_name(said: str, index: dict[str, list[str]]) -> str | None:
    """The one name whose alias appears, as whole words, in what was said; else None."""
    heard = f" {normalise(said)} "
    found = [name for name, aliases in index.items() if any(f" {a} " in heard for a in aliases)]
    return found[0] if len(found) == 1 else None


def phrases(*items: str) -> frozenset[str]:
    return frozenset(normalise(item) for item in items)
