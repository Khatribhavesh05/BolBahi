"""The stop command, matched in code and only as the whole utterance: "bas itna hi" stops nothing."""

from tools.text import phrases, utterance

STOP = phrases(
    "ruko", "rukiye", "ruk jao", "ruk jaiye", "band karo", "band kar do", "band kijiye", "bas",
    "bas karo", "stop", "stop it", "cancel", "cancel karo",
    "रुको", "रुकिए", "रुक जाओ", "रुक जाइए", "बंद करो", "बंद कर दो", "बंद कीजिए", "बस", "बस करो",
    "स्टॉप", "कैंसल", "कैंसिल", "कैंसल करो",
)


def is_stop(text: str) -> bool:
    return utterance(text) in STOP
