# BolBahi Voice Agent (Munim ji)

Voice billing and khata assistant for kirana stores built with LiveKit Agents (Python 3.10+).

- **Agent Name**: `bolbahi-voice-agent`
- **Default LLM**: Google Gemini 3.8 Flash (`gemini-3.8-flash`)
- **Speech Stack**: Sarvam AI STT (`saaras:v4`, `codemix`) & Sarvam TTS (`bulbul:v3`, Hindi `hi-IN` / `ananya`)
- **Voice Activity Detection**: Silero VAD + ai-coustics audio enhancement

## Setup & Running

```bash
cd agent
uv sync
cp .env.example .env.local   # fill in LIVEKIT_*, SARVAM_API_KEY, and GOOGLE_API_KEY

# Run tests
uv run python -m pytest tests

# Run agent in development mode
uv run python src/agent.py dev
```
