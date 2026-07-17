# 02 - LiveKit Agents Deep Dive

## What LiveKit actually is (three layers, don't confuse them)

1. **LiveKit Server** - open-source WebRTC SFU (media server). Moves real-time audio/video between participants. This is the transport.
2. **LiveKit Agents SDK** - the framework for building AI agents that join a room as a participant, listen to audio, and speak back. This is what you write your agent in. Python and TypeScript.
3. **LiveKit Cloud / Platform** - optional managed hosting for the server, agent workers, telephony (SIP + phone numbers), and observability. You can self-host all of layer 1-2 instead.

For voice-interview-armenian you write against the **Agents SDK** (layer 2). Whether you self-host or use Cloud (layers 1/3) is a later, reversible decision.

Repo: https://github.com/livekit/agents  ·  Docs: https://docs.livekit.io/agents/

## Why WebRTC matters here

Most tutorials that stream audio over a raw WebSocket work in a demo and fall apart on real networks. WebRTC gives you jitter buffering, packet-loss concealment, echo cancellation, and adaptive bitrate - the things that keep audio intelligible on a phone on a train. LiveKit builds on WebRTC so you inherit this instead of reinventing it. Transport latency target: **<50ms** over their network.

For a browser/app-based interview tool, WebRTC is the right transport. (If it were phone-only, SIP bridges into the same room - see [04](04-production-telephony.md).)

## The mental model: a session = one worker process

- Each conversation runs in a **dedicated worker process**, isolating state so sessions can't interfere with each other.
- A session holds an open WebRTC connection + STT stream + LLM context + TTS stream simultaneously.
- Horizontal scaling = distribute sessions across a pool of workers, scheduled by load (CPU/memory/network).

Practical consequence: **plan capacity per concurrent session, not per request.** Each live interview pins real resources (open streams). This is different from a stateless HTTP backend.

## The pipeline in code terms

A LiveKit voice agent is essentially you declaring which model fills each slot of the pipeline, then LiveKit runs the real-time loop. Conceptually (Python, `AgentSession`):

```python
# Illustrative shape - check current docs for exact API, it evolves fast.
session = AgentSession(
    stt=deepgram.STT(model="nova-3", language="hy"),   # speech-to-text
    llm=openai.LLM(model="gpt-...") ,                   # reasoning
    tts=elevenlabs.TTS(voice="...", model="..."),       # text-to-speech
    vad=silero.VAD.load(),                              # voice activity detection
    turn_detection="...",                              # end-of-turn model
)
```

LiveKit then handles, for you:
- streaming audio in and partial transcripts out,
- **turn detection** (deciding the user finished their turn),
- **interruption / barge-in** (user talks over the agent → cancel TTS, listen),
- **LLM orchestration** including tool calls,
- streaming TTS audio back into the room.

The framework supports a wide catalog of plug-in providers for STT, TTS, LLM, realtime (S2S) APIs, and even virtual avatars, so you swap `deepgram.STT(...)` for another provider without rewriting the agent. This plug-in model is exactly why the cascade architecture is powerful for Armenian: you slot in whichever Armenian STT/TTS wins your own tests.

## What LiveKit gives you that you'd otherwise hand-build

- Turn detection with a dedicated model (not just silence timeout).
- Barge-in: detect user speech mid-response, cancel outgoing TTS immediately, preserve context.
- Streaming coordination across all three stages for sub-1s latency.
- Session lifecycle, worker pool, load-based scheduling.
- Telephony (SIP) into the same abstraction if you ever add phone support.
- Metrics/telemetry hooks per stage.

## When LiveKit is the wrong choice

- You want a phone agent live in days with zero infra → use Vapi/Retell instead.
- You refuse any non-Python dependency and want the lightest possible framework → Pipecat.
- Your use case is pure English and latency-critical enough to justify S2S → consider OpenAI Realtime directly (LiveKit can also wrap Realtime, so this isn't mutually exclusive).

None of these apply strongly to you, hence the LiveKit recommendation.

## Getting started path

1. Do the official "Build your first voice agent in Python" tutorial with the default English stack to learn the loop.
2. Swap the STT/TTS for Armenian-capable providers ([05](05-armenian.md)).
3. Tune turn detection for interview-style long pauses ([03](03-core-components.md)).
4. Add your interview logic (question flow, scoring) as LLM instructions + tool calls.
5. Add evals before you trust it ([04](04-production-telephony.md)).

## Sources

- [LiveKit Agents - Introduction (docs)](https://docs.livekit.io/agents/)
- [github.com/livekit/agents](https://github.com/livekit/agents)
- [LiveKit: Build Your First AI Voice Agent in Python](https://livekit.com/blog/build-your-first-ai-voice-agent-python)
- [LiveKit: Voice Agent Architecture Explained](https://livekit.com/blog/voice-agent-architecture-stt-llm-tts-pipelines-explained)
- [LiveKit main site](https://livekit.com/)
- [Building Production-Ready Voice AI Agents with LiveKit (atalupadhyay)](https://atalupadhyay.wordpress.com/2025/11/03/building-production-ready-voice-ai-agents-with-livekit/)
