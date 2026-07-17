# voice-interview-armenian

An Armenian-language voice interview agent, built on [LiveKit Agents](https://docs.livekit.io/agents/).

Architecture is a cascading **STT -> LLM -> TTS** pipeline (chosen because Armenian is
low-resource; see [`knowledge/`](knowledge/) for the full research and rationale).

| Stage | Provider |
|-------|----------|
| STT | ElevenLabs Scribe v2 realtime (Armenian) |
| LLM | Google Gemini 3 Flash |
| TTS | ElevenLabs v3 (Armenian) |
| VAD | Silero |

## Quickstart

Prereqs: Python 3.10+ and [`uv`](https://docs.astral.sh/uv/). Dependencies are already
installed in `.venv` (via `uv sync`).

1. Add your API keys:
   ```bash
   cp .env.example .env
   # then edit .env and fill in ELEVEN_API_KEY and GOOGLE_API_KEY
   ```
2. Talk to the agent locally with your microphone (no LiveKit server needed):
   ```bash
   uv run python agent.py console
   ```

To connect it to a LiveKit room / web frontend instead, use `dev` mode (needs the
`LIVEKIT_*` vars in `.env`):
```bash
uv run python agent.py dev
```

## Project layout

- `agent.py` - the minimal voice agent.
- `.env.example` - required API keys.
- `DECISIONS.md` - architecture and tooling decisions, with the reasoning behind each.
- `knowledge/` - research notes on voice AI, LiveKit, and the Armenian-language stack.
  Start with `knowledge/README.md`.

## Next steps

- Verify Armenian quality on real audio (STT accuracy, TTS pronunciation) - see the
  checklist in `knowledge/05-armenian.md`.
- Enable semantic turn detection tuned for interview-length pauses - see
  `knowledge/03-core-components.md`.
