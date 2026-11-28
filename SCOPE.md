> **Status, 28 November 2026: superseded.** This was the original Round 2 scope (messages, payments, banknote check). The product now reads and explains documents, has an audiobook and multilingual voice, and its plan is [ROADMAP.md](ROADMAP.md). Current design: [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md).

# DrishtiPath — Technical MVP Implementation Guide

*Your voice. Your phone. Your independence.*

**Hackathon Round 2 • MVP Build Blueprint**

Technical implementation document | One-day MVP build plan

> **The one-day goal:** Deliver a genuinely usable voice-first demo: activate by a simple control or demonstrated wake phrase, speak a request, complete a simulated task, hear the result, and stop using voice. Prioritise reliability over feature count.

> **Update, 27 November 2026:** For now the prototype supports Hindi, English and Hinglish only, has three simple pages, and uses a LiveKit voice agent. Demo mode and the offline fallback were later removed. Where this scope differs, [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md) applies.

---

## 1. Executive summary

DrishtiPath is a multilingual, voice-first accessibility assistant for blind and low-vision people in India. It helps users complete common smartphone tasks through natural speech instead of relying on visual navigation, small controls or complex screen-reader gestures. The Round 2 deliverable is a web-based functional prototype that demonstrates the interaction model with local mock data. It does not control other phone apps and does not send real messages or move real money.

### The problem

Many apps contain unlabelled controls, changing screens and inaccessible flows. Screen readers such as TalkBack are valuable but require learning and may not work consistently in every app. Blind and low-vision users can end up asking another person to read messages, identify objects or help with payments, reducing independence and privacy.

### The proposed solution

DrishtiPath uses a simple loop: **Activate → Speak → Understand → Execute safely → Speak the result → Stop.** A user can ask to read a message, dictate a reply, simulate a UPI payment, or identify a banknote using the camera. The assistant responds briefly in the user's language.

### Target users

| Priority | Users | Needs |
| --- | --- | --- |
| Primary | Blind and low-vision people in India | Hands-free activation, speech-based task completion, privacy and safe interaction |
| Secondary | Older adults, people with low digital literacy or hand-mobility limitations | Simple commands, large controls, spoken feedback |

> **Product principle:** Do not make the user navigate the app to find a feature. Let the user state the task and let DrishtiPath choose the relevant workflow.

---

## 2. Round 2 scope: what to build in one day

Build a narrow but complete vertical slice. Do not attempt a production Android accessibility layer in one day.

| Priority | Feature | One-day MVP definition |
| --- | --- | --- |
| P0 | Voice activation and response | Large accessible mic button; keyboard activation; speech input; spoken response |
| P0 | Intent routing | Recognise `READ_MESSAGE`, `SEND_REPLY`, `MAKE_PAYMENT`, `IDENTIFY_BANKNOTE`, `STOP`/`CANCEL` |
| P0 | Message flow | Read mock contact message; dictate reply; read it back; confirm yes/no; update local mock data |
| P0 | UPI simulator | Extract payee and amount; read back; yes/no; mock PIN screen; simulated success only |
| P0 | Stop and cancel | Stop phrase interrupts speech/tasks; cancel pending transaction; return to idle |
| P1 | Camera reader | Voice request opens camera after permission; capture a frame; identify banknote or use sample fallback |
| P1 | Languages | Hindi first; Tamil/Bengali/English language config and scripted demo phrases |
| P1 | Demo fallback | Manual toggle plus automatic fallback on API error or >5-second timeout |
| P2 | Wake phrase demo | Foreground/simulated "Hey Drishti" activation; do not claim background wake word on web |
| P2 | Accessibility polish | Screen-reader labels, large text, contrast, focus order, live announcements |

> **Scope guard:** A one-day web MVP cannot reliably listen in the background, use a system-wide hardware shortcut, or control other Android apps. Those are native Android / Round 3 work. Demonstrate the concept honestly.

---

## 3. How DrishtiPath starts: activation methods

The team selected two activation methods: (1) a physical-button/shortcut approach and (2) a wake phrase such as "Hey Drishti". These are complementary, but their implementation differs between the web MVP and the future Android app.

| Method | User experience | Round 2 web prototype | Round 3 Android |
| --- | --- | --- | --- |
| 1. Physical shortcut | User presses a configured phone shortcut to start/stop DrishtiPath without finding an on-screen control. | Use a large accessible button and Space/keyboard shortcut to demonstrate the interaction. A browser cannot reliably capture volume/power buttons system-wide. | Investigate supported Android accessibility shortcuts, assistant-role integration or a native app shortcut. Avoid promising a universal volume-button combo. |
| 2. Wake phrase | User says "Hey Drishti"; assistant begins listening and replies "Ji, bataiye". | Simulate wake phrase while the app is open and in the foreground, or use a clearly labelled demo trigger. Browser background wake-word detection is not reliable or guaranteed. | Explore Android VoiceInteractionService / assistant-role integration and a consent-based wake-word engine. Respect OS restrictions, battery and microphone privacy. |

> **First-time setup:** Use TalkBack-compatible onboarding. Explain the activation phrase, stop phrase, language and microphone/camera permissions. Request permissions only when needed. After setup, everyday tasks should not require visual navigation.

---

## 4. How DrishtiPath stops

Stopping must not depend on finding a close button. Implement global stop/cancel handling as a fast local control path, separate from the LLM. It must interrupt speech and stop camera capture immediately.

| Trigger | Expected behaviour |
| --- | --- |
| Hindi: Ruko / Band karo / Bas | Stop current speech, camera and task; return to idle |
| Tamil: Niruthu | Stop current speech, camera and task; return to idle |
| Bengali: Thamo | Stop current speech, camera and task; return to idle |
| English: Stop / Cancel | Stop current speech, camera and task; return to idle |
| Session timeout | Give a short warning, then stop mic/camera and return to idle |
| Physical shortcut | Configured shortcut should start/stop the session in native Android; keyboard shortcut is the web demo equivalent |

> **Payment exception:** During mock PIN entry, microphone capture must be disabled. Provide a separate accessible cancel control. Never send, speak, caption, log or store PIN digits.

---

## 5. Main user journey: banknote identification

This is the key hands-free camera scenario requested by the team.

### Example conversation

| Stage | User / assistant experience |
| --- | --- |
| Activate | User presses configured shortcut or says "Hey Drishti" (foreground demo in Round 2). |
| Ask | User: "Mere haath mein kitne rupaye ka note hai?" |
| Understand | Intent engine returns `IDENTIFY_BANKNOTE`, `language=hi`. |
| Camera | Assistant: "Ji, note ko phone ke camera ke saamne rakhiye." Camera opens automatically after permission. |
| Capture | MVP: capture a frame after the user request, with an accessible capture fallback. Advanced: analyse frames periodically and capture when a clear note is detected. |
| Identify | Vision API or scripted sample returns denomination and confidence. |
| Respond | Assistant: "Yeh 500 rupaye ka note lagta hai." If uncertain: "Main note ko saaf nahi dekh pa raha. Kripya dobara koshish karein." |
| Finish | Camera closes. Assistant offers a short follow-up window, then returns to idle. |

### Camera behaviour

- Open the rear camera automatically only after a clear identification request and camera permission.
- Announce that the camera is active. Do not silently or continuously capture images.
- For the one-day MVP, implement a single capture attempt and vision call; add continuous frame analysis only if the core voice flow is stable.
- Future improvement: use frame quality / banknote detection to give grounded spoken guidance such as "move closer" or "improve lighting". Do not invent positioning feedback.
- Close camera tracks when the task completes, is cancelled, times out or the user says stop.
- For medicine images, say when uncertain and do not make medical safety or dosage claims.

---

## 6. Message and simulated payment user journeys

### A. Read and reply to a message

1. User activates DrishtiPath and says: "Meri beti ka naya message padho."
2. Speech-to-text transcribes the request; intent engine identifies `READ_MESSAGE` and contact Beti.
3. Application reads the latest local mock message aloud.
4. User dictates a reply.
5. Assistant reads the exact reply back and asks whether to send it.
6. Only an explicit yes updates the local mock data. No cancels. Stop ends the session.

### B. Simulated UPI payment

1. User says: "Sharma store ko 240 rupaye bhejo."
2. Intent engine extracts `payee=Sharma General Store`, `amount=240`, `currency=INR`.
3. App validates the recipient and amount against mock data.
4. Assistant says: "Sharma General Store ko 240 rupaye bhejne hain. Kya yeh sahi hai?"
5. Wait for explicit yes. No cancels. Silence or ambiguity must not count as confirmation.
6. Show a simulated PIN screen. Keep microphone capture off and isolate masked PIN entry from LLM, captions, logs and persistent storage.
7. After mock submission, announce "Demo payment successful". No real payment API or money movement.

---

## 7. Architecture

The intent engine should return structured JSON, but the application — not the LLM — must decide whether an action is allowed. Validate the schema, resolve contacts from local data, enforce confirmations, and route stop/cancel commands locally.

### Intent schema examples

```json
{
  "task": "MAKE_PAYMENT",
  "contact": "Sharma General Store",
  "amount": 240,
  "currency": "INR",
  "language": "hi",
  "requires_confirmation": true
}
```

```json
{
  "task": "READ_MESSAGE",
  "contact": "Beti",
  "language": "hi"
}
```

```json
{
  "task": "IDENTIFY_BANKNOTE",
  "object_type": "banknote",
  "language": "hi"
}
```

**Supported intents:** `READ_MESSAGE`, `SEND_REPLY`, `MAKE_PAYMENT`, `IDENTIFY_BANKNOTE`, `CALL_FAMILY`, `STOP`, `CANCEL`, `UNKNOWN`.

---

## 8. Recommended tech stack

| Layer | Recommended choice | Use |
| --- | --- | --- |
| Frontend | React + Vite | Mobile-first web app and interaction state |
| Styling | Tailwind CSS | High contrast, large controls and responsive layout |
| Backend | Node.js + Express | Secure API proxy and service orchestration |
| Speech-to-text | Sarvam AI; browser Web Speech API fallback | Hindi/Tamil/Bengali/English speech recognition |
| Text-to-speech | Sarvam AI; browser SpeechSynthesis fallback | Spoken assistant responses |
| LLM | OpenAI API with structured output | Intent classification and parameter extraction |
| Vision | Gemini Vision or configurable vision-capable API | Banknote image analysis |
| Mock data | Local JSON | Contacts, messages, payees and scripted scenarios |
| Hosting | Vercel/Netlify frontend; suitable backend host | Shareable judging demo |

> **API security:** Keep Sarvam, OpenAI and vision API keys in backend environment variables. Do not put secret keys in React code. Add request timeouts and handle permission denial/API failure gracefully.

---

## 9. Multilingual configuration

Keep each language in its own configuration file so new languages can be added without editing task components.

```
client/src/languages/
  hi.json
  ta.json
  bn.json
  en.json
```

Each file should contain: language code/name, speech locale, yes/no/stop phrases, task phrases, listening/thinking/success/error messages and payment confirmation templates. Support Hinglish and mixed-language phrases. For the one-day build, make Hindi the fully tested live path; ensure Tamil and Bengali scripted flows work in demo mode if live speech quality is not ready.

---

## 10. Demo mode and offline fallback

- Provide a visible, keyboard-reachable Demo Mode toggle.
- Automatically switch to demo mode when speech, LLM or vision API fails or takes longer than five seconds.
- Announce the switch quietly: "Demo mode".
- Store scripted transcripts, expected intents and canned responses for each core task and language.
- Include mock contacts/messages, payees, sample banknote images and canned identification results.
- Ensure scripted mode completes the same confirmation, cancellation and stop flows as live mode.
- Do not leave the interface stuck after a timeout; cancel the pending request and move to the fallback path.

> **Demo reliability:** Before the judging session, test the complete demo with Wi-Fi disabled. A fallback that only changes a badge but cannot complete the tasks is not sufficient.

---

## 11. Accessibility and safety checklist

| Area | Requirement |
| --- | --- |
| Visual accessibility | High contrast; primary text 24px or larger; large touch targets; no colour-only meaning |
| Screen reader | Semantic HTML, descriptive ARIA labels, logical focus order, `aria-live` status and response region |
| Keyboard | All controls reachable; visible focus; Space/Enter activation; no keyboard traps |
| Speech | Short one- or two-sentence responses; same language as user; interruptible except mic disabled during PIN |
| Privacy | Mic/camera only when needed; announce active state; release resources on stop/completion |
| Payments | Always read back payee and amount; require explicit yes; no means cancel; mock-only transaction |
| Secrets | Never request OTP/password; never send or store PIN; isolate PIN entry |
| Scams | Warn about messages mentioning OTP, KYC, police, lottery or blocked account; do not auto-follow links |
| Uncertainty | Ask user to repeat or state uncertainty; no confident guess for unclear banknote/medicine |

---

## 12. One-day execution plan

The schedule below assumes a small team working in parallel. Freeze scope early and integrate continuously.

| Time block | Implementation workstream | Definition of done |
| --- | --- | --- |
| Hour 0–1 | All: setup, agree schema, repo and API contracts | App runs locally; task names and JSON contract fixed |
| Hour 1–3 | Frontend: home UI; Speech: mic/STT/TTS; Backend: intent endpoint | User can speak one Hindi command and hear a response |
| Hour 3–5 | Task team: message read/reply; intent team: routing and confirmation | Message flow works end-to-end with local data |
| Hour 5–6.5 | Payment flow and safety | ₹240 mock payment read-back, yes/no and isolated mock PIN screen |
| Hour 6.5–7.5 | Camera reader | Voice request opens camera; frame capture and sample/vision answer |
| Hour 7.5–8.5 | Demo mode and languages | Offline scripted flow works; Tamil/Bengali configs available |
| Hour 8.5–9.5 | Stop, accessibility and integration test | Stop interrupts; mic/camera released; keyboard and screen reader smoke test |
| Hour 9.5–10 | Deploy and rehearse | Public demo link; backup local demo; 3-minute script rehearsed |

> **If time slips:** Drop continuous camera guidance, real wake-word detection, and non-Hindi live speech integration before dropping the working voice loop, message flow, payment safety, stop command or demo fallback.

---

## 14. Suggested project structure

```
drishtipath/
  client/
    src/
      components/
        VoiceButton.jsx
        LiveCaption.jsx
        LanguageSelector.jsx
        DemoToggle.jsx
        StatusAnnouncer.jsx
      modules/
        Messages.jsx
        PaymentSimulator.jsx
        CameraReader.jsx
      services/
        activationService.js
        speechService.js
        intentService.js
        visionService.js
        demoService.js
        safetyService.js
      languages/
        hi.json
        ta.json
        bn.json
        en.json
      data/
        contacts.json
        messages.json
        payees.json
        demoScenarios.json
      App.jsx
  server/
    routes/
      speech.js
      intent.js
      vision.js
    services/
      sarvamService.js
      llmService.js
      visionService.js
    server.js
    .env.example
  README.md
```

---

## 15. Acceptance tests before submission

| Test | Pass condition |
| --- | --- |
| Activation | Button and keyboard shortcut start listening; wake phrase is clearly marked as foreground demo |
| Hindi voice | User speaks a message/payment command and hears a Hindi response |
| Message | Correct mock message is read; reply is read back; only yes sends |
| Payment | Correct payee and ₹240 are read back; no cancels; yes opens mock PIN screen |
| PIN | No digits in speech, captions, logs, LLM requests or persistent state; mic is off |
| Camera | Identification request opens camera after permission; capture and result work or scripted fallback answers |
| Stop | Ruko/Stop immediately interrupts TTS and camera and returns to idle |
| Demo | All three task flows work offline in demo mode |
| Fallback | API failure or timeout over five seconds switches to demo and announces it |
| Accessibility | Controls have labels; keyboard focus works; live announcements are available |
| Honesty | No real message, payment, background wake word or Android app control is claimed |

---

## 16. Three-minute judge demonstration

| Time | Demonstration |
| --- | --- |
| 0:00–0:25 | Explain the problem: everyday phone tasks can require sighted assistance. |
| 0:25–1:05 | Activate DrishtiPath; read Beti's mock message; dictate and confirm a reply. |
| 1:05–1:50 | Say "Sharma store ko 240 rupaye bhejo"; show read-back, yes confirmation and silent mock PIN flow. |
| 1:50–2:25 | Ask "Mere haath mein kitne rupaye ka note hai?"; show automatic camera opening and identification. |
| 2:25–3:00 | Say "Ruko"; explain the two activation methods, safety model, demo fallback and Android Round 3 plan. |

---

## 17. Round 3 roadmap

- Native Android application and onboarding designed to work with TalkBack.
- Real supported activation mechanisms: assistant-role / VoiceInteractionService research, configured accessibility shortcuts and consent-based wake-word operation.
- Background activation only where Android policies, device capabilities, battery and privacy requirements permit.
- More robust camera frame analysis and spoken positioning assistance.
- Permitted notification/message integrations and guided hand-off to external apps; no bypass of banking security.
- More Indian languages and user testing with blind and low-vision participants.
- Pilot with accessibility organisations; measure independent task completion, task time, confidence, handover frequency, language fairness and safety.

---

## 18. Copy-paste build instruction for the vibe-coding tool

```
Build DrishtiPath, a functional React + Vite + Tailwind voice-first accessibility web MVP for blind and low-vision users in India. This is a one-day hackathon build. Prioritise a working end-to-end Hindi voice loop, then add scripted Tamil, Bengali and English demo scenarios.

The home screen must have one huge accessible Hold-to-Speak button, live transcript, spoken response, language selector, visible Demo Mode toggle and a simulated 'Hey Drishti' foreground activation. Support Space/keyboard activation. Do not claim browser background wake-word listening or system-wide hardware-button support.

Pipeline: microphone → STT (Sarvam, browser fallback) → language detection → LLM structured intent JSON (OpenAI) → schema and safety validation → task module → TTS (Sarvam, browser fallback). Put all API keys on the backend.

Implement:
1. Messages: read a local mock contact's latest message; accept dictated reply; read it back; only explicit yes updates mock data; no cancels.
2. UPI simulator: parse payee and amount; read back details; wait for yes; show mock PIN screen with microphone disabled and masked ephemeral input; never transmit, speak, caption, log or persist PIN digits; no real payment.
3. Camera reader: when user asks to identify a banknote, request permission if needed, open rear camera automatically, capture a frame or offer an accessible capture fallback, call a configurable vision API or demo response, speak result and close camera. State uncertainty honestly.
4. Global stop: Hindi ruko/band karo, Tamil niruthu, Bengali thamo, English stop/cancel. Handle locally without waiting for LLM; interrupt TTS, stop camera, cancel pending work and return idle.
5. Demo fallback: scripted transcript, intent and spoken response for all tasks/languages; sample camera images; auto switch if any API fails or exceeds 5 seconds; manual keyboard-accessible toggle; announce 'Demo mode'. Verify offline.

Accessibility: semantic HTML, ARIA labels, aria-live announcements, logical keyboard focus, large high-contrast text, large touch targets and spoken state cues. Announce mic/camera use and release resources on stop/timeout. Use local JSON mock data. No real messages, payments, banking credentials or app control.

Build modular components and services. Do not spend time on decorative landing pages. First make the microphone → intent → spoken response work. Then finish message, payment, camera, stop and demo fallback. Run the acceptance tests and provide setup instructions in README.
```

---

## 19. Final MVP definition

> **Build this, not the entire vision:** A blind user can activate DrishtiPath using the demonstrated shortcut or wake phrase, ask in Hindi to read a message or identify a banknote, hear the assistant respond, safely confirm a simulated ₹240 payment, and stop the session by saying "Ruko".

The Round 2 success measure is a reliable, honest, accessible demonstration — not the number of integrations. Round 3 is where the team should move from a web simulation to native Android activation and deeper device integration.

*Technical guide • Round 2 scope • 1-day build plan*
