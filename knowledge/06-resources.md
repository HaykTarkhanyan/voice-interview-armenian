# 06 - Resources & Learning Path

## Suggested learning path (experienced dev, new to voice)

1. **Understand the shape** - read [01-landscape.md](01-landscape.md). Internalize cascade vs S2S and why you're picking the cascade.
2. **Build the reference agent** - do LiveKit's Python "first voice agent" tutorial with the default English stack. Get a working end-to-end loop before touching Armenian. This teaches the session model and the pipeline API.
3. **Feel the hard parts** - deliberately make it interrupt you, add a long pause, talk over it. Read [03-core-components.md](03-core-components.md) alongside so you know *why* it behaves that way.
4. **Swap in Armenian** - replace STT/TTS/LLM per [05-armenian.md](05-armenian.md). Run the verification checklist there.
5. **Tune turn-taking for interviews** - longer/semantic end-of-turn. This is your biggest UX lever.
6. **Add evals** - even a scrappy LLM-judge over recorded transcripts ([04-production-telephony.md](04-production-telephony.md)). Don't trust vibes.
7. **Decide hosting** - Cloud first; self-host later if cost/data demands it.

## Primary docs & repos

- **LiveKit Agents docs** - https://docs.livekit.io/agents/
- **LiveKit Agents (GitHub)** - https://github.com/livekit/agents
- **LiveKit main site / voice agents** - https://livekit.com/voice-agents
- **LiveKit SIP (telephony)** - https://github.com/livekit/sip
- **Pipecat (alternative framework)** - https://github.com/pipecat-ai/pipecat
- **Silero VAD** - https://github.com/snakers4/silero-vad
- **Whisper** - https://github.com/openai/whisper

## Provider docs (components)

- **Deepgram** (STT Nova-3/Flux, Aura-2 TTS) - deepgram.com
- **ElevenLabs** (TTS + Scribe STT, Armenian) - elevenlabs.io/docs
- **Cartesia** (fast streaming TTS/STT) - cartesia.ai
- **OpenAI Realtime API** (S2S, for comparison) - platform.openai.com
- **Gemini Live** (S2S) / **Gemini** (Armenian LLM) - ai.google.dev

## Benchmarks & evaluation (use these instead of vendor claims)

- **ArmBench-LLM 1.0** (Armenian LLM benchmark, Metric AI) - https://huggingface.co/blog/Metric-AI/armbench-llm
- **Coval** (voice agent simulation + observability) - https://www.coval.ai/
- **Artificial Analysis** - independent LLM/latency/price benchmarks (general).
- **Common Voice** (Mozilla) + **FLEURS** - open Armenian speech datasets for your own eval/fine-tuning.

## Key blog reading (curated from the research)

- [LiveKit: Voice Agent Architecture - STT, LLM, TTS Pipelines Explained](https://livekit.com/blog/voice-agent-architecture-stt-llm-tts-pipelines-explained) - best single conceptual overview.
- [Softcery: Real-Time (S2S) vs Cascading Architecture](https://softcery.com/lab/ai-voice-agents-real-time-vs-turn-based-tts-stt-architecture) - the architecture decision.
- [Inworld: Vapi vs Pipecat vs LiveKit](https://inworld.ai/resources/vapi-vs-pipecat-vs-livekit) - framework comparison.
- [Gradium: Semantic VAD / Turn Detection 2026](https://gradium.ai/content/semantic-vad-voice-agents-turn-detection-2026) - the turn-taking problem.
- [FutureAGI: Barge-In and Turn-Taking 2026 Guide](https://futureagi.com/blog/voice-ai-barge-in-turn-taking-2026/) - interruptions.
- [Coval: Voice AI Agent Evaluation Guide 2026](https://www.coval.ai/blog/voice-ai-agent-evaluation-guide) - evals.
- [Coval: Best STT Providers 2026 (independent benchmarks)](https://www.coval.ai/blog/best-speech-to-text-providers-in-2026-independent-benchmarks-and-how-to-choose/) - STT selection.

## Communities / staying current

Voice AI moves fast (models and prices shift monthly). To stay current: LiveKit and Pipecat Discords/GitHubs, the AssemblyAI/Deepgram/ElevenLabs engineering blogs, and Artificial Analysis for benchmark updates. For Armenian specifically, follow Metric AI and the AUA NLP work.

## Glossary (quick reference)

- **STT / ASR** - speech-to-text / automatic speech recognition.
- **TTS** - text-to-speech.
- **S2S** - speech-to-speech (single audio-in/audio-out model).
- **VAD** - voice activity detection (speech vs silence).
- **Turn detection / endpointing** - deciding the user finished their turn.
- **Barge-in** - user interrupting the agent mid-speech.
- **TTFT** - time to first token (LLM).
- **TTFA** - time to first audio (TTS).
- **WER** - word error rate (STT accuracy metric; lower is better).
- **SFU** - selective forwarding unit (the WebRTC media server).
- **SIP** - session initiation protocol (telephony signaling).
- **Cascade / pipeline** - chained STT→LLM→TTS architecture.
