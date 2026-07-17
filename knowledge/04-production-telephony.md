# 04 - Production, Telephony, Deployment & Evals

## Do you even need telephony?

**Probably not, for voice-interview-armenian.** If interviews happen in a browser or app, you use **WebRTC directly** and skip the whole phone stack. Telephony (SIP) only matters if candidates call in / get called on a real phone number.

Skipping telephony removes a large chunk of complexity and cost. Only add it if a real phone line is a hard requirement. The rest of this section is here for when/if you need it.

## Telephony with LiveKit (if you need phones)

LiveKit bridges the phone network into the same room abstraction your agent already uses:

- **livekit/sip** - open-source SIP↔WebRTC bridge. A phone call becomes a participant in a LiveKit room; your agent doesn't care whether the human is on a browser or a phone. The SIP service and LiveKit server coordinate over **Redis** (also stores SIP session state).
- **LiveKit Phone Numbers** - first-party service (shipped 2025): buy local/toll-free numbers directly, no third-party SIP provider in the middle. Or bring your own SIP trunk.
- Production phone features: **DTMF** (keypad tones), warm/cold **transfers**, region pinning, secure trunking, noise cancellation.

Status: LiveKit SIP went GA and Phone Numbers shipped in 2025 - a voice agent can accept a call from any phone with ~4 lines of config.

## Self-host vs managed cloud

| | Self-hosted | LiveKit Cloud |
|---|---|---|
| You run | Server + agent workers + egress + (SIP + Redis) | Nothing (managed) |
| Wins | Cost-per-call at scale, data control, compliance | Speed, no ops, autoscaling |
| Costs | DevOps burden, capacity planning | Per-usage pricing |

Common path: **prototype on Cloud, migrate hot paths to self-host** once volume makes cost-per-call matter. Self-hosting the full stack (server + workers + egress) is what solves capacity and per-call cost at scale. For an interview product with modest concurrency, Cloud is fine to start.

## Capacity planning reminder

Because each session is a stateful worker holding open streams (see [02](02-livekit-agents.md)), you scale by **concurrent sessions**, not requests/sec. Estimate: peak simultaneous interviews × resource-per-session. Load-based scheduling spreads sessions across the worker pool.

## Cost model (order-of-magnitude)

Voice agents are billed per minute of conversation, summed across components:
- STT per minute + LLM per token + TTS per character/second + transport/infra.
- **Cascading pipeline**: often **< $0.10/min** achievable (e.g. self-hosted Whisper + small text LLM + cheap TTS).
- **Speech-to-speech (OpenAI Realtime)**: reportedly **~10x** a chained pipeline due to audio-context accumulation; cheaper S2S options (Amazon Nova Sonic ~$0.02/min, Gemini Flash Live ~$0.023/min) approach chained-pipeline pricing.

For an Armenian interview tool the cascade is both the quality choice *and* the cost choice.

## Evaluation & observability (do not skip this)

The teams that ship voice agents successfully in 2026 treat evals as core infrastructure, not an afterthought. The loop:

1. **Pre-production simulation** - run thousands of realistic synthetic conversations before launch: callers who interrupt, hesitate, switch languages, and call from noisy rooms. Catch failures before real users do.
2. **Production observability** - grade *every* live conversation, store traces, alert on regressions.
3. **Feedback loop** - production failures become new pre-production test scenarios. The agent improves over time.

Two layers of metrics, both needed:
- **Operational** - latency per stage, errors, uptime.
- **Behavioral** - did the agent do the right thing? Usually graded by an LLM against a business-specific rubric. For agents with tools: **tool-call accuracy** (right tool, right params), **tool-call coverage** (invoked when it should have), **tool-call latency**.

**Coval** is the notable dedicated platform here (simulate + observe + review; founder ex-Waymo eval infra; $28M Series A mid-2026). Alternatives exist (Cekura, and general LLM-eval tooling adapted for voice). You can also roll a lightweight version yourself: record conversations, replay synthetic callers, score transcripts with an LLM judge.

### Evals specific to voice-interview-armenian

- **Turn-taking correctness**: does it wait through a candidate's thinking pause, or cut them off? (Your #1 risk - see [03](03-core-components.md).)
- **Armenian STT accuracy** on real candidate audio, including dialect/accent variation and code-switching (Armenian ↔ Russian/English is common). Measure WER on *your* audio, not FLEURS.
- **Scoring consistency**: if the LLM scores answers, test it against a human-rated set.
- **Barge-in behavior**: does background noise falsely interrupt the agent?
- **Fairness/robustness**: does accuracy drop for certain speakers? Interviews have stakes - a biased ASR is a real problem.

## Sources

- [LiveKit: Self-hosting overview (docs)](https://docs.livekit.io/transport/self-hosting/)
- [github.com/livekit/sip](https://github.com/livekit/sip)
- [LiveKit Phone Numbers](https://livekit.com/products/livekit-phone-numbers)
- [LiveKit: Agents telephony integration (docs)](https://docs.livekit.io/telephony/agents-integration/)
- [Prodinit: Self-Hosted LiveKit Production Architecture](https://prodinit.com/blog/self-hosted-livekit-production-guide)
- [Coval: Voice AI Agent Evaluation - The Complete Guide 2026](https://www.coval.ai/blog/voice-ai-agent-evaluation-guide)
- [Coval: Voice Observability for Voice AI in Production](https://www.coval.ai/blog/voice-observability-guide/)
- [Speechmatics: 11 best voice agent testing platforms 2026](https://www.speechmatics.com/company/articles-and-news/de-risk-your-voice-agent-11-best-voice-agent-testing-platforms)
- [Cekura: Voice AI Evaluation Metrics 2026](https://www.cekura.ai/blogs/voice-ai-evaluation-metrics)
