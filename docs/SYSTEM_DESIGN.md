# DrishtiPath: system design

Status: 28 November 2026. This describes the code as it is. The product plan is [ROADMAP.md](../ROADMAP.md).

## 1. Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[React + Vite pages]
    STORE[Reading place, language<br/>on this device only]
  end
  subgraph Vercel
    TOKEN["/api/token"]
    READ["/api/read-document"]
  end
  subgraph LiveKit Cloud
    ROOM[Room, WebRTC]
    AGENT[drishti-voice-agent]
  end
  UI -->|start call| TOKEN
  UI <-->|mic audio, captions, RPC| ROOM
  ROOM <--> AGENT
  UI -->|photo, PDF, text, link| READ
  READ --> VISION[Claude: photo text, type]
  UI -->|document text stream| ROOM
  AGENT --> STT[Sarvam speech-to-text]
  AGENT --> LLM[Claude: tool calls]
  AGENT --> TTS[Sarvam text-to-speech]
```

| Part | Where | Responsibility |
| --- | --- | --- |
| Website (`src/`) | Vercel, static | Pages, talk button, document input, reading controls, captions |
| `/api/token` | Vercel function | Short-lived LiveKit token; dispatches `drishti-voice-agent` |
| `/api/read-document` | Vercel function | Photo → text (vision), PDF → text, link → article text, document type |
| Voice agent (`agent/src/`) | LiveKit Cloud | Speech loop, tool routing, reading aloud, safety checks |

## 2. Who decides what

The model understands the request and writes the explanation. Code decides what is spoken, what is checked and what happens.

| Decision | Owner |
| --- | --- |
| Which tool the user wants | Model, through tool calls |
| Words of a document, reading order | Code (`documents.py`), copied from the photo or file |
| Scam signs | Code first; the model may only add signs (`reader.py`) |
| Medicine name, expiry, dosage | Only if those exact words are printed (`reader.py`, `printed()`) |
| Links and OTP/PIN codes | Removed by code before any model or speech sees them (`safe_to_say`) |
| Stop, yes/no, reading commands | Code, from the whole utterance (`tools/stop.py`, `tools/confirm.py`, `documents.command`) |

## 3. Documents

- One document at a time. A new one replaces the old one; the page sends it to the agent over a text stream.
- A photo is shrunk to 2000 px and sent to `/api/read-document`, which returns text, type and `unclear` when nothing is readable.
- A PDF is limited to 3 MB and 100 pages; a web page's main article is kept.
- Text is limited to 60,000 characters and cut at a sentence end.
- Reading aloud goes in sentence chunks of about 220 characters (`Audiobook`), with a place, a speed (0.75 to 1.5) and a pause.

## 4. Language

- Reply language is chosen per turn (`language.py`, `next_language`): an explicit request, then the script of the speech, then the previous language.
- Hindi and Hinglish are one spoken language; other languages are translated when needed, with numbers checked (`reader.translate`).
- Screen text is in Hinglish, Hindi and English (`src/i18n.js`).

## 5. Limits

| Limit | Value | Where |
| --- | --- | --- |
| Call length | `MAX_CALL_S`, 900 s in the example env | `agent.py` |
| Requests to `/api/read-document` | 12 per minute per IP | `read-document.js` |
| Starts of a call | 6 per minute per IP | `token.js` |
| Document size | 3 MB file, 60,000 characters | `read-document.js`, `documents.py` |

## 6. Privacy

- Words of a document are not stored or logged, unless the user presses Save. Saved documents are kept in the browser's IndexedDB (`src/voice/store.js`), are never sent by this app, and can be removed one at a time.
- Reading positions and speed are saved in the browser only, keyed by a fingerprint of the text.
- The website sends the browser only the microphone permission in the call token.
