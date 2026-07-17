# 05 - Armenian Language Reality Check

**The most important file for voice-interview-armenian.** Armenian (hy / hye) is a **low-resource language**: global "best" models are not automatically best at Armenian, and the fast/cheap tiers of many providers drop Armenian support. Everything here needs confirmation on *your own* audio and text before you commit.

> Honesty note: several claims below come from vendor pages and secondary blogs, not independent benchmarks. I've marked confidence levels. **Test on real Armenian audio yourself** - this is non-negotiable for an interview product where accuracy has stakes.

## STT (Armenian speech-to-text)

| Option | Armenian support | Notes | Confidence |
|--------|------------------|-------|------------|
| **ElevenLabs Scribe** | Yes | Reported **WER 3.1% on FLEURS, 5.5% on Common Voice** for Armenian; claimed to beat Gemini and Whisper on Armenian. **Caveat:** those WER figures are for the Scribe model; the **realtime** variant (Scribe v2 Realtime, sub-150ms + streaming) may score differently - verify accuracy on the realtime tier specifically. Strong candidate. | Medium (vendor-adjacent) |
| **Whisper (OpenAI)** | Yes, but weak out-of-box | Multilingual; Armenian included but not strong by default. Community **fine-tunes of Whisper Medium for Armenian** exist and improve it. Self-hostable → cost control, but streaming isn't native. | High (Whisper), Medium (fine-tunes) |
| **Virtual Solutions (vs.am)** | Yes - Armenian specialist | Local Armenian company; claims **96%+ Armenian STT accuracy**. Worth contacting; local players sometimes handle dialect/accent better. | Low (self-reported) |
| **Google / Gemini STT** | Yes | Broad coverage; reportedly behind Scribe on Armenian in the sources found. | Low |
| **Deepgram** | Check current list | Great for voice agents (Nova-3/Flux) but **verify Armenian is supported** - its strength is English/major languages. | Unknown - must verify |

**Takeaway:** ElevenLabs Scribe is the leading first choice to test; a fine-tuned Whisper is the self-hosted/cost fallback. **Benchmark both on real candidate audio** (accents, phone/mic quality, Armenian↔Russian/English code-switching, which is very common among Armenian speakers).

## TTS (Armenian text-to-speech) - THE MAIN RISK

Armenian TTS *exists* and quality is reportedly good, but the **fast, low-latency tiers may not cover Armenian**, which collides with your real-time latency budget ([03](03-core-components.md)).

| Option | Armenian support | Latency tier | Confidence |
|--------|------------------|--------------|------------|
| **ElevenLabs v3** | **Yes** - lists Armenian (hye) among 70+ languages; most expressive model | Higher quality, **not the fastest tier** | Medium |
| **ElevenLabs Multilingual v2** | Likely (verify) | Quality tier, higher latency | Unknown - verify |
| **ElevenLabs Flash v2.5** | **UNCERTAIN** - fast tier lists ~32 languages; **Armenian may not be included** | ~75ms (fast) | **Must verify - this is the crux** |
| **OpenAI TTS** | Reportedly supports Armenian (bundled by Fliki) | Moderate | Low |
| **Microsoft / Azure Neural** | Check Azure's Armenian neural voices | Moderate | Unknown - verify |
| **xAI Grok, Google Gemini Flash TTS** | Bundled by Fliki for Armenian | Varies | Low |
| **armtts.online, Speakatoo, Speechactors** | Yes (Armenian-focused sites; ~2 voices each) | Unknown | Low |

### The specific thing to verify first

**Does ElevenLabs Flash v2.5 (or any sub-150ms TTS) actually support Armenian?**
- If **yes** → you can hit the natural-conversation latency budget with a fast Armenian voice. 
- If **no** → your Armenian TTS is stuck on a higher-quality-but-slower tier (v3 / Multilingual v2), so your latency budget must absorb a slower TTFA. Mitigate by streaming synthesis aggressively, shortening agent utterances, and pre-generating fixed prompts (interview questions are often scripted → **pre-render the audio for canned questions** so only dynamic replies pay TTS latency).

That last point is a real advantage for an interview app: **much of what the agent says is scripted.** Pre-generate those clips once; you only need live TTS for adaptive follow-ups.

## LLM (Armenian reasoning) - use the Armenian benchmark, not global ranks

There's a dedicated Armenian LLM benchmark: **ArmBench-LLM 1.0** by **Metric AI** (an Armenian ML lab). Key results:

| Model | ArmBench score | Cost signal | Note |
|-------|----------------|-------------|------|
| **Gemini 3 Flash** | **0.6350** | ~$3.28 (best value) | Top overall value |
| **GPT-5.2 Pro** | 0.6171 | ~50x pricier | #2 but expensive |
| **Qwen 3.5 27B** | 0.5767 | self-hostable | Best open-source; runs on a single GPU |
| **Grok 4 Fast** | (strong) | ~$2.71 | Budget pick |

> The "cost" column is the price to run the whole ArmBench eval through each model (a relative proxy), **not** an API rate card. Use it to rank models against each other, then check each provider's actual per-token Armenian pricing - tokenizer efficiency changes the real cost (see finding 2).

Two findings that matter for you:
1. **"Global rankings don't translate to Armenian mastery."** Evaluate models on Armenian tasks specifically - a model that tops English leaderboards may lag on Armenian.
2. **Tokenizer efficiency is a hidden cost.** Different models encode Armenian script with wildly different token counts; an inefficient tokenizer inflates both latency and cost for the *same* Armenian text. Factor this into model choice, not just the per-token price.

**Takeaway:** Start with **Gemini 3 Flash** (value + Armenian quality + fast serving helps your TTFT). Keep **Qwen 3.5 27B** in mind if you ever need self-hosting/data-control. Validate on your interview prompts in Armenian.

## Recommended starting stack for voice-interview-armenian

A concrete v0 to test (then verify each on real Armenian):

```
Transport:      LiveKit (WebRTC), browser/app - no telephony to start
STT:            ElevenLabs Scribe (Armenian)   [fallback: fine-tuned Whisper, self-hosted]
LLM:            Gemini 3 Flash                  [fallback: Qwen 3.5 27B self-hosted]
TTS:            ElevenLabs v3 (Armenian)        [+ pre-render scripted questions]
VAD:            Silero (LiveKit plugin)
Turn detection: LiveKit semantic model, tuned LONG for interview pauses
Evals:          Coval or a homegrown LLM-judge harness on Armenian transcripts
```

## Open verification checklist (do these before building far)

- [ ] Confirm ElevenLabs Scribe Armenian WER on **your** audio (accents, mic quality, code-switching).
- [ ] Confirm whether a **sub-150ms TTS supports Armenian**; if not, plan around slower TTS + pre-rendering.
- [ ] Confirm Deepgram/other STT Armenian support if you want their turn-detection (Flux).
- [ ] Test Gemini 3 Flash vs Qwen 3.5 on your actual Armenian interview prompts.
- [ ] Check Azure/Google Armenian neural voice quality as TTS alternatives.
- [ ] Reach out to local players (Metric AI, Virtual Solutions / vs.am) - they may have Armenian-tuned components or data.

## Local Armenian AI ecosystem (worth knowing)

- **Metric AI** - built ArmBench-LLM; active in Armenian NLP.
- **Virtual Solutions (vs.am)** - Armenian STT/TTS/subtitles/meeting AI.
- **AUA (American University of Armenia)** - student/research work on Armenian ASR (capstone projects, papers 2016-2024).
- **Common Voice / FLEURS** - the public Armenian **speech** datasets behind the STT WER numbers above; useful for your own STT fine-tuning/eval. (ArmBench-LLM, by contrast, is a *text* benchmark - different thing.)

## Sources

- [ArmBench-LLM 1.0 (Metric AI, Hugging Face blog)](https://huggingface.co/blog/Metric-AI/armbench-llm)
- [ElevenLabs: Armenian Speech-to-Text](https://elevenlabs.io/speech-to-text/armenian)
- [ElevenLabs: Armenian Text-to-Speech](https://elevenlabs.io/text-to-speech/armenian)
- [ElevenLabs: Models overview](https://elevenlabs.io/docs/overview/models)
- [ElevenLabs v3](https://elevenlabs.io/v3)
- [Virtual Solutions (vs.am)](https://vs.am/)
- [GitHub: Sano7707/Armenian-Speech-Recognition](https://github.com/Sano7707/Armenian-Speech-Recognition/)
- [AUA: Armenian Speech-to-Text Recognition (2024 capstone, PDF)](https://cse.aua.am/files/2024/11/Armenian-Speech-to-Text-Recognition_Tigran-Ghaplanyan_Sanasar-Hambardzumyan_Anahit-Baghdasaryan.pdf)
- [Fliki: Armenian voices](https://fliki.ai/voices/armenian)
- [Performance of Recent LLMs for a Low-Resourced Language (arXiv)](https://arxiv.org/pdf/2407.21330)
