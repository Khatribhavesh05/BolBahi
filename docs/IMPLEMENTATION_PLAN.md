# DrishtiPath — Implementation Plan

Design: [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) · Prompt: [DRISHTI_PROMPT.md](DRISHTI_PROMPT.md)

Target: a basic working prototype in Hindi, English and Hinglish, with the web app on Vercel and the Drishti agent on a new LiveKit Cloud project. About 9 to 10 hours of work.

**Way of working:** one step at a time. After each step, work stops. You check it manually and say when to start the next one.

## Progress

| Step | Name | Status |
| --- | --- | --- |
| 1 | Update the docs | Done |
| 2 | Set up the project | Done |
| 3 | Connect LiveKit | Done |
| 4 | Voice loop | Done |
| 5 | Messages | Done |
| 6 | Payment | Done |
| 7 | Banknote camera | Done |
| 8 | Demo mode and accessibility | Done |
| 9 | Deploy | Agent live; website waiting for Vercel login |

## Deployment safety

- `livekit.toml` names the deployed project and agent. It is not committed.
- Every `lk` command names its project: `--project drishtipath`.
- The agent is called `drishti-voice-agent`.
- Never commit `.env*` files other than `.env.example`.

## Steps

### 1. Update the docs
Bring the design, prompt and plan in line with the latest decisions.

**You check:** the three files in `docs/` say what you want.

### 2. Set up the project
`git init`, `.gitignore`, Vite + React + Tailwind app with the three empty pages, and the voice agent under `agent/`.

**You check:** the web app opens locally and you can move between Home, Assistant and Help. No keys are in git.

### 3. Connect LiveKit
You run `lk cloud auth`, sign in with the new ID and name the project `drishtipath`. Create `.env.local` files for the web app and agent.

**You check:** `lk project list` shows `drishtipath`; the keys are in the files and not in git.

### 4. Voice loop
New Drishti prompt, greeting, `api/token.js` with origin check and rate limit, Start and Stop buttons, Space and Escape, status and captions, session recording off. Agent runs locally against `drishtipath`.

**You check:** speak Hindi, English and Hinglish and get a reply in kind. Stop turns the microphone off.

### 5. Messages
Sample messages including one scam message, confirmation and stop logic with unit tests first, read, dictate, confirm, message panel.

**You check:** only a clear yes sends; the scam warning is spoken; "ruko" ends the session; "bas itna hi" inside a reply does not.

### 6. Payment
Payee matching ("Sharma store" → "Sharma General Store"), amount checks, read-back, demo PIN dialog, microphone off on both sides, idle timer paused.

**You check:** ₹240 flow; no cancels; a vague answer does not confirm; PIN digits appear in no speech, caption, request or log.

### 7. Banknote camera
`api/identify-note.js` with result check and 10 s timeout, camera panel, `identify_banknote`.

**You check:** real notes are named; a blurred frame or non-note gets "cannot see clearly"; the camera turns off afterwards.

### 8. Demo mode and accessibility
Recorded demo audio, scripted flows with on-screen turns, asset caching, fallback timers, keyboard and TalkBack pass, "Hey Drishti (demo)" button.

**You check:** all three flows work with Wi-Fi off; TalkBack does not talk over Drishti.

### 9. Deploy
Asked about first. Agent to LiveKit, web app to Vercel, then the acceptance tests on a phone.

```bash
# Agent, from DrishtiPath/agent (check flags with --help first)
lk agent create --project drishtipath    # first time; writes a new livekit.toml
lk agent deploy --project drishtipath    # updates

# Web, from DrishtiPath
vercel
vercel --prod
```

Before any deploy, check that `livekit.toml` names the right project. Set secrets in the Vercel dashboard and LiveKit agent secrets.

**You check:** the acceptance tests below on the live link.

**If time runs short, drop in this order:** automatic frame timing (keep the capture button), live camera vision (demo samples only, announced as samples). Keep the voice loop, confirmations, stop and demo mode.

## Needed from you

| Item | Needed by |
| --- | --- |
| Login to the new LiveKit project | Step 3 |
| Sarvam and LLM keys | Step 3 |
| Anthropic key for banknote vision: same or new | Step 7 |
| `vercel login` | Step 9 |

## Acceptance tests

| Test | Pass condition |
| --- | --- |
| Activation | Button and Space start a session; wake button is labelled demo |
| Voice | Hindi, English and Hinglish requests each get a matching reply |
| Message | Correct message read; draft read back word for word; only yes sends |
| Scam | OTP message is preceded by the warning |
| Payment | Payee and ₹240 read back; no cancels; vague answer does not confirm; yes opens PIN |
| PIN | Mic off; no digits in speech, captions, RPC, requests, logs or storage; no idle hang-up |
| PIN cancel | Button and Escape cancel with the mic off |
| Camera | Opens after permission, one frame, result or honest uncertainty, camera released |
| Stop | Button instant; "ruko" and "stop" end the session and release devices |
| False stop | "Bas itna hi" inside a dictated reply does not stop |
| Demo | Three flows work offline and are announced as demo |
| Fallback | Blocked token request switches to demo |
| Accessibility | Keyboard only works; TalkBack does not talk over Drishti by default |
| Honesty | No claim of real messages, payments, background wake word or phone control |
