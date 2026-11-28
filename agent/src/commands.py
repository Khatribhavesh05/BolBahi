"""The one place that decides what a spoken turn means, when it is a command rather than a question.

Matching is done in code, on the whole utterance. Only a clear match is returned; anything else is
None, and the model answers it. Order matters: stop wins over everything, then a pending yes or no,
then reading commands (aage, peeche, ...), which only count when no yes or no is waiting.
"""

from documents import command as reading_command
from tools.confirm import classify_answer
from tools.stop import is_stop
from tools.text import phrases, utterance

STOP = "stop"
YES = "yes"
NO = "no"
REPEAT = "repeat"
CAMERA = "camera"
EMERGENCY = "emergency"

# "photo lo": open the camera on the page, or take the picture if it is already open.
CAMERA_WORDS = phrases(
    "photo lo", "photo lijiye", "photo lijie", "photo le lo", "photo le lijiye", "camera kholo",
    "camera kholiye", "camera chalu karo", "photo kheecho", "photo khicho",
    "फ़ोटो लो", "फोटो लो", "फ़ोटो लीजिए", "फोटो लीजिए", "कैमरा खोलो", "कैमरा खोलिए",
)

# "madad chahiye": open the emergency numbers on the page. The call goes on.
EMERGENCY_WORDS = phrases(
    "madad chahiye", "madad karo", "madad", "emergency", "sos", "help me", "help",
    "मदद चाहिए", "मदद करो", "मदद", "इमरजेंसी", "आपातकाल",
)

# "wahi dobara sunao": say the last thing again. Only as the whole utterance.
REPEAT_WORDS = phrases(
    "dobara", "dobara sunao", "dobara bolo", "dobara batao", "wahi dobara sunao", "wahi dobara",
    "phir se sunao", "phir sunao", "phir se bolo", "repeat", "repeat karo", "repeat that",
    "say that again", "दोबारा", "दोबारा सुनाओ", "दोबारा बोलो", "दोबारा बताओ", "वही दोबारा सुनाओ",
    "फिर से सुनाओ", "फिर से बोलो", "फिर सुनाओ",
)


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
        action = reading_command(text)
        if action:
            return action
    if utterance(text) in REPEAT_WORDS:
        return REPEAT
    if utterance(text) in CAMERA_WORDS:
        return CAMERA
    if utterance(text) in EMERGENCY_WORDS:
        return EMERGENCY
    return None
