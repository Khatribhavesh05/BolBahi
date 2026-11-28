# DrishtiPath

*Your voice. Your phone. Your independence.*

A voice-first assistant demo for blind and low-vision people in India, in Hindi, English and Hinglish.
Say what you need; Drishti reads your messages, takes a reply, walks you through a practice UPI
payment, or tells you which rupee note you are holding.

This is a prototype: the messages are samples, no money moves, and no bank or UPI app is connected.

## Start it

```bash
docker compose up
```

Open **http://localhost:3000**. The app starts and shows its main screen with no keys and no `.env` file.
Voice needs keys: without them, pressing Start shows "key not set".

## Live voice (your own keys)

1. Copy `.env.example` to `.env` and fill in LiveKit, Sarvam and Anthropic keys.
2. `docker compose --profile voice up --build`

This starts the website and the voice agent. Run only one agent per LiveKit project at a time.

## What it does

| Task | How it stays safe |
| --- | --- |
| Read and reply to a message | Reply is read back; sent only after a clear yes. Scam messages get a warning |
| Practice payment | Payee and amount read back; the PIN is typed with the mic off and never leaves the browser |
| Banknote check | One picture; says "cannot see clearly" instead of guessing; never judges if a note is genuine |
| Stop | "Ruko", "band karo" or "stop" by voice, the Stop button, or Escape |

Code, not the language model, decides what is sent or paid.

## Local development

For local development, keys can go in `.env.local` (website) and `agent/.env.local` (agent):

```bash
cd agent && uv sync && uv run python src/agent.py download-files   # first time
uv run python src/agent.py dev                                      # terminal 1
npm run dev                                                         # terminal 2, in the project folder
```

## How it is built

| Part | Technology |
| --- | --- |
| Website | React, Vite, Tailwind (`src/`) |
| API functions | Node (`api/`): LiveKit token and banknote check |
| Voice agent | Python, LiveKit Agents, Sarvam speech (`agent/`) |
| Language and vision | Claude |
| Deployment | Vercel (website), LiveKit Cloud (agent), Docker for local runs |

Design and plan: [docs/](docs/).

## Tests

```bash
cd agent && uv run pytest
```

## Known limits

- A short spoken "ruko" is sometimes misheard; "band karo", "stop" or the Stop button work.
- Voice and camera need `localhost` or HTTPS.
- No background wake word; the "Hey Drishti" button simulates it.
