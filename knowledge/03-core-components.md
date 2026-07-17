# 03 - Core Components, Latency & Turn-Taking

This is where voice AI is actually hard. The models are commodities; the conversation dynamics are not.

## The latency budget (the number that matters)

Humans perceive a conversation as natural when the reply comes back in roughly **under 1 second**, ideally ~500-800ms. Slower feels robotic. The end-to-end latency is a **sum of stages**, so you budget each one.

Reported streaming-pipeline targets (verify against your own stack):

| Stage | Target | Notes |
|-------|--------|-------|
| Audio transport (WebRTC) | <50ms | Media network |
| Audio capture + VAD | 10-30ms | Local, cheap |
| STT (first partial) | 100-200ms | Must be streaming |
| LLM time-to-first-token (TTFT) | 200-400ms | Model + infra dependent |
| TTS time-to-first-audio (TTFA) | 100-300ms | Must be streaming synthesis |
| **Total perceived** | **<1s** | Natural feel |

Production latency bands people quote for 2026:
- **p50 < 250ms** with an aggressively optimized stack (e.g. Groq LLM + Deepgram Nova-3 STT + Cartesia TTS).
- **p50 < 400ms** with a standard cloud stack (OpenAI + Deepgram + ElevenLabs).
- **p95 < 800ms** in either.

Key levers:
- **Stream everything.** Partial STT → LLM, LLM tokens → TTS, TTS audio → speaker. Never wait for a stage to "finish."
- **Watch context bloat.** Passing the entire raw transcript to the LLM every turn inflates tokens → TTFT climbs. Use a sliding window or background summarization to keep context small.
- **Pick fast models per stage.** The LLM TTFT is usually the biggest single contributor; a fast-serving model (e.g. Groq-hosted) or a smaller model helps most.

## STT (speech-to-text)

What matters for voice agents: **streaming** (partial results as the user talks), **low latency** (sub-300ms), **word error rate (WER)** in your language and noise conditions, and **built-in endpointing** (some STT tells you when a turn ended).

Notable providers (2026, English-centric claims):
- **Deepgram** - the developer default. **Nova-3** for multi-speaker/noisy audio; **Flux** is purpose-built for voice-agent pipelines with **built-in end-of-turn detection**.
- **AssemblyAI** - strong accuracy, streaming.
- **ElevenLabs Scribe v2 Realtime** - sub-150ms claimed, 90+ languages, "predictive" streaming. **Relevant to you: reportedly strong on Armenian** (see [05](05-armenian.md)).
- **Cartesia** - streaming STT built for production agents.
- **Whisper (OpenAI)** - open, self-hostable, huge multilingual training; good for cost control but you run the infra and streaming is not its native strength.

## TTS (text-to-speech)

What matters: **streaming synthesis** (start audio from partial text, not after the full sentence), **time-to-first-audio (TTFA)**, naturalness/prosody, voice selection/cloning, and **language coverage**.

Notable providers with reported TTFA (vendor claims - verify):
- **Cartesia Sonic** - reported ~40ms TTFA, positioned as fastest commercial TTS.
- **ElevenLabs** - **Flash v2.5** ~75ms (fast tier, ~32 languages); **Multilingual v2** (higher quality); **v3** most expressive, 70+ languages **including Armenian**. Note the tradeoff: the fastest tier may not include Armenian - verify ([05](05-armenian.md)).
- **Deepgram Aura-2** - sub-200ms, tunable to ~90ms, trained on real call-center audio (enterprise voice-agent focus).
- **Rime** - conversational-tuned voices, streaming.

## VAD (voice activity detection)

VAD = "is there speech in this audio chunk right now?" It's fast, runs **locally**, and is the cheap first line for detecting that the user started/stopped making sound. **Silero VAD** is the common open-source choice and ships as a LiveKit plugin.

Limitation: VAD only hears *sound vs silence*. It cannot tell a thinking pause from an actual end-of-turn. That's why VAD alone produces agents that interrupt you the moment you breathe. You layer turn detection on top.

## Turn detection (the genuinely hard problem)

"Did the user finish their turn, or are they just pausing?" Getting this wrong is the #1 reason agents feel bad - they either cut you off or leave awkward silence. Three approaches, usually combined:

1. **VAD + silence timeout** - naive baseline. Wait N ms of silence → assume done. Bad for hesitant speech.
2. **STT endpointing** - the STT provider emits a confidence that the utterance is complete based on partial-transcript context. Better. (Deepgram Flux bakes this in.)
3. **Semantic / model-based turn detection** - a small classifier or LLM decides based on *meaning* whether the sentence is complete. Handles "I want to book a flight to... uh... New York" without cutting in on the "uh". This is the 2026 state of the art, sometimes called **semantic VAD**. LiveKit ships a turn-detection model for this.

The recommended production pattern: run STT with a configurable delay matched to your latency budget, read an **inactivity/end-of-turn probability**, and combine an explicit flush with the end-of-turn decision - this trades a few ms for much more stable transcripts and fewer false turn-ends.

### Turn detection is extra important for INTERVIEWS

Interview answers have **long, natural thinking pauses**. A turn-detector tuned for snappy customer-service chat will interrupt a candidate mid-thought and ruin the experience. For voice-interview-armenian you will likely want:
- a **longer end-of-turn threshold** than default, and/or
- **semantic** turn detection so pauses inside an incomplete thought don't trigger a response,
- possibly a "still thinking" affordance (the agent waits, or gently prompts only after a long gap).

This is a concrete thing to tune and test early. See evals in [04](04-production-telephony.md).

### How this maps to LiveKit (what's actually in `agent.py`)

LiveKit 1.6.x gives you two semantic turn detectors, and the choice matters:

| | `MultilingualModel` (plugin) | `inference.TurnDetector()` |
|---|---|---|
| Runs | **Locally** on CPU (small ONNX model) | Via **LiveKit Cloud** (needs `LIVEKIT_API_KEY`) |
| Works in `console` mode | Yes | No (no Cloud key) |
| Setup | One-time `python agent.py download-files` | None |
| Status | Plugin marked deprecated but functional | The "recommended" future path |

For local/self-hosted work use `MultilingualModel`; switch to `inference.TurnDetector()`
once you deploy to LiveKit Cloud.

Configure it through the **`turn_handling`** dict (the current API - the old
`turn_detection=` / `min_endpointing_delay=` / `max_endpointing_delay=` kwargs on
`AgentSession` are deprecated):

```python
turn_handling={
    "turn_detection": MultilingualModel(),
    "endpointing": {"min_delay": 0.5, "max_delay": 6.0},
}
```

The two endpointing knobs:
- **`min_delay`** (default 0.5s) - the *floor*: the agent won't respond until at least this
  much silence, even when it's sure you're done.
- **`max_delay`** (default 3.0s) - the *ceiling*: when the model is unsure whether you've
  finished, it waits up to this long before ending the turn anyway. **This is the interview
  knob** - raise it (we use 6.0s) so long thinking pauses don't get cut off. It only "bites"
  on ambiguous pauses, so a clear end-of-answer still gets a snappy reply.

**Armenian caveat (verified in the plugin source):** the multilingual model only trusts its
prediction for languages in its bundled `languages.json`; for an unsupported language
`supports_language()` returns false and LiveKit falls back to VAD-based timing. So if Armenian
isn't covered, you lose the *semantic* smarts but the `max_delay` timing still applies - which
is why raising `max_delay` helps interview pauses regardless of language support. Confirm
Armenian coverage on real audio.

## Interruption / barge-in

When the user starts talking while the agent is speaking:
1. VAD/turn-detection detects incoming user speech,
2. the agent **immediately cancels the outgoing TTS stream** and flushes queued audio,
3. context is preserved (e.g. tag the response as interrupted so the LLM knows it didn't finish),
4. the pipeline restarts from STT to handle the new input.

Both barge-in latency and turn-taking latency have strict budgets and are measurable - instrument them per stage. Watch for **false barge-in** (background noise or a cough cancelling the agent); defending against it is part of a mature pipeline.

For interviews, decide the policy deliberately: do you *want* candidates to be able to interrupt the agent's question? Often yes (natural), but you may want to suppress false triggers aggressively since interview audio may be in a quiet room with a single speaker.

## Putting it together (what "good" looks like)

- Streaming at every stage, <1s perceived latency.
- Semantic turn detection tuned for your domain's pause length.
- Clean barge-in with false-trigger defense.
- Small, summarized LLM context to keep TTFT low.
- Per-stage telemetry so you can see *which* stage blew the budget.

LiveKit gives you hooks for all of this; your job is tuning, not building from zero.

## Sources

- [Gradium: Semantic VAD for Voice Agents - Turn Detection 2026](https://gradium.ai/content/semantic-vad-voice-agents-turn-detection-2026)
- [MetaDesign: Optimizing LiveKit Voice Agents - Latency & Context](https://metadesignsolutions.com/blog/livekit-voice-agent-latency-context-optimization)
- [Prodinit: Real-Time Voice AI Latency ranges](https://prodinit.com/blog/production-voice-ai-agents-latency-architecture)
- [FutureAGI: Voice AI Barge-In and Turn-Taking 2026 guide](https://futureagi.com/blog/voice-ai-barge-in-turn-taking-2026/)
- [Cekura: 7 Best TTS APIs for AI Voice Agents 2026](https://www.cekura.ai/blogs/best-tts-for-ai-voice-agents)
- [Coval: Best STT Providers 2026 - Independent Benchmarks](https://www.coval.ai/blog/best-speech-to-text-providers-in-2026-independent-benchmarks-and-how-to-choose/)
- [AssemblyAI: Top text-to-speech APIs 2026](https://www.assemblyai.com/blog/top-text-to-speech-apis)
- [Telnyx: Voice AI agents compared on latency 2026](https://telnyx.com/resources/voice-ai-agents-compared-latency)
