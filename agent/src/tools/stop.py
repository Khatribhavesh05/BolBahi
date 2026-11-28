"""The stop command, matched in code and only as the whole utterance: "bas itna hi" stops nothing."""

from tools.text import phrases, utterance

STOP = phrases(
    "ruko", "rukiye", "ruk jao", "ruk jaiye", "band karo", "band kar do", "band kijiye", "bas",
    "bas karo", "stop", "stop it", "cancel", "cancel karo",
    "रुको", "रुकिए", "रुक जाओ", "रुक जाइए", "बंद करो", "बंद कर दो", "बंद कीजिए", "बस", "बस करो",
    "स्टॉप", "कैंसल", "कैंसिल", "कैंसल करो",
    # "stop" as speech-to-text writes it when it listens in another language
    "थांब", "थांबा", "স্টপ", "থামো", "ஸ்டாப்", "நிறுத்து", "స్టాప్", "ఆపు", "સ્ટોપ", "બંધ કરો",
    "ಸ್ಟಾಪ್", "ನಿಲ್ಲಿಸು", "സ്റ്റോപ്പ്", "നിർത്തൂ", "ਸਟਾਪ", "ਰੁਕੋ", "ଷ୍ଟପ୍", "ବନ୍ଦ କର",
)


def is_stop(text: str) -> bool:
    return utterance(text) in STOP
