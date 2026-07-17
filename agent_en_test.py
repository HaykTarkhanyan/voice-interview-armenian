"""TEMPORARY end-to-end test - English, Gemini Live (speech-to-speech).

Purpose: prove the whole voice loop works with the ONE key you already have
(GOOGLE_API_KEY), before dealing with Armenian STT/TTS. This uses Gemini Live
(a single speech-to-speech model) instead of the STT->LLM->TTS cascade, so it
needs no ElevenLabs and no Google Cloud service account.

English only - Gemini Live doesn't officially support Armenian (hy-AM was
rejected in testing). This is NOT the real agent; agent.py is. Delete this
file when you're done.

Run:
    uv run python agent_en_test.py console
"""

import logging
from pathlib import Path

from dotenv import load_dotenv

from livekit import agents
from livekit.agents import Agent, AgentSession
from livekit.plugins.google.realtime import RealtimeModel

load_dotenv()

# LiveKit only logs to the terminal; also mirror logs to logs/agent_en_test.log.
Path("logs").mkdir(exist_ok=True)
_file_handler = logging.FileHandler("logs/agent_en_test.log", encoding="utf-8")
_file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-8s %(name)s %(message)s"))
logging.getLogger().addHandler(_file_handler)
logging.getLogger().setLevel(logging.INFO)

INSTRUCTIONS = (
    "You are a friendly voice interviewer. Conduct a short, casual interview. "
    "Ask one question at a time, wait for the answer, then ask the next one. "
    "Keep replies short and natural, since your words are spoken aloud."
)


class InterviewAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=INSTRUCTIONS)


async def entrypoint(ctx: agents.JobContext):
    # Gemini Live is one speech-to-speech model (STT + LLM + TTS combined), so
    # there is no separate stt/tts/vad and no turn detector to configure - the
    # model handles turn-taking server-side. Reads GOOGLE_API_KEY from .env.
    # Voice options include: Puck, Charon, Kore, Fenrir, Aoede.
    session = AgentSession(llm=RealtimeModel(voice="Puck"))

    await session.start(agent=InterviewAgent(), room=ctx.room)
    await session.generate_reply(
        instructions="Greet the user warmly and ask them the first interview question."
    )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
