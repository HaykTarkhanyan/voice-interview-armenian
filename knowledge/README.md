# Voice AI Knowledge Base

Research compiled 2026-07-16 for getting into the voice AI field, oriented toward building **voice-interview-armenian** (an Armenian-language voice interview system).

Audience assumption: experienced developer, new to voice/audio/real-time. So this skips ML 101 and focuses on architecture, tooling, tradeoffs, and concrete provider choices.

## How to read this

| File | What's in it |
|------|--------------|
| [components-explained.md](components-explained.md) | **New to voice? Start here.** Plain-English explainer of every component (VAD, STT, turn detection, LLM, TTS...) mapped to the actual `agent.py`. |
| [01-landscape.md](01-landscape.md) | The field in 2026: the two core architectures (cascading pipeline vs speech-to-speech) and the framework landscape (LiveKit / Pipecat / Vapi). Start here. |
| [02-livekit-agents.md](02-livekit-agents.md) | Deep dive on LiveKit Agents: what it is, how a session works, its component model, when to use it. |
| [03-core-components.md](03-core-components.md) | STT, TTS, LLM, VAD, turn detection, interruption/barge-in, and the latency budget that makes conversation feel natural. |
| [04-production-telephony.md](04-production-telephony.md) | Deployment, SIP/telephony, scaling, cost, and evaluation/observability (Coval et al). |
| [05-armenian.md](05-armenian.md) | The Armenian-specific reality: which STT/TTS/LLM options actually work for Armenian, quality gaps, and a concrete recommended stack for the project. **Most important file for your build.** |
| [06-resources.md](06-resources.md) | Curated links, repos, benchmarks, and a suggested learning path. |

## TL;DR for voice-interview-armenian

1. **Architecture: cascading pipeline, not speech-to-speech.** Armenian is a low-resource language; end-to-end S2S models (OpenAI Realtime, Gemini Live) have weak Armenian coverage and less control. A pipeline lets you bolt on the best Armenian STT and TTS independently. See [01](01-landscape.md) and [05](05-armenian.md).
2. **Framework: LiveKit Agents (Python).** Open source, WebRTC transport built in, first-class STT→LLM→TTS pipeline, handles turn detection / interruptions / scaling for you. Pipecat is the close alternative. See [02](02-livekit-agents.md).
3. **The hard part is not the LLM.** It's turn detection (knowing when the user is done talking), interruption handling, and latency. Budget for sub-1-second end-to-end. See [03](03-core-components.md).
4. **Armenian STT looks solid; Armenian real-time TTS is the risk.** ElevenLabs Scribe reportedly does Armenian STT well; Armenian TTS exists but the fastest low-latency TTS tiers may not cover Armenian — this needs verification before you commit. See [05](05-armenian.md).
5. **For interviews specifically:** you likely don't need telephony at all if it's browser/app-based, which simplifies a lot. But turn-taking matters more than usual (interviews have long pauses while people think). See [03](03-core-components.md) turn-detection section.

## Important caveat on the numbers in these files

Voice AI is a fast-moving, heavily-marketed space. Many latency/quality figures here come from vendor blogs and secondary sources, not independent benchmarks. Treat provider self-reported numbers (especially "fastest", "best", sub-Xms latency) as **claims to verify**, not facts. For independent data, use Artificial Analysis, Coval benchmarks, and your own tests on Armenian audio specifically — global benchmark rank does not predict Armenian quality (see [05](05-armenian.md)).
