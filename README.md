# BolBahi (बोलबही)

> **Voice-First Billing & Khata Assistant for Kirana Stores in India**  
> *Submission for Scaler x Wispr Flow Hackathon (Small Business Track)*

BolBahi is a voice-first billing and digital bahi-khata progressive web application designed for Indian kirana store owners. Tailored for one-handed use on mid-range Android smartphones at the billing counter, BolBahi introduces **"Munim ji"**—a respectful AI shop accountant persona who speaks natural Hindi and Hinglish. The store owner taps the mic once at shop opening, and as customers place verbal orders (*"Munim ji, Ramesh ji ka bill, 2 kg aata, 1 kg cheeni, 50 rupaye ki dal"*), Munim ji adds and prices items directly onto a thermal receipt slip, tracks inventory, manages customer credit (*udhaar/jama*), and sends instant WhatsApp receipts.

---

## 📸 Demo & Screenshots

| Live Thermal Bill Slip | Khata Ledger | Stock & Unified Catalog |
|:---:|:---:|:---:|
| *(Add screenshot of active bill)* | *(Add screenshot of customer khata)* | *(Add screenshot of stock list)* |

---

## ✨ Features

- **Respectful "Munim ji" Persona**: Snappy, conversational confirmations in natural Hindi, Hinglish, or English (*"Ji Seth ji, boliye!"*, *"Ji Seth ji, 2 kg aata aur 1 kg cheeni jod di"*).
- **Zero Arithmetic Hallucination**: The LLM never computes prices or balances. All line items, weights, amounts, discounts, stock decrements, and customer balances are calculated deterministically in browser-side IndexedDB via LiveKit RPC (`bolbahi.*`).
- **Clarification-First Policy**: When an item or customer name is ambiguous (*"dal"* when both Toor and Moong Dal exist), Munim ji immediately asks a short disambiguation question (*"Kaun si dal? Toor Dal ya Moong Dal?"*) rather than guessing.
- **Unified Catalog**: Single catalog for rates and inventory tracking. Spoken items are added directly to the active bill, while unknown items trigger quick price learning.
- **Hinglish Number & Weight Parser**: Recognizes colloquial terms like *aadha* (0.5), *paav* (0.25 kg), *dedh* (1.5), *dhai* (2.5), *sawa* (1.25), *paune* (0.75), *dozen* (12), as well as amount-based purchases (*"50 rupaye ki cheeni"*).
- **All-Day Kirana Session**: 8-hour session default (`MAX_CALL_S=28800`) with Screen Wake Lock API keeping the phone awake and responsive all day at the counter.
- **Mock WhatsApp Delivery**: Interactive receipt delivery modal with simulated WhatsApp chat bubble, check marks (single grey → double grey → double blue), Web Audio confirmation chime, and formatted thermal receipt text.
- **Offline-Ready PWA**: Fully installable PWA with Service Worker caching, local bundled fonts (Mukta & Baloo 2), and 100% on-device data persistence.

---

## 🏛️ Architecture

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          Store Owner Phone / PWA                        │
│                                                                         │
│   React 19 + Vite + Tailwind CSS v4                                      │
│   IndexedDB (Products, Customers, Bills, Ledger, Shop Settings)         │
│   Screen Wake Lock + Web Audio Chimes + WebRTC Audio Track              │
└────────────────────────────────────┬────────────────────────────────────┘
                                     │
                          LiveKit WebRTC Room
                    (Audio Stream + Bi-directional RPC)
                                     │
┌────────────────────────────────────┴────────────────────────────────────┐
│                    Python Voice Agent (agent/src/)                      │
│                                                                         │
│   1. Voice Activity Detection (Silero VAD + ai-coustics Enhancer)      │
│   2. Speech-to-Text: Sarvam AI (saaras:v4, codemix / translit)          │
│   3. LLM Orchestration: Google Gemini 3.8 Flash (gemini-3.8-flash)     │
│      - Fast tool-calling for add_items, set_customer, finalize_bill     │
│   4. Text-to-Speech: Sarvam AI (bulbul:v3, hi-IN ananya, pace 1.15)    │
└─────────────────────────────────────────────────────────────────────────┘
```

1. **Browser PWA**: Captures microphone input, plays back synthesized speech, renders thermal bill receipts and khata ledgers, and stores all business data in local IndexedDB.
2. **LiveKit Cloud**: Provides low-latency WebRTC transport for audio tracks and bi-directional RPC commands between browser and voice agent.
3. **Python Agent**:
   - Cleans incoming audio using Silero VAD and ai-coustics.
   - Transcribes speech using Sarvam AI STT (`saaras:v4`).
   - Dispatches structured tool calls via Google Gemini 3.8 Flash (`gemini-3.8-flash`).
   - Executes deterministic actions over RPC in the browser (`bolbahi.add_items`, `bolbahi.set_customer`, etc.).
   - Synthesizes snappy voice confirmations using Sarvam AI TTS (`bulbul:v3`).

---

## 🚀 How to Run

### Method 1: Two Terminals (Local Development)

#### Terminal 1: Web Frontend
```bash
# 1. Install dependencies
npm install

# 2. Start Vite dev server
npm run dev
```
Open [http://localhost:5173](http://localhost:5173). The app runs immediately with pre-loaded demo data (**Sharma Kirana Store**). If no API keys are configured, voice displays a friendly notice while all buttons, quick-add chips, and manual inputs remain fully operational.

#### Terminal 2: Python Voice Agent
```bash
# 1. Enter agent directory
cd agent

# 2. Sync virtual environment with uv (or standard python venv)
uv sync

# 3. Copy environment configuration and add keys
cp .env.example .env.local

# 4. Start the voice agent in development mode
uv run python src/agent.py dev
```

---

### Method 2: Docker Compose

You can build and start the entire stack using Docker:

#### 1. Start Web App (Zero API Keys Required)
```bash
docker compose up --build
```
Open [http://localhost:3000](http://localhost:3000). The web application starts without any keys and displays a friendly notice when the mic is clicked.

#### 2. Start Web App + Live Voice Agent
```bash
# Provide keys in .env
docker compose --profile voice up --build
```

---

## ☁️ Deploying the Voice Agent to LiveKit Cloud (Production)

BolBahi runs 24/7 on LiveKit Cloud so that the hosted frontend (e.g. Vercel) works without running an agent on your local machine.

### Architecture & Secret Separation
- **Vercel / Frontend**: Only requires `LIVEKIT_URL`, `LIVEKIT_API_KEY`, and `LIVEKIT_API_SECRET` to mint short-lived participant tokens via `/api/token`.
- **LiveKit Cloud Agent**: Holds the AI credentials (`GOOGLE_API_KEY`, `SARVAM_API_KEY`, `LLM_PROVIDER`, `LLM_MODEL`, `MAX_CALL_S`). These keys live strictly inside the LiveKit Cloud container and are never exposed to the browser or Vercel.

> [!IMPORTANT]
> **Avoid Worker Conflicts**: When the LiveKit Cloud agent is running, stop any local dev worker (`uv run python src/agent.py dev`) so both workers do not compete for the same room dispatches under the `bolbahi-voice-agent` name.

### 1. Initial Setup
Install the LiveKit CLI and authenticate:
```bash
brew install livekit-cli
lk cloud auth
lk project set-default "bolbahi"
```

Prepare `agent/secrets.env` (kept in `.gitignore`):
```bash
GOOGLE_API_KEY=AIzasy...
SARVAM_API_KEY=...
LLM_PROVIDER=google
LLM_MODEL=gemini-3.8-flash
MAX_CALL_S=28800
```

Deploy the agent to the `ap-south` (India) region:
```bash
cd agent
lk agent deploy --secrets-file secrets.env -y
```

### 2. Updating & Redeploying
To deploy code updates after modifying the agent:
```bash
cd agent
lk agent deploy -y
```

### 3. Rotating Secrets
To update or rotate keys without rebuilding the container:
```bash
cd agent
lk agent update-secrets --secrets-file secrets.env --overwrite
```

### 4. Monitoring & Logs
View live agent worker logs and check registration:
```bash
cd agent
lk agent status
lk agent logs --tail 50
```

---

## ⚙️ Environment Variables Reference

| Variable | Required for Live Voice | Description | Default / Example |
|---|---|---|---|
| `LIVEKIT_URL` | Yes | LiveKit Cloud WebSocket URL | `wss://your-project.livekit.cloud` |
| `LIVEKIT_API_KEY` | Yes | LiveKit Cloud API Key | `APxxxxxxxxxxxx` |
| `LIVEKIT_API_SECRET` | Yes | LiveKit Cloud API Secret | `secretxxxxxxxx` |
| `GOOGLE_API_KEY` | Yes | Google AI Studio key for Gemini | `AIzasyxxxxxxxx` |
| `GEMINI_API_KEY` | Optional | Alternative alias for GOOGLE_API_KEY | `AIzasyxxxxxxxx` |
| `LLM_PROVIDER` | No | LLM service provider (`google`, `anthropic`, `openai`) | `google` |
| `LLM_MODEL` | No | Model identifier | `gemini-3.8-flash` |
| `LLM_THINKING_LEVEL` | No | Gemini thinking level (`low`, `none`) | `low` |
| `SARVAM_API_KEY` | Yes | Sarvam AI API Key for Indian STT & TTS | `xxxxxxxx-xxxx-xxxx` |
| `TTS_PACE` | No | Speech synthesis pace multiplier | `1.15` |
| `MAX_CALL_S` | No | Maximum session duration in seconds (8h) | `28800` |
| `IDLE_PROCESSES` | No | Warm idle agent worker processes | `2` |

---

## 🗣️ Hinglish Voice Commands Cheat Sheet

Here are 10 everyday voice commands you can speak to Munim ji:

| # | What You Say | What Munim ji Does |
|---|---|---|
| 1 | *"Ramesh ji ka bill, 2 kg aata, 1 kg cheeni"* | Sets customer to Ramesh, adds 2 kg Aata and 1 kg Cheeni to open bill. |
| 2 | *"Aadha kilo toor dal aur 250 gram haldi"* | Uses fractional weights (0.5 kg and 0.25 kg) and adds both items with catalog prices. |
| 3 | *"50 rupaye ki cheeni jod do"* | Deterministically computes exact weight (1.11 kg at ₹45/kg) and adds item. |
| 4 | *"Cheeni hata do"* | Removes Cheeni from active bill and recalculates total. |
| 5 | *"Bas"* / *"Total kitna hua?"* | Reads the bill summary and total amount (*"Bill mein 2 items hain, kul 185 rupaye"*). |
| 6 | *"Cash mil gaya"* / *"Payment cash mein aaya"* | Finalizes the bill as paid via Cash, updates stock, and clears bill slip. |
| 7 | *"Udhaar likh lo"* / *"Khata mein daal do"* | Finalizes bill as Udhaar, posts balance to customer's khata ledger. |
| 8 | *"Suresh ji ne 500 rupaye jama karwaye"* | Records a payment entry in Suresh ji's khata ledger and confirms updated balance. |
| 9 | *"Ruko"* | Instantly interrupts Munim ji's current speech without closing the room. |
| 10 | *"Dobara bolo"* | Repeats the last statement spoken by Munim ji. |

---

## 🔍 Honest Limits & Disclosures

1. **Simulated WhatsApp Delivery**: WhatsApp receipt delivery is simulated in-app with realistic chat modals, message statuses, and Web Audio chimes. Production deployment would connect `src/shop/billDelivery.js` directly to the Meta WhatsApp Cloud API.
2. **On-Device Data Storage**: All product prices, customer records, open bills, and khata ledgers reside exclusively in browser IndexedDB. No customer financial records or store inventory are sent to external databases.
3. **Active Tab & Screen Wake Lock**: Microphone listening requires an open browser tab and an awake screen (managed automatically via the Screen Wake Lock API). Background listening is not supported by standard mobile web browsers.
4. **Lineage Disclosure**: BolBahi was created for the Scaler x Wispr Flow Hackathon. Its WebRTC streaming infrastructure and voice bridge reuse the real-time audio pipeline developed earlier under the DrishtiPath project repository.

---

## 🧪 Testing

```bash
# Frontend Unit & Integration Tests (15 tests)
npm test

# Production Build
npm run build

# Python Voice Agent Test Suite (725+ tests)
cd agent && uv run python -m pytest tests
```
