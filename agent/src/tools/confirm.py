"""Is this a yes? Only a whole, explicit yes confirms; anything else leaves things as they are."""

from typing import Literal

from tools.text import phrases, utterance

Answer = Literal["yes", "no", "unclear"]

# "ok" and "theek hai" are left out on purpose: they are said without meaning "go ahead".
YES = phrases(
    "haan", "han", "ha", "haan ji", "ji haan", "yes", "yes please", "haan bhej do", "bhej do",
    "haan bhej dijiye", "bhej dijiye", "send", "send it", "yes send", "yes send it",
    "हाँ", "हां", "जी हाँ", "जी हां", "हाँ जी", "हां जी", "यस", "हाँ भेज दो", "हां भेज दो", "भेज दो",
    "भेज दीजिए", "हाँ भेज दीजिए", "हां भेज दीजिए",
)
NO = phrases(
    "nahi", "nahin", "nahi ji", "ji nahi", "no", "no thanks", "nope", "mat bhejo", "nahi mat bhejo",
    "mat bhejiye", "dont", "dont send", "dont send it", "no dont send", "no dont send it",
    "नहीं", "नही", "जी नहीं", "नहीं जी", "नो", "मत भेजो", "नहीं मत भेजो", "मत भेजिए",
)


def classify_answer(text: str) -> Answer:
    said = utterance(text)
    if said in YES:
        return "yes"
    if said in NO:
        return "no"
    return "unclear"
