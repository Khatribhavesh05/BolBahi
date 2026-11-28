# Drishti voice agent

The Drishti voice agent (LiveKit Agents, Python). Agent name: `drishti-voice-agent`.

```bash
uv sync
uv run pytest
cp .env.example .env.local   # then fill in the keys
```

LiveKit commands must name the new project: `--project drishtipath`. `livekit.toml` is not committed; a new one is written
when the agent is first created. See ../docs/IMPLEMENTATION_PLAN.md.
