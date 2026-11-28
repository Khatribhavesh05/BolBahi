# DrishtiPath Roadmap

**Aapki aankhein, aapki awaaz, aapka saathi.**

A voice-first web companion for blind and elderly people in India that sees, reads, explains, remembers and keeps company, by talking.

Status as of 28 November 2026. Effort figures are rough estimates in working days for one developer.

Approach: build on the existing code, with no rewrite. Decided: no fixed demo date, start with stabilising and the new UI, and reminders ring only while the app is open.

## 1. Where we are today

Status comes from reading the code. Automated tests pass (13 web, 918 agent). Nothing here has yet been checked on a real phone for this roadmap.

Key: ✅ built · 🟡 partly built · ⬜ not started

| Pillar | Feature | Status | What is missing | Phase |
| --- | --- | --- | --- | --- |
| Dekhe | Read printed paper | ✅ | Opens the phone's camera app, so it needs a tap | 1 |
| Dekhe | Medicine strip: name, expiry, dosage | ✅ | Real-strip testing, expired-date warning | 2 |
| Dekhe | Screens and signboards | 🟡 | Photo text is read; no mode tuned for ATM, bus or shop boards | 2 |
| Dekhe | Currency notes and counting | ⬜ | Rebuild using the earlier note-check code in git history, then add counting | 2 |
| Dekhe | Describe surroundings or an object | ⬜ | | 5 |
| Dekhe | Find things while panning | ⬜ | | 5 |
| Dekhe | Live framing guidance | ⬜ | Needs the in-page camera | 5 |
| Samjhaye | Explain letters and bills simply | 🟡 | Mostly built; fixed three-part structure and answer cards missing | 2 |
| Samjhaye | Questions about a document | ✅ | | |
| Samjhaye | Scam check (text or screenshot) | ✅ | Test set of real scam messages | 2 |
| Samjhaye | Translate to the user's language | 🟡 | Used when speaking; no "translate this" command, native-speaker checks pending | 2 |
| Samjhaye | Fill forms by voice | ⬜ | | 4 |
| Sunaye | Audiobook: text, PDF, link | ✅ | Limits: 3 MB, 100 PDF pages, 60,000 characters | 2 |
| Sunaye | Aage, peeche, dheere, tez | ✅ | | |
| Sunaye | "Wahi dobara sunao" | ⬜ | | 1 |
| Sunaye | Remember the reading place | 🟡 | Place is saved, but the document must be given again | 1 |
| Sunaye | Daily news | ⬜ | Needs a source we may use | 4 |
| Sunaye | Religious texts, bhajans, kids' stories | ⬜ | Needs verified, licensed content | 4 |
| Yaad Rakhe | Reminders, voice notes, routine | ⬜ | | 3 |
| Yaad Rakhe | Contacts and saved documents | ⬜ | | 1 and 3 |
| Saath De | Emergency "Madad chahiye" | ⬜ | | 1 |
| Saath De | Morning brief | ⬜ | | 3 |
| Saath De | Tech help, memory games, companion | ⬜ | | 4 and 5 |
| Platform | 12 spoken languages | 🟡 | Yes/no and reading commands are Hindi and English only; screen text is in 3 (Help page and errors in English); each voice needs testing | 2 and 4 |
| Platform | One big talk button, stop, high contrast | ✅ | Visual refresh | 1 |
| Platform | Wake word | 🟡 | Simulated by a button | see 4 |
| Platform | Installable PWA | ⬜ | | 1 |

## 2. Rich UI plan

Rich means clear, warm and alive, and never harder to use without sight.

### Home screen

```
┌──────────────────────────────┐
│ DrishtiPath       भाषा   ◐   │
│ Namaste, Sharma ji           │
│ Shanivaar, 28 Nov · 2 yaad   │
│                              │
│          ╭────────╮          │
│          │  BOLO  │          │
│          ╰────────╯          │
│   "Kaagaz padho" boliye      │
│                              │
│ ┌───────────┐ ┌───────────┐  │
│ │ 👁 Dekho   │ │ 💡 Samjho │  │
│ └───────────┘ └───────────┘  │
│ ┌───────────┐ ┌───────────┐  │
│ │ 🔊 Suno    │ │ 🔔 Yaad   │  │
│ └───────────┘ └───────────┘  │
│ ┌──────────────────────────┐ │
│ │ 🤝 Saath · Madad chahiye │ │
│ └──────────────────────────┘ │
│ [         RUKO / STOP      ] │
└──────────────────────────────┘
```

### Screens

| Screen | Contents |
| --- | --- |
| Home | Talk button and a tile for each working pillar; name and reminders appear once built |
| Dekho | Full-screen camera, spoken guidance, result card |
| Samjho | Three answer cards: kisne bheja, kya likha hai, kya karna hai aur kab tak |
| Suno | Library with covers, large player, progress, speed |
| Yaad | Today's timeline, medicines, notes, saved documents |
| Saath | Emergency contacts, morning brief, games, tech help |
| Family setup | Guided steps: language, name, contacts, medicines |

### Design system

- Keep the indigo and marigold palette and the light, dark and high-contrast themes. Give each pillar its own accent, icon and spoken name, so colour is never the only signal.
- Large type, touch targets of at least 64 px, one main action per screen.
- Motion for listening, thinking and speaking, with sound and vibration cues too. Respect reduced motion.
- Every screen announces itself and has a voice command. TalkBack must not talk over Drishti.
- Final icons replace the emoji in the sketch.

## 3. Phases

### Phase 0: Stabilise (1–2 days)

- Commit the current work.
- Update the README and `docs/`.
- Deploy, and test the existing flows on a low-cost Android phone.

**Done when:** a photo of a bill is read, explained and questioned on the live link.

### Phase 1: New UI and foundations (8–10 days)

1. Home screen, pillar tiles, design system.
2. One command router, so each new feature adds its voice commands in one place.
3. "Wahi dobara sunao".
4. In-page camera, so "photo lo" works by voice during a call.
5. Saved documents on the device, opt-in.
6. Emergency "Madad chahiye" with large call buttons, and minimal contact setup.
7. Installable PWA. Voice still needs the internet.

**Done when:** every screen can be reached by voice during a call, and passes a TalkBack check on the test phone.

### Phase 2: Strong core (8–11 days)

- Structured explanation for bills and letters, including the deadline.
- Medicine reader: expired warning, "confirm with your doctor".
- Currency: one note, then several notes spread flat, with the total. Never judges whether a note is genuine.
- Signboard and screen mode; "describe this" from one photo.
- "Isko Hindi mein batao" translation command; yes/no and reading commands in more languages.
- Audiobook library and longer books.
- Accuracy test set: 50 or more real bills, letters, strips, notes and scam messages.

**Done when:** accuracy on the test set is measured and written down for each language demonstrated.

### Phase 3: Yaad Rakhe and family (7–9 days)

- Reminders, voice notes, daily routine. Stored on the device.
- Contacts and saved documents on request.
- Family setup on the same phone, with export and import. No accounts.
- Morning brief: date, day, weather for a saved city, reminders.

**Done when:** a reminder set by voice sounds while the app is open, and the screen states that a closed app will not remind.

### Phase 4: Content, forms and languages (9–12 days)

- Daily news in simple language, with the source named.
- Kids' stories and religious texts from verified sources.
- Voice form filling: one question at a time, read back at the end. Sensitive fields stay blank.
- Tech help for common phone tasks.
- Screen text in all 12 languages; offline view of saved items.

**Done when:** each content source has a written permission or licence.

### Phase 5: Live vision and companion (12–18 days)

- Live framing guidance.
- Find things while panning.
- Companion conversation with a clear AI disclosure and a path to family or emergency help when someone sounds distressed.
- Memory games.

**Done when:** delay and cost per minute are measured, and users are told this is not a walking or navigation aid.

**Total:** about 45–62 working days.

## 4. Web limits and rules to settle

| Topic | Fact | Proposed approach |
| --- | --- | --- |
| Reminders | A web app cannot be relied on to ring once closed without a push server | Ring only while open, and say so on screen |
| Wake word | No listening in the background | Say "while the app is open"; keep the big button |
| Phone calls | The web opens the dialer; the user presses call | Show one large call button |
| Camera and mic | Browser asks permission and needs a first tap | Family member grants it during setup |
| Storage | The browser can clear local data | Request persistent storage; offer export |
| Privacy | Photos and voice go to the AI and speech providers for processing; we do not store them | Say exactly this on screen and in the pitch |
| Scripture | A model may misquote or mistranslate | Read verified text as written; never generate it |
| Forms | The agent now refuses OTP, PIN, card and account numbers | Keep that rule |
| Advice | No medical, legal or financial advice | Keep, including in companion mode |
| Screen readers | A web app cannot control TalkBack | Mute our own live announcements during a call |
| Weather | Location access is switched off in `vercel.json` and `server/prod.js` | Ask for a city once; choose a weather source |

### Changes needed before new features fit

- `agent/src/prompts.py` allows document questions only and caps replies at 30 words. Widen it for each feature, keep the no-advice rule, and keep `guard.py` in step.
- The agent cannot read data stored in the browser. The page must send it back on request.
- Voice works only during a call: it starts with a tap and ends when idle. The call limit (900 seconds in `.env.example`) cuts long books, so add a spoken warning.
- The agent holds one document at a time.
- Saving documents or contacts changes the privacy text.
- Live video needs microphone-and-camera call access and vision in the agent. Single photos do not.

## 5. Decisions still needed

1. **Which languages are demonstrated?** Suggested: Hindi, Hinglish, English and one more that a native speaker can check.
2. **Which news and story sources may we use?**
3. **Budget for model and speech use?** Live vision and companion mode cost the most per user.

## 6. Pitch claims to check before presenting

- "5 crore" people: attach a published source and match its definition.
- The comparison with Lookout, Seeing AI and ChatGPT: verify current Indian-language and voice support. Lead with what is distinct here: explains what to do, scam checking, reminders and family setup in one web link.
- "10+ Indian languages": 12 are listed including English and Hinglish; claim only those tested.
