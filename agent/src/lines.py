"""The fixed lines Drishti says as written (no model call): docs/DRISHTI_PROMPT.md."""

from language import Language

LINES: dict[str, dict[Language, str]] = {
    "greeting": {
        "en": "Hello, I am Drishti. I can read your messages, send a reply, make a practice payment, and identify a rupee note. Say stop at any time.",
        "hi": "नमस्ते, मैं दृष्टि हूँ। मैं आपके मैसेज पढ़ सकती हूँ, जवाब भेज सकती हूँ, प्रैक्टिस पेमेंट कर सकती हूँ और नोट पहचान सकती हूँ। रुकने के लिए रुको बोलिए।",
        "hinglish": "Namaste, main Drishti hoon. Main message padh sakti hoon, reply bhej sakti hoon, practice payment kar sakti hoon aur note pehchan sakti hoon. Rukne ke liye ruko boliye.",
    },
    # said instead of the greeting after the simulated "Hey Drishti"
    "wake": {"en": "Yes, tell me.", "hi": "जी, बताइए।", "hinglish": "Ji, bataiye."},
    "message": {
        "en": "The latest message from {contact} is: {text}",
        "hi": "{contact} का नया मैसेज है: {text}",
        "hinglish": "{contact} ka naya message hai: {text}",
    },
    "scam_warning": {
        "en": "Careful, this message may be a scam. Do not share an OTP or send money.",
        "hi": "सावधान, यह मैसेज धोखा हो सकता है। किसी को ओटीपी या पैसे न दें।",
        "hinglish": "Savdhaan, yeh message dhokha ho sakta hai. Kisi ko OTP ya paise na dein.",
    },
    "ask_reply": {
        "en": "What reply should I send to {contact}?",
        "hi": "बोलिए, {contact} को क्या जवाब भेजना है?",
        "hinglish": "Boliye, {contact} ko kya reply bhejna hai?",
    },
    "confirm_reply": {
        "en": 'Your reply to {contact} is: "{text}". Shall I send it? Say yes or no.',
        "hi": '{contact} को यह जवाब जाएगा: "{text}"। भेज दूँ? हाँ या नहीं बोलिए।',
        "hinglish": '{contact} ko yeh reply jayega: "{text}". Bhej doon? Haan ya nahi boliye.',
    },
    "reply_sent": {
        "en": "Demo reply sent.",
        "hi": "डेमो जवाब भेज दिया।",
        "hinglish": "Demo reply bhej diya.",
    },
    "confirm_payment": {
        "en": "Send {amount} rupees to {payee}. Is that right? Say yes or no.",
        "hi": "{payee} को {amount} रुपये भेजने हैं। क्या यह सही है? हाँ या नहीं बोलिए।",
        "hinglish": "{payee} ko {amount} rupaye bhejne hain. Kya yeh sahi hai? Haan ya nahi boliye.",
    },
    "pin_prompt": {
        "en": "Enter a demo PIN on the screen. Use made-up digits, never your real PIN. The mic is off. Press cancel payment to stop.",
        "hi": "अब स्क्रीन पर डेमो पिन डालिए। कोई भी नकली अंक डालें, असली पिन कभी नहीं। माइक बंद है। रोकने के लिए कैंसल पेमेंट बटन दबाइए।",
        "hinglish": "Ab screen par demo PIN daaliye. Koi bhi nakli ank daalein, asli PIN kabhi nahi. Mic band hai. Rokne ke liye cancel payment button dabaiye.",
    },
    "payment_ok": {
        "en": "Demo payment successful. No real money was sent.",
        "hi": "डेमो पेमेंट सफल हुआ। कोई असली पैसा नहीं गया।",
        "hinglish": "Demo payment successful. Koi asli paisa nahi gaya.",
    },
    "camera_on": {
        "en": "Hold the note in front of the camera. The camera is on.",
        "hi": "नोट को कैमरे के सामने रखिए। कैमरा चालू है।",
        "hinglish": "Ji, note ko camera ke saamne rakhiye. Camera chalu hai.",
    },
    "note_result": {
        "en": "This looks like a {amount} rupee note.",
        "hi": "यह {amount} रुपये का नोट लगता है।",
        "hinglish": "Yeh {amount} rupaye ka note lagta hai.",
    },
    "note_unsure": {
        "en": "I cannot see the note clearly. Please try again.",
        "hi": "मैं नोट को साफ़ नहीं देख पा रही। दोबारा कोशिश कीजिए।",
        "hinglish": "Main note ko saaf nahi dekh pa rahi. Please dobara koshish karein.",
    },
    "note_error": {
        "en": "I could not check the note just now. Please try again in a little while.",
        "hi": "अभी मैं नोट जाँच नहीं पाई। थोड़ी देर बाद दोबारा कोशिश कीजिए।",
        "hinglish": "Abhi main note check nahi kar payi. Thodi der baad dobara try karein.",
    },
    "camera_denied": {
        "en": "I could not use the camera. Allow the camera for this site, then ask me again.",
        "hi": "कैमरा नहीं खुल पाया। इस साइट के लिए कैमरा चालू करने की अनुमति दीजिए, फिर दोबारा बोलिए।",
        "hinglish": "Camera nahi khul paya. Is site ke liye camera allow kijiye, phir dobara boliye.",
    },
    "cancelled": {
        "en": "Okay, cancelled.",
        "hi": "ठीक है, कैंसल कर दिया।",
        "hinglish": "Theek hai, cancel kar diya.",
    },
    "nothing_waiting": {
        "en": "Nothing is waiting for a yes or no. Tell me what you need.",
        "hi": "अभी किसी हाँ या ना का इंतज़ार नहीं है। बताइए, क्या चाहिए?",
        "hinglish": "Abhi koi haan ya na baaki nahi hai. Bataiye, kya chahiye?",
    },
    "unclear_yes_no": {
        "en": "Please say only yes or no.",
        "hi": "सिर्फ़ हाँ या नहीं बोलिए।",
        "hinglish": "Sirf haan ya nahi boliye.",
    },
}


def line(key: str, language: Language, **values: str) -> str:
    return LINES[key].get(language, LINES[key]["hinglish"]).format(**values)


GREETING: dict[Language, str] = LINES["greeting"]
