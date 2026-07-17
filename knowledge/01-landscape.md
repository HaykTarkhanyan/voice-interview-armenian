# 01 - The Voice AI Landscape (2026)

## The two architectures

Every real-time voice agent is one of two shapes. This is the first decision and it drives everything else.

### A) Cascading pipeline (STT → LLM → TTS)

Three separate models chained together, but with a single orchestration layer on top:

```
mic audio ──► STT ──► text ──► LLM ──► text ──► TTS ──► speaker audio
             (streaming partials flow downstream the whole time)
```

- **STT (speech-to-text):** transcribes the user's audio to text.
- **LLM:** reads the text (+ conversation history + system prompt), generates a reply.
- **TTS (text-to-speech):** turns the reply text into audio.

The trick that makes it fast is **streaming overlap**: STT emits partial transcripts as the user talks, the LLM starts generating before the user fully stops, and TTS starts speaking before the LLM finishes its sentence. Done well, end-to-end latency drops **under 1 second** even though three models are involved.

**Pros:** you can swap any layer for a best-in-class model; you can inspect the text at every hop (huge for debugging and logging); wide language support because you pick specialist models; cheaper; not locked to one vendor.

**Cons:** more moving parts; you own the orchestration complexity (turn detection, interruptions); slightly higher latency than S2S.

### B) Speech-to-speech (S2S) / Realtime

A single multimodal model takes audio in and emits audio out, with no explicit intermediate text. Examples: **OpenAI Realtime API**, **Gemini Live**, **Amazon Nova Sonic**.

**Pros:** lowest latency (reported sub-300ms first-token in US/EU vs 600-900ms typical for a naive cascade); more natural prosody and emotion; cleanest dev loop for prototyping.

**Cons:** less transparency (no text to inspect → harder to debug and log); **smaller language support**; weaker text reasoning than a frontier text LLM; lower tool-call accuracy; less control over the voice; and it can run **~10x the cost** of a chained pipeline because the audio context window accumulates.

### Which one for voice-interview-armenian?

**Cascading pipeline.** Two reasons dominate:

1. **Language.** Armenian is low-resource. S2S models' "smaller language support" is exactly the failure mode you'd hit. A pipeline lets you choose a dedicated Armenian STT and a dedicated Armenian TTS. See [05-armenian.md](05-armenian.md).
2. **Auditability.** An interview system benefits enormously from having the transcript text at every hop - for scoring, review, storage, and debugging. S2S hides that.

The rule of thumb from the field: use S2S for research/prototyping and latency-critical English use cases; use the cascade when you need language flexibility, vendor independence, on-prem/compliance, or per-hop inspection. All three apply to you except on-prem.

## The framework landscape

You don't build the orchestration loop from scratch. Three dominant options in 2026:

| | **LiveKit Agents** | **Pipecat** | **Vapi** |
|---|---|---|---|
| Type | Open-source WebRTC infra + Agents SDK | Open-source Python pipeline framework (by Daily) | Closed-source managed platform |
| Model | Self-host or managed cloud | Self-host | Fully managed, pay-per-minute |
| Language | Python + TypeScript | Python | Config/API (dashboard) |
| Transport | WebRTC (built in, global network) | Bring your own (works with Daily/WebRTC) | Handled for you |
| You control | The whole pipeline + transport | Every processing frame | Provider choices only |
| Best for | Core product, scale, custom workflows | Python-first teams wanting max control | Getting a phone agent live this week |
| Telephony | Native SIP + first-party phone numbers | Via integrations | Built in |

**LiveKit vs Pipecat** are genuinely similar: both open source, both give you the voice-AI primitives, both orchestrate WebRTC. LiveKit's differentiator is that it *owns the transport layer* (its own WebRTC media network) and offers a managed cloud + telephony; Pipecat is a pure Python framework where you assemble each frame processor yourself and bring your own transport.

**Vapi** is the "turnkey" one - fastest to a working phone agent, but closed source and pay-per-minute, so you trade control and margin for speed. Good for prototypes and simple appointment-setters; wrong for a differentiated product you want to own.

### Recommendation for you

**LiveKit Agents (Python).** It matches your goal (build a real product you control), gives you the cascading pipeline as a first-class citizen, and handles the genuinely hard parts (turn detection, interruptions, scaling) so you focus on the interview logic and the Armenian stack. Pipecat would also work; pick LiveKit if you want batteries-included transport + optional managed hosting, pick Pipecat if you want a lighter pure-Python dependency and already have your own transport. See [02-livekit-agents.md](02-livekit-agents.md).

## Reality check on the ecosystem

Per AssemblyAI's Voice Agent Report, ~82% of builders feel confident they can build a voice agent, yet ~95% report frustration with current tooling. Translation: the models are good enough; the glue (turn-taking, interruptions, evals, latency tuning) is where the pain is. That's exactly what the frameworks and this knowledge base are here to reduce.

## Sources

- [LiveKit: Voice Agent Architecture - STT, LLM, TTS Pipelines Explained](https://livekit.com/blog/voice-agent-architecture-stt-llm-tts-pipelines-explained)
- [LiveKit: Sequential Pipeline Architecture for Voice Agents](https://livekit.com/blog/sequential-pipeline-architecture-voice-agents)
- [Softcery: Real-Time (S2S) vs Cascading (STT/TTS) Voice Agent Architecture](https://softcery.com/lab/ai-voice-agents-real-time-vs-turn-based-tts-stt-architecture)
- [Inworld: Vapi vs Pipecat vs LiveKit](https://inworld.ai/resources/vapi-vs-pipecat-vs-livekit)
- [Modal: LiveKit vs Vapi](https://modal.com/blog/livekit-vs-vapi-article)
- [AssemblyAI: Best speech-to-speech voice agent API 2026](https://www.assemblyai.com/blog/best-speech-to-speech-voice-agent-api)
- [f22labs: LiveKit vs Pipecat](https://www.f22labs.com/blogs/difference-between-livekit-vs-pipecat-voice-ai-platforms/)
