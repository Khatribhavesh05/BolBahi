"""The one place that decides what a spoken turn means, when it is a command rather than a question.

Matching is done in code, on the whole utterance. Only a clear match is returned; anything else is
None, and the model answers it. Order matters: stop wins over everything, then a pending yes or no,
then reading commands (aage, peeche, ...), which only count when no yes or no is waiting.
"""

from documents import command as reading_command
from tools.confirm import classify_answer
from tools.stop import is_stop

STOP = "stop"
YES = "yes"
NO = "no"


def match(text: str, *, offering: bool, just_resolved: bool, reading: bool) -> str | None:
    """What the user asked for, or None.

    offering: Drishti has just asked a yes-or-no question and is waiting for the answer.
    just_resolved: that question was answered a moment ago; a late yes or no still belongs to it.
    reading: a document is loaded and read aloud, so reading commands apply.
    """
    if is_stop(text):
        return STOP
    if offering or just_resolved:
        answer = classify_answer(text)
        if answer != "unclear":
            return answer
    if reading and not offering:
        return reading_command(text)
    return None
