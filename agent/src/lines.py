"""The fixed lines Drishti says as written. Hinglish, Hindi and English are written here; for the
other languages the English line is translated when it is first needed (see flow.py)."""

from language import Language

LINES: dict[str, dict[Language, str]] = {
    "greeting": {
        "en": "Hello, I am Drishti. Take a photo, choose a file or paste text, and I will read and explain it. Say stop at any time.",
        "hi": "नमस्ते, मैं दृष्टि हूँ। फ़ोटो लीजिए, फ़ाइल चुनिए या टेक्स्ट डालिए, मैं पढ़कर समझाऊँगी। रोकने के लिए रुको बोलिए।",
        "hinglish": "Namaste, main Drishti hoon. Photo lijiye, file chuniye ya text daaliye, main padhkar samjhaungi. Rokne ke liye ruko boliye.",
    },
    # said instead of the greeting after the simulated "Hey Drishti"
    "wake": {"en": "Yes, tell me.", "hi": "जी, बताइए।", "hinglish": "Ji, bataiye."},
    "ready_bill": {"en": "I have the document. It looks like a bill.", "hi": "दस्तावेज़ मिल गया। यह बिल लगता है।", "hinglish": "Document mil gaya. Yeh bill lagta hai."},
    "ready_letter": {"en": "I have the document. It looks like a letter.", "hi": "दस्तावेज़ मिल गया। यह चिट्ठी लगती है।", "hinglish": "Document mil gaya. Yeh letter lagta hai."},
    "ready_medicine": {"en": "I have the document. It looks like a medicine label.", "hi": "दस्तावेज़ मिल गया। यह दवा का लेबल लगता है।", "hinglish": "Document mil gaya. Yeh dawa ka label lagta hai."},
    "ready_message": {"en": "I have the document. It looks like a message.", "hi": "दस्तावेज़ मिल गया। यह मैसेज लगता है।", "hinglish": "Document mil gaya. Yeh message lagta hai."},
    "ready_book": {"en": "I have the document. It looks like a book or an article.", "hi": "दस्तावेज़ मिल गया। यह किताब या लेख लगता है।", "hinglish": "Document mil gaya. Yeh kitaab ya article lagta hai."},
    "ready_other": {"en": "I have the document.", "hi": "दस्तावेज़ मिल गया।", "hinglish": "Document mil gaya."},
    "unclear_photo": {
        "en": "That was not clear. Please take the photo again.",
        "hi": "साफ़ नहीं दिखा। दोबारा फ़ोटो लीजिए।",
        "hinglish": "Saaf nahi dikha. Dobara photo lijiye.",
    },
    "truncated": {
        "en": "It is very long, so I only have the first part.",
        "hi": "यह बहुत लंबा है, इसलिए मेरे पास सिर्फ़ पहला हिस्सा है।",
        "hinglish": "Yeh bahut lamba hai, isliye mere paas sirf pehla hissa hai.",
    },
    "offer_explain": {
        "en": "Shall I explain it? Say yes or no.",
        "hi": "क्या मैं इसे समझाऊँ? हाँ या नहीं बोलिए।",
        "hinglish": "Kya main ise samjhaun? Haan ya nahi boliye.",
    },
    "declined": {
        "en": "Okay. Say read, or ask me a question.",
        "hi": "ठीक है। पढ़ने को कहिए, या सवाल पूछिए।",
        "hinglish": "Theek hai. Padhne ko kahiye, ya sawaal poochhiye.",
    },
    "no_document": {
        "en": "There is no document yet. Take a photo, choose a file or paste text.",
        "hi": "अभी कोई दस्तावेज़ नहीं है। फ़ोटो लीजिए, फ़ाइल चुनिए या टेक्स्ट डालिए।",
        "hinglish": "Abhi koi document nahi hai. Photo lijiye, file chuniye ya text daaliye.",
    },
    "failed": {
        "en": "I could not do that just now. Please try again.",
        "hi": "अभी यह नहीं हो पाया। दोबारा कोशिश कीजिए।",
        "hinglish": "Abhi yeh nahi ho paya. Dobara koshish kijiye.",
    },
    "book_end": {"en": "That is the end of the document.", "hi": "दस्तावेज़ पूरा हो गया।", "hinglish": "Document poora ho gaya."},
    "no_translation": {
        "en": "I could not translate this part, so I will read it as written.",
        "hi": "यह हिस्सा अनुवाद नहीं हो पाया, इसलिए जैसा लिखा है वैसा पढ़ूँगी।",
        "hinglish": "Yeh hissa translate nahi ho paya, isliye jaisa likha hai waisa padhungi.",
    },
    "language_set": {
        "en": "Okay, I will speak English.",
        "hi": "ठीक है, अब मैं हिंदी में बोलूँगी।",
        "hinglish": "Theek hai, ab main Hinglish mein bolungi.",
    },
    # ---- scam check: there is deliberately no line that calls anything safe ----------------------
    "scam_warning": {
        "en": "Careful, this may be a scam. Do not share an OTP or send money.",
        "hi": "सावधान, यह धोखा हो सकता है। किसी को ओटीपी या पैसे न दें।",
        "hinglish": "Savdhaan, yeh dhokha ho sakta hai. Kisi ko OTP ya paise na dein.",
    },
    "risky_secret": {"en": "This looks risky, because it talks about an OTP, PIN or password.", "hi": "यह जोखिम भरा लगता है, क्योंकि इसमें ओटीपी, पिन या पासवर्ड की बात है।", "hinglish": "Yeh risky lagta hai, kyunki ismein OTP, PIN ya password ki baat hai."},
    "risky_kyc": {"en": "This looks risky, because it threatens your account or asks for a KYC update.", "hi": "यह जोखिम भरा लगता है, क्योंकि इसमें खाता बंद होने या केवाईसी अपडेट की बात है।", "hinglish": "Yeh risky lagta hai, kyunki ismein account band hone ya KYC update ki baat hai."},
    "risky_prize": {"en": "This looks risky, because it promises a prize or reward.", "hi": "यह जोखिम भरा लगता है, क्योंकि इसमें इनाम का लालच है।", "hinglish": "Yeh risky lagta hai, kyunki ismein inaam ka laalach hai."},
    "risky_link": {"en": "This looks risky, because it has a link.", "hi": "यह जोखिम भरा लगता है, क्योंकि इसमें लिंक है।", "hinglish": "Yeh risky lagta hai, kyunki ismein link hai."},
    "risky_urgency": {"en": "This looks risky, because it pushes you to act in a hurry.", "hi": "यह जोखिम भरा लगता है, क्योंकि इसमें जल्दबाज़ी का दबाव है।", "hinglish": "Yeh risky lagta hai, kyunki ismein jaldbaazi ka pressure hai."},
    "looks_normal": {
        "en": "This looks normal: I found no link, OTP request, prize, KYC threat or pressure. I can still be wrong.",
        "hi": "यह सामान्य लगता है: मुझे लिंक, ओटीपी, इनाम, केवाईसी धमकी या दबाव नहीं मिला। फिर भी मैं गलत हो सकती हूँ।",
        "hinglish": "Yeh normal lagta hai: mujhe link, OTP, inaam, KYC dhamki ya pressure nahi mila. Phir bhi main galat ho sakti hoon.",
    },
    "scam_unknown": {"en": "I could not finish the check, so do not trust it yet.", "hi": "जाँच पूरी नहीं हो पाई, इसलिए अभी भरोसा न करें।", "hinglish": "Jaanch poori nahi ho paayi, isliye abhi bharosa na karein."},
    "call_official": {
        "en": "Confirm by calling the official number.",
        "hi": "आधिकारिक नंबर पर कॉल करके कन्फर्म करें।",
        "hinglish": "Official number par call karke confirm karein.",
    },
    # ---- medicine: only what is printed, and always the doctor ---------------------------------
    "medicine_name": {"en": "Printed name: {value}.", "hi": "छपा हुआ नाम: {value}।", "hinglish": "Chhapa hua naam: {value}."},
    "medicine_expiry": {"en": "Expiry: {value}.", "hi": "एक्सपायरी: {value}।", "hinglish": "Expiry: {value}."},
    "medicine_dosage": {"en": "Printed dosage: {value}.", "hi": "छपी हुई खुराक: {value}।", "hinglish": "Chhapi hui dosage: {value}."},
    "medicine_no_name": {"en": "I cannot find a clearly printed name.", "hi": "साफ़ छपा हुआ नाम नहीं मिला।", "hinglish": "Saaf chhapa hua naam nahi mila."},
    "medicine_no_expiry": {"en": "I cannot find a clearly printed expiry date.", "hi": "साफ़ छपी हुई एक्सपायरी नहीं मिली।", "hinglish": "Saaf chhapi hui expiry nahi mili."},
    "medicine_no_dosage": {"en": "No dosage is clearly printed.", "hi": "खुराक साफ़ छपी हुई नहीं है।", "hinglish": "Dosage saaf chhapi hui nahi hai."},
    "medicine_only": {
        "en": "For medicines I only read the name, expiry and dosage.",
        "hi": "दवा के लिए मैं सिर्फ़ नाम, एक्सपायरी और खुराक पढ़ती हूँ।",
        "hinglish": "Dawa ke liye main sirf naam, expiry aur dosage padhti hoon.",
    },
    "ask_doctor": {"en": "Please confirm with a doctor.", "hi": "डॉक्टर से कन्फर्म करें।", "hinglish": "Doctor se confirm karein."},
    # ---- yes or no ------------------------------------------------------------------------------
    "emergency_open": {
        "en": "The emergency numbers are on the screen. Press the number you want.",
        "hi": "आपातकाल के नंबर स्क्रीन पर हैं। जो नंबर चाहिए उस पर दबाइए।",
        "hinglish": "Madad ke numbers screen par hain. Jo number chahiye us par dabaiye.",
    },
    "camera_open": {
        "en": "The camera is on. Hold the paper in front of it, then say photo lo or press the button.",
        "hi": "कैमरा चालू है। कागज़ को कैमरे के सामने रखिए, फिर फ़ोटो लो बोलिए या बटन दबाइए।",
        "hinglish": "Camera chalu hai. Kaagaz camera ke saamne rakhiye, phir photo lo boliye ya button dabaiye.",
    },
    "photo_taking": {
        "en": "Taking the photo.",
        "hi": "फ़ोटो ले रही हूँ।",
        "hinglish": "Photo le rahi hoon.",
    },
    "nothing_to_repeat": {
        "en": "There is nothing to repeat yet. Tell me what you need.",
        "hi": "अभी दोहराने के लिए कुछ नहीं है। बताइए, क्या चाहिए?",
        "hinglish": "Abhi dohraane ke liye kuch nahi hai. Bataiye, kya chahiye?",
    },
    "nothing_waiting": {
        "en": "Nothing is waiting for a yes or no. Tell me what you need.",
        "hi": "अभी किसी हाँ या ना का इंतज़ार नहीं है। बताइए, क्या चाहिए?",
        "hinglish": "Abhi koi haan ya na baaki nahi hai. Bataiye, kya chahiye?",
    },
}


def line(key: str, language: Language, **values: str) -> str:
    """The line in one of the written languages; English for any other."""
    template = LINES[key].get(language, LINES[key]["en"])
    return template.format(**values) if values else template


GREETING: dict[Language, str] = LINES["greeting"]
