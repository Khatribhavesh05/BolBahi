"""Record the demo mode lines in Drishti's voice and write src/demo/script.json.

Run from the project folder after changing a line:
    agent/.venv/bin/python scripts/make_demo_audio.py
Needs SARVAM_API_KEY in agent/.env.local. The wording comes from agent/src/lines.py and the sample
data from agent/data, so the demo says what the live agent says.
"""

import base64
import json
import sys
import urllib.request
from pathlib import Path

from dotenv import dotenv_values

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "agent" / "src"))

from closing import closing_for
from lines import line
from speech import speakable
from tools.messages import MessageStore, without_links

AUDIO = ROOT / "public" / "demo" / "audio"
PAYEE, AMOUNT, NOTE = "Sharma General Store", "240", "500"

# Lines only the demo needs, then the button labels (what the user "says").
DEMO = {
    "en": {
        "intro": "Demo mode. The microphone is not used. Choose what you want with the buttons.",
        "intro_fallback": "Demo mode. The live assistant is not available, so this is a scripted demo. The microphone is not used.",
        "reply_text": "Okay, come home. I am waiting.",
        "camera": "Demo mode. This is a sample picture. Your camera is not used.",
        "note": f"This is a demo sample, not your note. The sample shows a {NOTE} rupee note.",
        "labels": {"read_beti": "Read Beti's message", "read_bank": "Read the bank's message", "pay": f"Pay Sharma store {AMOUNT} rupees",
                   "note": "Which note is this?", "reply": "Reply to Beti", "dictate": "Say the reply", "yes": "Yes", "no": "No", "unclear": "Okay (unclear answer)"},
    },
    "hi": {
        "intro": "डेमो मोड। माइक का इस्तेमाल नहीं होगा। जो चाहिए वह बटन से चुनिए।",
        "intro_fallback": "डेमो मोड। लाइव सहायक अभी उपलब्ध नहीं है, इसलिए यह तैयार डेमो है। माइक का इस्तेमाल नहीं होगा।",
        "reply_text": "ठीक है बेटा, आ जाओ। मैं इंतज़ार कर रहा हूँ।",
        "camera": "डेमो मोड। यह नमूना तस्वीर है। आपका कैमरा इस्तेमाल नहीं होगा।",
        "note": f"यह डेमो नमूना है, आपका नोट नहीं। नमूने में {NOTE} रुपये का नोट है।",
        "labels": {"read_beti": "बेटी का मैसेज पढ़ो", "read_bank": "बैंक का मैसेज पढ़ो", "pay": f"शर्मा स्टोर को {AMOUNT} रुपये भेजो",
                   "note": "यह कौन सा नोट है?", "reply": "बेटी को जवाब भेजो", "dictate": "जवाब बोलो", "yes": "हाँ", "no": "नहीं", "unclear": "ठीक है (अस्पष्ट जवाब)"},
    },
    "hinglish": {
        "intro": "Demo mode. Mic use nahi hoga. Jo chahiye woh button se chuniye.",
        "intro_fallback": "Demo mode. Live assistant abhi available nahi hai, isliye yeh scripted demo hai. Mic use nahi hoga.",
        "reply_text": "Theek hai beta, aa jao. Main intezaar kar raha hoon.",
        "camera": "Demo mode. Yeh sample picture hai. Aapka camera use nahi hoga.",
        "note": f"Yeh demo sample hai, aapka note nahi. Sample mein {NOTE} rupaye ka note hai.",
        "labels": {"read_beti": "Beti ka message padho", "read_bank": "Bank ka message padho", "pay": f"Sharma store ko {AMOUNT} rupaye bhejo",
                   "note": "Yeh kaunsa note hai?", "reply": "Beti ko reply bhejo", "dictate": "Reply boliye", "yes": "Haan", "no": "Nahi", "unclear": "Theek hai (unclear jawab)"},
    },
}


def texts(language: str, store: MessageStore) -> dict[str, str]:
    d = DEMO[language]
    say = lambda key, **v: line(key, language, **v)  # noqa: E731
    message = lambda name: say("message", contact=name, text=without_links(store.latest(name)))  # noqa: E731
    confirm_reply = say("confirm_reply", contact="Beti", text=d["reply_text"])
    confirm_payment = say("confirm_payment", payee=PAYEE, amount=AMOUNT)
    return {
        "intro": d["intro"],
        "intro_fallback": d["intro_fallback"],
        "wake": say("wake"),
        "message_beti": message("Beti"),
        "message_bank": f"{say('scam_warning')} {message('Bank Alert')}",
        "ask_reply": say("ask_reply", contact="Beti"),
        "confirm_reply": confirm_reply,
        "again_reply": f"{say('unclear_yes_no')} {confirm_reply}",
        "reply_sent": say("reply_sent"),
        "confirm_payment": confirm_payment,
        "again_payment": f"{say('unclear_yes_no')} {confirm_payment}",
        "pin_prompt": say("pin_prompt"),
        "payment_ok": say("payment_ok"),
        "cancelled": say("cancelled"),
        "camera": d["camera"],
        "note": d["note"],
        "goodbye": closing_for(language),
    }


def record(key: str, text: str) -> bytes:
    body = {
        "text": speakable(text), "target_language_code": "hi-IN", "speaker": "ishita_enhi_companion",
        "model": "bulbul:v4-flash", "output_audio_codec": "mp3", "speech_sample_rate": 22050,
    }
    request = urllib.request.Request(
        "https://api.sarvam.ai/text-to-speech", json.dumps(body).encode(),
        {"api-subscription-key": key, "Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            return base64.b64decode(json.load(response)["audios"][0])
    except urllib.error.HTTPError as error:
        sys.exit(f"Sarvam refused the request: {error.code} {error.read()[:300]!r}")


def main() -> None:
    key = dotenv_values(ROOT / "agent" / ".env.local").get("SARVAM_API_KEY")
    if not key:
        sys.exit("SARVAM_API_KEY is not set in agent/.env.local")
    store = MessageStore.load()
    script = {
        "payee": PAYEE, "amount": int(AMOUNT), "note": int(NOTE),
        "threads": {name: store.thread(name) for name in ("Beti", "Bank Alert")},
        "languages": {},
    }
    for language in DEMO:
        folder = AUDIO / language
        folder.mkdir(parents=True, exist_ok=True)
        lines = texts(language, store)
        for name, text in lines.items():
            (folder / f"{name}.mp3").write_bytes(record(key, text))
        script["languages"][language] = {"lines": lines, "labels": DEMO[language]["labels"], "replyText": DEMO[language]["reply_text"]}
        print(language, len(lines), "lines recorded")
    (ROOT / "src" / "demo" / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
