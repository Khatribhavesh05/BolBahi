"""What the page reports about the camera picture, checked again here before anything is said."""

import json

DENOMINATIONS = frozenset({10, 20, 50, 100, 200, 500})
_OTHER = frozenset({"uncertain", "error", "denied", "cancelled"})


def read_result(raw: str | None) -> tuple[str, int | None]:
    """(status, value). A value only with "identified"; anything unexpected names no note."""
    try:
        data = json.loads(raw or "")
        status = data.get("status")
    except (ValueError, AttributeError):
        return "error", None
    if status == "identified":
        value = data.get("denomination")
        if type(value) is int and value in DENOMINATIONS:
            return "identified", value
        return "uncertain", None
    return (status, None) if status in _OTHER else ("error", None)
