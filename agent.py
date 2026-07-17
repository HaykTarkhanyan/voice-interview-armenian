"""Minimal Armenian voice interview agent (LiveKit Agents 1.6.x).

Cascading STT -> LLM -> TTS pipeline. We use a pipeline (not a speech-to-speech
model) because Armenian is low-resource and S2S models cover it poorly - see
knowledge/01-landscape.md and knowledge/05-armenian.md.

All-Google stack:
  STT: Google Cloud Speech-to-Text (chirp_2, Armenian hy-AM)
  LLM: Google Gemini 3 Flash
  TTS: Google Cloud Text-to-Speech (Armenian hy-AM, Preview)
  VAD: Silero

Auth - note these are TWO DIFFERENT Google credentials (see .env.example, README):
  GOOGLE_API_KEY                  -> the Gemini LLM (Google AI Studio key)
  GOOGLE_APPLICATION_CREDENTIALS  -> Cloud STT + TTS (service-account JSON file)

First, download the local turn-detector model (one time):

    uv run python agent.py download-files

Then talk to it locally with your microphone (NO LiveKit server needed):

    uv run python agent.py console
"""

import logging
from pathlib import Path

from dotenv import load_dotenv

from livekit import agents
from livekit.agents import Agent, AgentSession
from livekit.plugins import google, silero
from livekit.plugins.turn_detector.multilingual import MultilingualModel

load_dotenv()

# LiveKit only logs to the terminal; also mirror logs to logs/agent.log.
Path("logs").mkdir(exist_ok=True)
_file_handler = logging.FileHandler("logs/agent.log", encoding="utf-8")
_file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)-8s %(name)s %(message)s"))
logging.getLogger().addHandler(_file_handler)
logging.getLogger().setLevel(logging.INFO)

# Armenian system prompt: the agent runs a short, friendly voice interview.
INSTRUCTIONS = (
    "Դու հայերեն խոսող ձայնային հարցազրույցավար ես: "
    "Անցկացրու կարճ և բարեկամական հարցազրույց: "
    "Տուր մեկ հարց միանգամից, սպասիր օգտատիրոջ պատասխանին, ապա տուր հաջորդ հարցը: "
    "Խոսիր պարզ, հակիրճ և բնական հայերենով, քանի որ քո տեքստը վերածվում է ձայնի:"
)


class InterviewAgent(Agent):
    def __init__(self) -> None:
        super().__init__(instructions=INSTRUCTIONS)


async def entrypoint(ctx: agents.JobContext):
    session = AgentSession(
        # Google Cloud STT. chirp_2 is the multilingual model that covers
        # Armenian (hy-AM); detect_language=False locks it to Armenian.
        # Needs GOOGLE_APPLICATION_CREDENTIALS (a GCP service-account JSON).
        # If chirp_2 rejects hy-AM, try model="chirp_3" or "latest_long".
        stt=google.STT(languages="hy-AM", model="chirp_2", detect_language=False),
        # Gemini 3 Flash - top value on the Armenian ArmBench benchmark
        # (knowledge/05-armenian.md). Uses GOOGLE_API_KEY (AI Studio key).
        llm=google.LLM(model="gemini-3-flash-preview"),
        # Google Cloud TTS. Armenian (hy-AM) is supported but in PREVIEW, so
        # verify voice quality. Also needs GOOGLE_APPLICATION_CREDENTIALS.
        tts=google.TTS(language="hy-AM"),
        vad=silero.VAD.load(),
        # Semantic turn detection tuned for interview-length pauses (local model,
        # no LiveKit Cloud needed; run `uv run python agent.py download-files`).
        # max_delay=6.0s so long thinking pauses aren't cut off (default 3.0s).
        # See knowledge/03-core-components.md and components-explained.md (sec 4).
        turn_handling={
            "turn_detection": MultilingualModel(),
            "endpointing": {"min_delay": 0.5, "max_delay": 6.0},
        },
    )

    await session.start(agent=InterviewAgent(), room=ctx.room)
    await session.generate_reply(
        instructions="Բարևիր օգտատիրոջը հայերենով և տուր առաջին հարցը:"
    )


if __name__ == "__main__":
    agents.cli.run_app(agents.WorkerOptions(entrypoint_fnc=entrypoint))
