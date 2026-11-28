# DrishtiPath — System Design (Round 2 prototype)

Reads with: [SCOPE.md](../SCOPE.md) · [IMPLEMENTATION_PLAN.md](IMPLEMENTATION_PLAN.md) · [DRISHTI_PROMPT.md](DRISHTI_PROMPT.md)

Status: updated 27 November 2026. Where this document differs from SCOPE.md, this document wins (see section 12).

Decided: Hindi, English and Hinglish only · three simple pages · LiveKit Cloud project `drishtipath` · UPI is a simulator, not connected to any UPI app.

## 1. Goal and limits

A blind or low-vision user opens one web page, activates **Drishti**, speaks, and completes three tasks: read and reply to a message, make a simulated UPI payment, identify a banknote. They can stop at any moment.

Not included: Tamil and Bengali (later), real messages or money, any connection to UPI apps or banks, control of other apps, background wake word, hardware-button capture, user accounts, a database, calling family (`CALL_FAMILY` gets a polite "not available yet").

## 2. Architecture

The voice agent uses LiveKit Agents (Python). It cannot run on Vercel because it is a long-running process, so it runs on LiveKit Cloud.

```mermaid
flowchart LR
  subgraph Browser["Browser (phone)"]
    UI[React + Vite UI]
    PIN[Mock PIN screen<br/>local state only]
    CAM[Camera capture]
    DEMO[Offline demo engine]
  end
  subgraph Vercel
    TOKEN["/api/token"]
    NOTE["/api/identify-note"]
  end
  subgraph LK["LiveKit Cloud: project drishtipath"]
    ROOM[Room, WebRTC]
    AGENT[drishti-voice-agent]
  end
  UI -->|start session| TOKEN
  UI <-->|audio, transcript, RPC| ROOM
  ROOM <--> AGENT
  AGENT --> STT[Sarvam STT]
  AGENT --> LLM[LLM tool calling]
  AGENT --> TTS[Sarvam TTS]
  CAM -->|one JPEG frame| NOTE
  NOTE --> VIS[Vision model]
```

| Part | Runs on | Responsibility |
| --- | --- | --- |
| Web app | Vercel (static) | Activation, captions, camera, PIN screen, stop button, demo mode |
| `/api/token` | Vercel function | Issues a short-lived LiveKit token and dispatches the agent |
| `/api/identify-note` | Vercel function | Sends one frame to the vision model, returns a validated result |
| Voice agent | LiveKit Cloud | Speech loop, language, tool routing, confirmations, mock message and payee data |
| Demo engine | Browser | Scripted flows with pre-recorded audio when the network or agent fails |

## 3. Who decides what

The model understands the request. Code decides what happens.

| Decision | Owner |
| --- | --- |
| Which task the user wants, and its contact or amount | LLM, through tool calls (replaces the separate intent-JSON step in the scope) |
| Is the payee or contact real, is the amount valid (whole rupees, 1 to 10,000) | Tool code against mock data |
| Read-back wording | Fixed templates per language, no model call |
| Is this "yes", "no" or "stop" | Code, from the transcript |
| Sending the reply, opening the PIN screen | Code only. There is no "confirm" tool the model can call |

### Confirmation rules

- A pending action exists only after its read-back **finished playing**. An interrupted read-back is read again.
- Only a whole utterance matching the yes list confirms. "Haan, lekin amount badlo" does not.
- Unclear answer: ask once more, then cancel.
- Silence for 30 seconds: cancel.
- One pending action at a time. A new task, a stop or a disconnect clears it.

## 4. Session states

```mermaid
stateDiagram-v2
  [*] --> Idle
  Idle --> Connecting: tap, Space or "Hey Drishti" demo button
  Connecting --> Listening: agent ready
  Connecting --> Demo: no agent in time
  Listening --> Working: request understood
  Working --> Dictating: reply to a message
  Dictating --> Confirming: draft read back
  Working --> Confirming: payment read back
  Working --> Camera: identify banknote
  Camera --> Listening: result spoken
  Confirming --> PinEntry: yes (payment)
  Confirming --> Listening: yes (reply sent) or no
  PinEntry --> Listening: submitted or cancelled
  Listening --> Idle: stop, timeout
```

Stop is accepted from every state and returns to Idle. In PinEntry it comes from the button or Escape, because the microphone is off.

## 5. Voice pipeline

| Stage | Setting | Notes |
| --- | --- | --- |
| VAD | Silero, threshold 0.6 | |
| STT | Sarvam `saaras:v4`, `codemix`, `hi-IN` | |
| Turn handling | STT end-of-speech, adaptive interruption | Test that "ruko" interrupts; if not, set `INTERRUPTION_MODE=vad` |
| LLM | `LLM_PROVIDER` + `LLM_MODEL` | Drishti prompt, five tools |
| TTS | Sarvam `bulbul:v4-flash`, `ishita_enhi_companion` | |
| Noise cancellation | ai-coustics | |
| Output guard | Blocks prompt leakage | Regenerate the marks from the new prompt |
| Idle handling | Reminder, then hang up | New lines in three languages; **paused** during PIN entry and camera capture |

## 6. Languages

Supported: `hi`, `en`, `hinglish`. Tamil and Bengali are left for later.

1. The selector on the Home page sets the starting language (default Hinglish) and is sent in the job metadata.
2. Each turn, `language.py` picks the reply language from an explicit request, the script of the transcript, Roman Hindi words, the speech-to-text language tag and the previous language.
3. The prompt gets a "Reply language now" section.
4. Voice and speech-to-text settings: one Hindi and English voice, `hi-IN` with `codemix`.

Fixed lines (greeting, read-backs, warnings, reminders) exist in all three languages.

## 7. Task flows

### Messages
1. `read_latest_message(contact)` returns the mock message. A code check adds a spoken scam warning when it mentions OTP, KYC, police, lottery or a blocked account.
2. `start_reply(contact, text?)`. Without text, Drishti asks for it and code takes the next utterance **verbatim** as the draft. A whole-utterance stop word still stops; a stop word inside a sentence is part of the reply.
3. Fixed read-back, then confirmation. On yes the agent updates its message list and pushes it to the page.

### Payment
```mermaid
sequenceDiagram
  participant U as User
  participant A as Agent
  participant W as Web app
  U->>A: "Sharma store ko 240 rupaye bhejo"
  A->>A: start_payment: match payee, check amount
  A->>U: Fixed read-back of payee and amount
  U->>A: "Haan"
  A->>A: turn off audio input, pause idle timer
  A->>W: RPC drishti.openPin
  W->>W: mic off, user types masked PIN
  W-->>A: submitted or cancelled (no digits)
  W->>W: clear PIN state
  A->>W: turn mic back on
  A->>U: "Demo payment successful"
```

PIN rules: digits stay in one component's memory; never in RPC, requests, logs, storage, captions or `aria-live`; typed chat is disabled; the screen closes after 60 seconds. The PIN screen tells the user to use headphones and any made-up digits, because a phone screen reader may speak keys aloud.

### Banknote
1. `identify_banknote()` sends RPC `drishti.captureNote`.
2. The page announces that the camera is on, opens the rear camera, captures one frame after a short delay (or on the large capture button), posts it to `/api/identify-note`, and closes the camera.
3. The function returns `{status, denomination}`. `identified` is accepted only for 10, 20, 50, 100, 200 or 500 with the model marking the whole note clearly visible. Anything else is `uncertain`.
4. Drishti speaks a fixed line: "looks like", or "I cannot see it clearly".

**Safety rule:** a real camera frame never gets a canned answer. If the vision call fails, Drishti says it could not check. Sample images are used only in demo mode and are announced as samples. The feature does not check whether a note is genuine.

## 8. Stop

| Path | Speed | What it does |
| --- | --- | --- |
| Button or Escape | Immediate, in the browser | Mutes agent audio, closes camera and PIN, disconnects, returns to Idle |
| Spoken stop word | After speech detection and the final transcript | Voice activity cuts Drishti off; code matches the word, clears pending work, sends `drishti.stop`, skips the model |

Words: `ruko`, `band karo`, `bas`, `stop`, `cancel`, plus Devanagari forms. They match only as the **whole utterance** (optionally with "Drishti"), so "bas itna hi" does not stop anything.

## 9. Interfaces

### `POST /api/token`
Request `{"language": "hi"}`. Response `{"serverUrl", "participantToken", "roomName"}`.
Token: 10-minute life, one room, microphone and data only. Dispatches `drishti-voice-agent` with metadata `{"sessionId", "userIdentity", "language"}`.

### `POST /api/identify-note`
Request `{"image": "<base64 JPEG, under 1 MB>"}`. Response `{"status": "identified" | "uncertain" | "error", "denomination": 500}`. 10-second timeout. Frames are not stored.

### RPC (agent → page)
| Method | Payload | Page returns |
| --- | --- | --- |
| `drishti.showMessages` | message list | `ok` |
| `drishti.showPayment` | payee, amount, state | `ok` |
| `drishti.openPin` | payee, amount | `submitted` or `cancelled` |
| `drishti.captureNote` | none | status and denomination |
| `drishti.stop` | none | `ok` |

`openPin` and `captureNote` wait longer than the 2-second default in `UiBridge`: 65 seconds and 30 seconds. The agent accepts RPC only from the session's own user.

## 10. Failure and demo mode

| Failure | Behaviour |
| --- | --- |
| Token request fails, or agent not ready within 25 s | Switch to demo mode, announce it |
| Agent still "thinking" 8 s after a request (outside camera and PIN) | Cancel pending work, disconnect, switch to demo |
| Vision call fails | Say it could not check; stay live |
| Microphone or camera denied | Say what is blocked and how to allow it; offer demo mode |
| Provider out of credit | `provider_notice.py` tells the page, then demo |

25 seconds for joining, because the first call to a cold local agent took up to about 19 seconds in testing. Measure the hosted agent in step 8.

A lost connection also switches to demo. A blocked microphone shows an error with a "Try demo mode" button.

Demo mode runs entirely in the browser: scripted transcript, the same confirmation, cancel and stop states, pre-recorded Drishti audio for each line, and a drawn sample banknote. It uses large buttons for the user's turns, with **no speech recognition**, and says so. Assets are cached when the page first loads so it works with Wi-Fi off.

## 11. Security, privacy, cost

- Keys exist only in Vercel environment variables and LiveKit secrets.
- `/api/token` is public and spends paid minutes: check the request origin, rate-limit per IP (best effort, since serverless instances do not share memory), cap calls with `MAX_CALL_S=300`, and cap spend at the providers.
- Session recording and transcript upload are off. Confirm the exact LiveKit setting in step 4.
- Logs hold event names and timings, not message text.
- Message text is passed to the model as quoted data, never as instructions.
- The page says that speech goes to cloud services.

## 12. Gaps fixed against SCOPE.md

| # | Gap | Fix |
| --- | --- | --- |
| 1 | Section 13 missing | Covered here: security, privacy, cost and configuration (sections 11 and 13) |
| 2 | `CALL_FAMILY` has no feature | Out of scope; spoken "not available yet" |
| 3 | "Bas" missing from build prompt; common word | Included, whole-utterance match only |
| 4 | Stop impossible by voice during PIN | Button and Escape; added to tests |
| 5 | Final definition omits reply | Reply is required |
| 6 | "Local" voice stop is not possible with cloud speech-to-text | Two stop paths, stated honestly |
| 7 | Offline demo cannot use a cloud agent or reliable browser voices | Browser demo engine with recorded audio |
| 8 | Canned banknote answer could mislead a blind user | Never used for a real frame |
| 9 | Screen reader and Drishti speak over each other | While voice is live, `aria-live` announces state changes only; "read captions aloud" is an opt-in |
| 10 | 5-second fallback could fire on every cold start | 25 s to join, 10 s for the banknote check |
| 11 | Model could paraphrase a reply or accept a vague yes | Verbatim draft, templates, confirmation in code |
| 12 | Idle timer could hang up during PIN entry | Paused |
| 13 | Tamil and Bengali had no voice or detection plan | Left out for now |
| 14 | Open token endpoint | Section 11 |
| 15 | Express server plus separate host | Two Vercel functions; no separate backend |
| 16 | Browser speech fallback and OpenAI in the stack | Replaced by the LiveKit pipeline; demo mode is the fallback |

## 13. Configuration and layout

```
DrishtiPath/
  api/                token.js, identify-note.js        (written new)
  src/                                                  (written new)
    pages/            Home.jsx, Assistant.jsx, Help.jsx
    components/       StatusBanner, Captions, StopButton, MessagesPanel,
                      PaymentPanel, PinDialog, CameraPanel
    voice/            useDrishtiSession.js, rpc.js
    demo/             demoEngine.js, scenarios.json
    i18n/             hi.json, en.json, hinglish.json
  public/audio/       recorded demo lines
  agent/              the voice agent
    src/              agent.py, prompts.py, language.py, lines.py, state.py, ui.py,
                      idle.py, guard.py, provider_notice.py, speech.py, spoken.py, tools/
    data/             contacts.json, messages.json, payees.json
    tests/
  vercel.json
```

| Where | Variables |
| --- | --- |
| Vercel | `LIVEKIT_URL`, `LIVEKIT_API_KEY`, `LIVEKIT_API_SECRET`, `ANTHROPIC_API_KEY`, `VISION_MODEL`, `ALLOWED_ORIGIN` |
| LiveKit secrets | `SARVAM_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, the LLM key, `MAX_CALL_S`, voice tuning values |

`vercel.json` must send `Permissions-Policy: microphone=(self), camera=(self)`.

The LiveKit values come from the new `drishtipath` project, not from any other project.

The agent owns the mock data. The web build copies the same JSON for demo mode.

## 14. Interface design

Three pages, one column, no decoration.

| Page | Route | Content |
| --- | --- | --- |
| Home | `/` | Large "Start Drishti" button, language choice, demo mode toggle, "Hey Drishti (demo)" button, link to Help |
| Assistant | `/assistant` | Status, captions, Stop button. Message, payment and camera panels appear only when needed. PIN is a dialog |
| Help | `/help` | What to say, stop words, privacy, demo limits |

| Token | Value | Use |
| --- | --- | --- |
| `bg` | `#000000` | Page |
| `text` | `#FFFFFF` | All body text |
| `accent` | `#FFD60A` | Main button, focus ring (black text on it) |
| `danger` | `#FF6B6B` | Stop, errors (always with a text label) |
| Type | 24 px body, 32 px status, 40 px amounts | Minimum sizes |
| Touch | 64 px minimum; main button 200 px | Targets |
| Focus | 4 px solid `accent` | Every control |
| Motion | None required; respect reduced motion | |

| Component | States | Accessibility |
| --- | --- | --- |
| StartButton | idle, connecting, listening, speaking, error | One real `button`; label changes with state; Space and Enter |
| StopButton | hidden when idle, active | Always same position; Escape |
| StatusBanner | one per session state | `role="status"` |
| Captions | live, final | Not announced by default |
| PinDialog | entry, submitted, cancelled | Modal dialog, focus trapped, Escape cancels, `type="password"` |
| CameraPanel | opening, ready, captured, denied | Announces camera on and off; large capture button |
