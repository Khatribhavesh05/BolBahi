"""BolBahi Hard Command Router.

Matches instant spoken commands:
- STOP ('ruko', 'stop', 'chup', 'thehro') -> interrupts current agent speech without ending the session.
- REPEAT ('dobara bolo', 'dobara sunao', 'repeat') -> repeats Munim ji's last utterance.
- YES / NO -> answers pending confirmation prompts.
"""

from tools.confirm import classify_answer
from tools.stop import is_stop
from tools.text import phrases, utterance

STOP = "stop"
YES = "yes"
NO = "no"
REPEAT = "repeat"

REPEAT_WORDS = phrases(
    "dobara",
    "dobara bolo",
    "dobara sunao",
    "dobara batao",
    "phir se bolo",
    "phir se batao",
    "phir se sunao",
    "wahi dobara",
    "wahi dobara bolo",
    "repeat",
    "repeat karo",
    "repeat that",
    "say that again",
    "दोबारा",
    "दोबारा बोलो",
    "दोबारा बताओ",
    "फिर से बोलो",
    "फिर से बताओ",
)


def match(text: str, *, confirming: bool = False, just_resolved: bool = False) -> str | None:
    """Matches instant spoken command or returns None for LLM processing.

    confirming: Munim ji has asked a confirmation question (e.g. new customer name or phone digits).
    just_resolved: confirmation resolved moments ago.
    """
    if is_stop(text):
        return STOP
    if confirming or just_resolved:
        answer = classify_answer(text)
        if answer != "unclear":
            return answer
    if utterance(text) in REPEAT_WORDS:
        return REPEAT
    return None
