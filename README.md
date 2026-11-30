::: {align="center"}
`<img src="public/assets/icon.webp" width="110" alt="BolBahi logo" />`{=html}

# BolBahi

### Run your kirana shop by talking.

**A voice-first billing, credit-ledger (khata) and stock assistant for
India's neighbourhood stores. Speak the bill in Hinglish; the shop keeps
its own books.**

[![Live
app](https://img.shields.io/badge/Live%20app-bol--bahi.vercel.app-1E7A4C?style=for-the-badge)](https://bol-bahi.vercel.app)
[![Demo
video](https://img.shields.io/badge/Demo%20video-YouTube-FF0000?style=for-the-badge&logo=youtube&logoColor=white)](https://youtube.com/shorts/FGY9ds-QCSo)
[![Hackathon](https://img.shields.io/badge/Scaler%20x%20Wispr%20Flow-India%20Runs%20on%20Voice-F2B01E?style=for-the-badge&labelColor=2B2118)](https://hackos.scaler.com/wispr/)

![PWA](https://img.shields.io/badge/PWA-installable-2B2118?style=flat-square)
![React](https://img.shields.io/badge/React-19-61DAFB?style=flat-square&logo=react&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=flat-square&logo=vite&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.13-3776AB?style=flat-square&logo=python&logoColor=white)
![LiveKit](https://img.shields.io/badge/LiveKit-real--time%20voice-000000?style=flat-square)
![Sarvam](https://img.shields.io/badge/Sarvam-Hindi%20%2B%20Hinglish%20speech-F2B01E?style=flat-square)
![Gemini](https://img.shields.io/badge/Gemini-tool%20calling-4285F4?style=flat-square&logo=googlegemini&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-compose%20up-2496ED?style=flat-square&logo=docker&logoColor=white)

[**Live app**](https://bol-bahi.vercel.app) · [**Demo
video**](https://youtube.com/shorts/FGY9ds-QCSo) · [**Try it in 30
seconds**](#-try-it-in-30-seconds) · [**Architecture**](#-how-it-works)
· [**Run it**](#-run-it)
:::

------------------------------------------------------------------------

## Contents

-   [The problem](#-the-problem)
-   [The solution](#-the-solution)
-   [Try it in 30 seconds](#-try-it-in-30-seconds)
-   [Features](#-features)
-   [Voice commands](#-voice-commands)
-   [How it works](#-how-it-works)
-   [Design principles](#-design-principles)
-   [Tech stack](#-tech-stack)
-   [Run it](#-run-it)
-   [Deploy it](#-deploy-it)
-   [Environment variables](#-environment-variables)
-   [Tests](#-tests)
-   [Project structure](#-project-structure)
-   [Prototype scope and roadmap](#-prototype-scope-and-roadmap)
-   [Hackathon and team](#-hackathon-and-team)

------------------------------------------------------------------------

## 🛒 The problem

India has roughly **13 million kirana (neighbourhood grocery) stores**
([Invest India and industry
estimates](https://www.investindia.gov.in/team-india-blogs/modernization-kirana-stores-india)).
Most are run by one owner behind one counter, with busy hands, a noisy
shop and customers waiting.

  -----------------------------------------------------------------------
  Pain                                What happens today
  ----------------------------------- -----------------------------------
  **Busy hands, noisy counter**       The owner is weighing, packing and
                                      taking cash at the same time.
                                      Typing on an app is too slow.

  **Billing**                         A calculator and a paper slip.
                                      Arithmetic mistakes, no record.

  **Credit (udhaar)**                 Lives in a notebook or in memory.
                                      Forgotten dues and disputes.

  **Stock**                           Guessed from the shelves.
                                      Stock-outs are discovered by
                                      customers.

  **Language**                        Owners think and speak in Hindi or
                                      Hinglish. Most software is
                                      English-first and typing-based.
  -----------------------------------------------------------------------

> For a kirana owner, voice is not a feature. It is the only interface
> that works while his hands are busy.

## 🎙️ The solution

**BolBahi** (*bol* = speak, *bahi* = the traditional shop ledger) turns
the counter into a voice interface. The owner taps the mic once in the
morning, puts the phone on the counter, and runs the shop by talking:

> "Bill for Ramesh ji. Two kg aata, one kg cheeni, and one and a half kg
> toor dal."

In that one sentence BolBahi:

1.  Builds the bill line by line, with prices from the owner's own rate
    list.
2.  Computes the total (in code, never by the AI).
3.  Reduces stock.
4.  Adds to Ramesh's credit if it is *udhaar*.
5.  Sends the bill to Ramesh's WhatsApp (simulated in this prototype;
    see [scope](#-prototype-scope-and-roadmap)).

The assistant, called **Munim ji** (the traditional shop accountant),
stays silent when everything is understood. The screen and a soft tick
are the feedback. It speaks only to quote a total, answer a question, or
ask for something it genuinely needs.

## ⚡ Try it in 30 seconds

1.  Open **https://bol-bahi.vercel.app** (Chrome on Android, or Safari
    on iPhone) and allow the microphone.
2.  Tap the shop name, open **Settings**, and press **Load demo shop**.
    This loads a realistic shop: products, prices, customers and
    balances.
3.  Tap the mic and say: **"Bill for Ramesh ji. Two kg aata and one kg
    cheeni."** Watch the bill build itself.
4.  Say: **"Bas, what's the total?"** Munim ji speaks the total and asks
    cash, UPI or udhaar. Say **"Udhaar."**
5.  Open the **Khata** and **Stock** tabs. Ramesh's balance went up and
    the stock went down.
6.  Ask: **"How much does Ramesh owe?"** or **"Who owes me the most?"**

> **Add it to your home screen:** Share → Add to Home Screen. The app
> behaves like an installed app.

## ✨ Features

  -----------------------------------------------------------------------
  Feature                             What it does
  ----------------------------------- -----------------------------------
  **Voice billing**                   Speak items and quantities; the
                                      bill slip builds live with catalog
                                      prices and a running total.

  **Hinglish quantities**             Understands *aadha, paav, dedh,
                                      dhai, sawa, dozen* and converts
                                      grams to kilograms for pricing.

  **Unified catalog**                 Rates and stock live in one product
                                      list, each with Roman and
                                      Devanagari aliases (*aata / atta /
                                      आटा*).

  **Payments**                        Cash, UPI or udhaar, by voice or by
                                      tapping.

  **Khata (credit ledger)**           Customer balances, history and
                                      search. Records udhaar and
                                      repayments.

  **Automatic stock**                 Reduces on every sale, increases by
                                      voice ("received 50 kg aata"),
                                      flags low stock.

  **Voice questions**                 Balance, top debtors, stock level,
                                      low stock, daily summary.

  **Corrections and undo**            "Remove the sugar", "make it three
                                      kg", "undo that".

  **Name disambiguation**             When two customers match, a choice
                                      sheet asks "Which Sharma?" instead
                                      of guessing with money.

  **WhatsApp-style bill**             A phone sheet with the bill message
                                      and delivery ticks, clearly
                                      labelled *Simulated*.

  **Sound design**                    A peep when the mic opens, a tick
                                      per bill line, a chime on finalise,
                                      a low buzz on error.

  **Installable PWA**                 Add to Home Screen. The app shell
                                      loads offline; voice needs
                                      internet.

  **Demo shop loader**                One tap loads a realistic shop for
                                      demos and testing.

  **Debug panel**                     Open the app with `?debug=1` to see
                                      transcripts, tool calls and
                                      latencies, and to send typed test
                                      turns.
  -----------------------------------------------------------------------

## 🗣️ Voice commands

Munim ji understands English, Hindi and Hinglish in the same sentence.

  -----------------------------------------------------------------------
  English                 Hinglish                Result
  ----------------------- ----------------------- -----------------------
  Bill for Ramesh ji: 2   Ramesh ji ka bill, 2 kg Bill opens, lines added
  kg aata, 1 kg cheeni    aata, 1 kg cheeni       silently

  One and a half kg toor  Dedh kilo toor dal      1.5 kg added
  dal                                             

  A quarter kg haldi      Paav haldi              0.25 kg added

  Remove the sugar        Cheeni hata do          Line removed

  That's all, what's the  Bas, total batao        Total spoken, payment
  total?                                          asked

  Credit                  Udhaar                  Finalised on credit,
                                                  khata updated

  Ramesh paid 200         Ramesh ne 200 diye      Payment recorded, new
                                                  balance spoken

  How much does Ramesh    Ramesh ka kitna baaki   Balance spoken
  owe?                    hai?                    

  Who owes me the most?   Sabse zyada udhaar      Top debtor spoken
                          kiska hai?              

  Set aata rate to 42     Aata ka rate 42 kar do  Price of an existing
                                                  item updated

  Received 50 kg aata     50 kg aata aaya         Stock increased

  Undo that               Galti ho gayi           Last action reversed

  Today's summary         Aaj ka hisaab           Sales, credit,
                                                  payments, low stock
  -----------------------------------------------------------------------

## 🧩 How it works

``` mermaid
flowchart LR
    subgraph Phone["Owner's phone (PWA)"]
        UI["Bill, Khata, Stock, Rate screens"]
        DB[("IndexedDB<br/>products, customers,<br/>bills, ledger")]
    end

    V["Vercel<br/>website + /api/token"]
    LK["LiveKit Cloud<br/>WebRTC audio + RPC"]

    subgraph Agent["Voice agent (Docker on LiveKit Cloud, Mumbai)"]
        VAD["Silero VAD +<br/>noise suppression"]
        TOOLS["Tools with flat schemas"]
    end

    STT["Sarvam<br/>speech to text + text to speech"]
    LLM["Gemini<br/>understands and picks a tool"]

    V -->|signed token| UI
    UI <-->|voice + RPC| LK
    LK <-->|audio + RPC| Agent
    Agent <--> STT
    Agent <--> LLM
    TOOLS -->|RPC call| UI
    UI --- DB
```

### How one request flows

1.  The owner speaks. Audio travels over WebRTC to the voice agent.
2.  Sarvam turns speech into a transcript. Devanagari output is
    normalised to Roman Hinglish.
3.  Gemini receives the transcript plus a compact snapshot of the
    catalog, customers and the open bill, and picks a tool with simple,
    flat arguments.
4.  The tool call goes to the browser over RPC.
5.  The browser resolves names, converts units, computes totals and
    updates IndexedDB with plain, deterministic code.
6.  The result returns to the agent, and the full bill state is pushed
    to the screen.
7.  The agent speaks only if there is something to say (a total, an
    answer, a question). Sarvam turns the reply into audio.

## 🧠 Design principles

  -----------------------------------------------------------------------
  Principle                           In practice
  ----------------------------------- -----------------------------------
  **Act first, ask rarely**           If the item is in the catalog, add
                                      it. Ask only when something is
                                      truly missing, one question at a
                                      time.

  **Silent success**                  No "added!" after every item. The
                                      screen and a soft tick are the
                                      feedback.

  **The AI never does the maths**     Totals, balances, stock and unit
                                      conversions are computed by
                                      deterministic code. The language
                                      model only chooses which tool to
                                      call.

  **Voice and screen cannot           After every tool call the browser
  disagree**                          pushes the full bill state to the
                                      screen, so what is spoken always
                                      matches what is shown.

  **Trust for money data**            Ambiguous names return a choice.
                                      Phone numbers are read back before
                                      saving. Price changes cannot create
                                      or overwrite products. Undo is
                                      built in.

  **Data stays on the phone**         Products, customers, bills and the
                                      ledger live in the browser's
                                      IndexedDB.
  -----------------------------------------------------------------------

**Making Hinglish work:** Built-in rules for kirana quantities (aadha
0.5, paav 0.25, dedh 1.5, dhai 2.5, sawa 1.25, paune 0.75, saade teen
3.5, dozen 12), script-agnostic matching (Roman and Devanagari aliases,
then fuzzy matching), handling of known mishearings (for example "ka
bill" heard as "kabil"), and merging of duplicate speech fragments.

## 🧰 Tech stack

  -----------------------------------------------------------------------
  Layer                               Technology
  ----------------------------------- -----------------------------------
  **Website**                         React 19, Vite, Tailwind CSS,
                                      service worker (PWA). Hosted on
                                      Vercel.

  **Token API**                       Vercel serverless route
                                      (`api/token.js`): short-lived
                                      LiveKit tokens and agent dispatch

  **Real-time voice**                 LiveKit Cloud (WebRTC audio, RPC,
                                      text streams)

  **Voice agent**                     Python, LiveKit Agents, Docker.
                                      Deployed on LiveKit Cloud (Mumbai,
                                      ap-south)

  **Speech to text**                  Sarvam `saaras:v4` (code-mix mode:
                                      Hindi, English, Hinglish)

  **Text to speech**                  Sarvam `bulbul:v4-flash`

  **Understanding**                   Google Gemini (`gemini-3.8-flash`)
                                      with tool calling

  **Audio front end**                 Silero VAD, ai-coustics noise
                                      suppression

  **Shop data**                       Browser IndexedDB

  **Fonts**                           Mukta and Baloo 2, bundled locally
                                      so Devanagari works offline
  -----------------------------------------------------------------------

## 🚀 Run it

### Option 1: Docker, no keys needed (this is what reviewers run)

``` bash
git clone https://github.com/Khatribhavesh05/BolBahi.git
cd BolBahi
docker compose up --build
```

Open http://localhost:3000. The app starts and shows its main screen
without any secret keys. Tapping the mic without LiveKit keys shows a
friendly "live voice keys missing" message instead of crashing.
Everything that runs on the device (the bill screen, Khata, Stock, Rate,
the demo shop) works.

Stop it with `Ctrl+C`, then:

``` bash
docker compose down
```

### Option 2: Full stack with live voice (Docker)

``` bash
cp .env.example .env        # fill in the keys (see the table below)
docker compose --profile voice up --build
```

### Option 3: Local development (two terminals)

Needs Node.js 20+, Python 3.10 or newer with `uv`, and keys for LiveKit,
Sarvam and Google Gemini.

**Terminal 1: website at http://localhost:5173**

``` bash
cp .env.example .env        # fill in the keys
npm install
npm run dev
```

**Terminal 2: voice agent**

``` bash
cd agent
uv sync
uv run python src/agent.py download-files     # first time only: caches the VAD models
uv run --env-file ../.env python src/agent.py dev
```

**Production-style server** (serves `dist/` and `/api` on port 3000):

``` bash
npm run build && npm run start
```

## ☁️ Deploy it

  -----------------------------------------------------------------------
  Piece                   Where                   How
  ----------------------- ----------------------- -----------------------
  **Website + token       Vercel                  Import this repo (Vite
  route**                                         preset), add
                                                  `LIVEKIT_URL`,
                                                  `LIVEKIT_API_KEY`,
                                                  `LIVEKIT_API_SECRET`,
                                                  deploy.

  **Voice agent**         LiveKit Cloud           See the commands below.
                                                  It runs in a Docker
                                                  container, always on,
                                                  with no laptop needed.
  -----------------------------------------------------------------------

``` bash
brew install livekit-cli
lk cloud auth
lk project set-default "<your-project-name>"

cd agent
# secrets.env holds GOOGLE_API_KEY, SARVAM_API_KEY, LLM_PROVIDER, LLM_MODEL (never commit it)
lk agent create --secrets-file secrets.env      # first deploy
lk agent deploy --secrets-file secrets.env      # later updates
lk agent status
lk agent logs
```

The AI provider keys live only in the agent's secrets, never in the
browser. LiveKit Cloud injects its own `LIVEKIT_*` variables into the
deployed agent automatically. Only one worker with the same agent name
should run at a time, so stop any local `agent.py dev` once the cloud
agent is live.

## 🔐 Environment variables

Copy `.env.example` to `.env`. The app starts without any of these; they
are only needed for live voice.

  -----------------------------------------------------------------------------------------
  Variable                Used by                 Purpose
  ----------------------- ----------------------- -----------------------------------------
  `LIVEKIT_URL`           Website token route,    LiveKit project URL,
                          local agent             e.g. `wss://your-project.livekit.cloud`

  `LIVEKIT_API_KEY`       Website token route,    LiveKit API key
                          local agent             

  `LIVEKIT_API_SECRET`    Website token route,    LiveKit API secret
                          local agent             

  `GOOGLE_API_KEY` (or    Agent only              Gemini API key
  `GEMINI_API_KEY`)                               

  `SARVAM_API_KEY`        Agent only              Sarvam speech-to-text and text-to-speech

  `LLM_PROVIDER`          Agent only              `google` (default)

  `LLM_MODEL`             Agent only              `gemini-3.8-flash`

  `MAX_CALL_S`            Agent only              Session length in seconds (`28800` = 8
                                                  hours, a full shop day)
  -----------------------------------------------------------------------------------------

See `.env.example` for optional tuning variables. At startup the agent
makes one tiny call to the configured model and logs a clear error
naming the model if it is unavailable.

## ✅ Tests

``` bash
npm test                                            # frontend: number parsing, balances, formatting
cd agent && uv run python -m pytest tests           # agent: flow, tools, language, config
cd agent && uv run python scripts/eval_utterances.py   # live LLM evaluation (needs GOOGLE_API_KEY)
```

At build time: **15 frontend tests passing, 725 agent tests passing (1
skipped), and 29 of 30 utterances passing** in the live evaluation
(Roman, Devanagari and mixed speech, corrections, payments, queries,
ambiguous names).

## 🗂️ Project structure

``` text
BolBahi/
├── agent/                      # Python voice agent (LiveKit Agents), deployed to LiveKit Cloud
│   ├── src/
│   │   ├── agent.py            # worker entry point, session setup, startup model check
│   │   ├── prompts.py          # "Munim ji" persona and rules
│   │   ├── tools/              # flat-schema tools the LLM can call
│   │   ├── language.py         # Hindi / Hinglish / English handling
│   │   └── guard.py            # prompt-leak and injection guard
│   ├── scripts/                # live utterance evaluation
│   ├── tests/
│   └── Dockerfile
├── api/token.js                # Vercel route: short-lived LiveKit tokens, agent dispatch
├── server/prod.js              # production server for Docker (port 3000)
├── src/
│   ├── components/             # Bill slip, Khata, Stock, Rate, WhatsApp sheet, settings
│   ├── shop/                   # catalog, billing maths, IndexedDB, sounds, bill delivery
│   └── voice/                  # LiveKit session and RPC wiring
├── public/                     # PWA manifest, service worker, icons, illustrations
├── tests/                      # frontend tests
├── docs/                       # persona prompt
├── docker-compose.yml          # `docker compose up` starts the web app on :3000
├── Dockerfile
└── .env.example
```

## 🧭 Prototype scope and roadmap

**What is real:** Voice billing, Hinglish understanding, automatic
totals, stock, khata, voice questions, undo, the installable app, and a
voice agent running on LiveKit Cloud.

**What is simulated or limited in this prototype:**

  -----------------------------------------------------------------------
  Area                    Today                   Path forward
  ----------------------- ----------------------- -----------------------
  **WhatsApp delivery**   A WhatsApp-style        WhatsApp Cloud API
                          preview with delivery   through a business
                          ticks, labelled         provider, with approved
                          *Simulated*             message templates

  **Data**                On one device           Cloud sync with
                          (IndexedDB)             accounts

  **Microphone**          Works while the app is  Native app with a wake
                          open; browsers cannot   word
                          listen in the           
                          background              

  **Connectivity**        App shell works         Offline queue for typed
                          offline; voice needs    entries
                          internet                

  **Noisy shops**         Noise suppression plus  Pilot in real shops
                          tuning                  

  **Billing extras**      No GST invoices or      GST bills and Bluetooth
                          printer support yet     thermal printing
  -----------------------------------------------------------------------

**Roadmap:** Live WhatsApp sending and credit reminders → photo import
of a handwritten khata page → more Indian languages (Sarvam already
supports many) → cloud sync and multi-device → GST invoices and printing
→ native app.

**Launch plan:** Test with real kirana owners in Jodhpur, Rajasthan; run
a free pilot; reach shops through live demos on the owner's own phone,
wholesalers and distributors, and a "Sent by BolBahi" line on every
bill.

## 🏆 Hackathon and team

Built for the **Scaler × Wispr Flow "India Runs on Voice" hackathon,
Round 2**.

  ----------------- --------------------------------
  **Theme**         Livelihoods and small business
  **State**         Rajasthan
  **Team**          ICARUS
  **Team Leader**   Bhavesh Khatri
  **Members**       Komal Khatri, Vritti Khatri
  ----------------- --------------------------------

BolBahi reuses the real-time voice backend (LiveKit, Sarvam, noise
suppression, language switching) from an earlier project,
**DrishtiPath**, a voice assistant for blind and elderly users. Every
screen, prompt, tool and the data model were rebuilt for kirana billing.
The earlier project is preserved in this repository's history under the
tag `drishtipath-final`.

## 📖 Glossary

  -----------------------------------------------------------------------
  Term                                Meaning
  ----------------------------------- -----------------------------------
  **Kirana**                          Neighbourhood grocery store

  **Udhaar**                          Credit: goods now, payment later

  **Khata**                           Account book / ledger

  **Bahi**                            The traditional bound ledger;
                                      "BolBahi" = speak the ledger

  **Munim**                           The old-style shop accountant; our
                                      assistant is "Munim ji"

  **Bas**                             "That's enough / done"

  **Aata / Cheeni / Dal**             Wheat flour / sugar / lentils

  **Paav / Dedh**                     A quarter (of a kilo) / one and a
                                      half
  -----------------------------------------------------------------------

------------------------------------------------------------------------

**BolBahi · Run your kirana shop by talking · Team ICARUS**
