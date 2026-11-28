# DrishtiPath: implementation status

The product plan is [ROADMAP.md](../ROADMAP.md). This file records what has been done in each phase and what each phase must finish.

Status as of 28 November 2026.

## Phases

| Phase | Name | Status |
| --- | --- | --- |
| 0 | Stabilise: commit, docs, deploy existing features | Committed locally (`cb119b3`); docs updated; agent deployed; website waiting for Vercel login |
| 1 | New UI and foundations | Started: Home screen (see below) |
| 2 | Strong core: currency, medicine, explanations, audiobook library | Not started |
| 3 | Reminders, contacts, family setup, morning brief | Not started |
| 4 | News, stories, forms, 12-language screens | Not started |
| 5 | Live vision and companion | Not started |

## Phase 0 checks

- A photo of a bill is read, explained and questioned on the live link.
- Each step of the agent's voice loop (greeting, document, question, scam check, stop) is covered by `agent/tests`.
- Local checks before each deploy: `npm test`, `npm run build`, `cd agent && uv run pytest`.

## Phase 1 plan (in order; stop for a check after each)

1. UI refresh: Home screen, pillar tiles, design tokens.
2. One command router for voice commands (`agent/src/commands.py`).
3. "Wahi dobara sunao" (repeat the last output).
4. In-page camera, from the earlier banknote-camera code in git history.
5. Saved documents on the device, opt-in.
6. Emergency "Madad chahiye": large `tel:` buttons including 112.
7. Installable PWA.

## Deployment

- Agent: `cd agent && lk agent deploy --project drishtipath`. `agent/livekit.toml` names the DrishtiPath project and is not committed.
- Website: `vercel login`, then `vercel --prod` from the project folder. Set `LIVEKIT_*`, `ANTHROPIC_API_KEY`, `SARVAM_API_KEY` in the Vercel dashboard.
- Never commit `.env*` files other than `.env.example`.
