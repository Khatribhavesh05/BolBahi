# DrishtiPath

*Aapki aankhein, aapki awaaz, aapka saathi.*

A voice-first companion for blind and elderly people in India. Press the big button and speak in Hinglish, Hindi, English or another Indian language. Drishti reads a printed page, a medicine strip, a bill or a web page aloud, explains what it means in simple words, answers questions about it, and checks a message for scams. Screens are optional; voice is the interface.

The full plan is in [ROADMAP.md](ROADMAP.md).

## What it does today

| Task | How it stays safe |
| --- | --- |
| Read a photo, PDF, pasted text or web page aloud | Words are copied as printed; unclear photos get "please take it again", never a guess |
| Explain a bill, letter or medicine label | Only facts printed in the document; no medical, legal or financial advice |
| Answer questions about the document | Answers come only from the document; other requests are refused |
| Check a message for scams | Code finds the signs (OTP, KYC, prize, link, urgency); the model can only add to them |
| Audiobook mode | Place, speed and pause are remembered on this device; aage, peeche, dheere, tez, ruko |
| Stop | "Ruko", "band karo" or "stop" by voice, the Stop button, or Escape |

Nothing is paid or sent, no phone app is controlled, and no OTP, PIN, password or account number is read out or accepted.

## Privacy

- Photos, PDFs and voice go to the AI and speech providers only to be processed.
- The words of a document are not stored or logged, unless you press Save. A saved document stays only in this phone's browser, and you can remove it at any time from the Saved page. Reading positions are kept on the device, identified by a short fingerprint of the text.

## Run it locally

The site opens with no keys, but live voice needs keys (see below). Pressing Start without them says "key not set".

```bash
npm install
npm run dev          # website at http://localhost:5173
```

## Live voice (your own keys)

1. Copy `.env.example` to `.env.local` and fill in the LiveKit, Sarvam and Anthropic keys.
2. Run the voice agent in a second terminal:

```bash
cd agent && uv sync && uv run python src/agent.py download-files   # first time
uv run python src/agent.py dev
```

Or run everything in Docker: `docker compose --profile voice up --build`.

Run only one agent per LiveKit project at a time. Every LiveKit command names the project: `--project drishtipath`.

## How it is built

| Part | Technology |
| --- | --- |
| Website | React, Vite, Tailwind (`src/`) |
| API functions | Node (`api/`): LiveKit token, document reading (`read-document.js`) |
| Voice agent | Python, LiveKit Agents, Sarvam speech (`agent/`) |
| Language and vision | Claude |
| Deployment | Vercel (website), LiveKit Cloud (agent) |

Design notes: [docs/SYSTEM_DESIGN.md](docs/SYSTEM_DESIGN.md) · prompt: [docs/DRISHTI_PROMPT.md](docs/DRISHTI_PROMPT.md) · status: [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).

## Tests

```bash
npm test                    # website and API functions
cd agent && uv run pytest   # voice agent
```

## Known limits

- A short spoken "ruko" is sometimes misheard; "band karo", "stop" or the Stop button always work.
- Voice and camera need `localhost` or HTTPS.
- Voice works only during a call. Drishti is not a background wake-word listener.
- Only one document is held at a time.
- Screen text is in Hinglish, Hindi and English; other languages speak but the buttons stay in English.
