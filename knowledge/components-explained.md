# Voice Agent Components, Explained Simply

A plain-English tour of every moving part in a voice agent, mapped to the actual
code in your `agent.py`. Read this if a term like "VAD" or "endpointing" showed up
and you want to know what it *is* and *why it exists*, not just its benchmark numbers
(those are in [03-core-components.md](03-core-components.md)).

## The one-sentence journey

A voice agent is a relay race. When you say "Բարև, ինչպե՞ս ես" out loud, that sound
passes through a chain of components, each doing one job and handing off to the next:

```
  YOU speak
     │  (sound waves → microphone)
     ▼
 ┌─────────────┐
 │ 1 TRANSPORT │  gets your audio from your device to the agent (WebRTC)
 └─────────────┘
     ▼
 ┌─────────────┐
 │ 2 VAD       │  "is there speech in this audio right now?" (yes/no, instant)
 └─────────────┘
     ▼
 ┌─────────────┐
 │ 3 STT       │  turns your speech audio into text: "Բարև, ինչպես ես"
 └─────────────┘
     ▼
 ┌──────────────────┐
 │ 4 TURN DETECTION │  "are you DONE talking, or just pausing?"
 └──────────────────┘
     ▼  (only once it decides you're done)
 ┌─────────────┐
 │ 5 LLM       │  reads your text, thinks, writes a reply (the "brain")
 └─────────────┘
     ▼
 ┌─────────────┐
 │ 6 TTS       │  turns the reply text back into speech audio
 └─────────────┘
     ▼
 ┌─────────────┐
 │ 1 TRANSPORT │  carries the reply audio back to your device
 └─────────────┘
     ▼
  YOU hear the agent

  ( The ORCHESTRATOR — AgentSession — runs this whole loop and manages timing,
    interruptions, and who talks when. )
```

Everything below is just a closer look at each box.

---

## 1. Transport (WebRTC) — the pipes

**What it is:** the plumbing that moves audio between your device and the agent, in
real time, in both directions.

**Why it exists:** sending live audio over the internet is genuinely hard — packets
arrive late, out of order, or not at all; networks are jittery. **WebRTC** is the
protocol built for exactly this (it's what Zoom/Google Meet use under the hood). It
handles echo cancellation, packet-loss recovery, and adapting to bad connections so
the audio stays intelligible.

**In your project:** LiveKit *is* the transport layer. You don't write any of this —
it's handled the moment audio flows into the agent. In `console` mode, "transport" is
just your local mic and speakers wired straight in, so there's no network involved at
all (that's why `console` needs no LiveKit server).

---

## 2. VAD — Voice Activity Detection (the thing you asked about)

**What it is:** a tiny, fast model that answers one yes/no question, many times per
second: **"is there human speech in this audio chunk right now?"**

That's *all* it does. It doesn't know *what* you said, or *who* you are, or *whether
you're finished*. It only distinguishes **speech from not-speech** (silence, keyboard
noise, a fan humming).

**Why it exists:** two reasons.
- **Efficiency** — you don't want to send silence to your STT (which usually costs
  money per second of audio). VAD lets the system say "nobody's talking, don't bother
  transcribing."
- **Reacting fast** — VAD runs *locally* and returns in ~10-30 milliseconds, far
  faster than any cloud service. So it's the first thing to notice you started
  speaking (e.g. to interrupt the agent) and the first to notice you stopped.

**Analogy:** VAD is the light sensor that flips on when someone walks into a room. It
knows *someone is there*; it has no idea who they are or what they want.

**Its big limitation** (this is the important part): VAD only hears *sound vs.
silence*. When you go quiet for half a second, VAD says "no speech now" — but it
**cannot tell** whether you finished your sentence or you're just thinking of the next
word. If you built an agent on VAD alone, it would jump in every time you paused to
breathe. That limitation is exactly why the next-but-one component exists.

**In your `agent.py`:** `vad=silero.VAD.load()`. Silero is a popular, free, open-source
VAD model. `.load()` downloads it (small, one-time) and runs it locally on your CPU.

---

## 3. STT — Speech-to-Text (a.k.a. ASR)

**What it is:** the component that converts speech audio into written text.
"Speech-to-Text" (STT) and "Automatic Speech Recognition" (ASR) are two names for the
same thing.

**Why it exists:** your LLM (the brain) reads text, not audio. STT is the translator
from the audio world into the text world.

**The key property for voice agents — streaming:** a good STT emits text *as you
speak* ("Բարև..." → "Բարև ինչ..." → "Բարև ինչպես ես"), not only after you finish. This
is called **partial** or **interim** transcripts, and it's what lets the rest of the
pipeline get a head start instead of waiting. This is why, in your code, the STT model
matters: the default ElevenLabs `scribe_v1` is batch-only (waits for the whole clip),
while `scribe_v2_realtime` streams — which is why `agent.py` explicitly asks for the
realtime one.

**Quality is measured by WER** (Word Error Rate) — the percentage of words it gets
wrong. Lower is better. WER depends heavily on language, accent, and background noise,
which is why the Armenian numbers in [05-armenian.md](05-armenian.md) matter more to
you than any global average.

**In your `agent.py`:**
`stt=elevenlabs.STT(model_id="scribe_v2_realtime", language_code="hy")`.

---

## 4. Turn detection (a.k.a. endpointing) — the hard one

**What it is:** the component that decides **"has the user finished their turn?"** —
i.e., is it now the agent's turn to talk?

**Why it's separate from VAD:** VAD tells you *sound stopped*. Turn detection tells you
*the person is actually done*. Those are different questions:

> "I want to schedule the interview for... *(pause)* ...next Thursday."

VAD sees the pause and says "silence!" A naive agent would barge in with a reply after
"for". **Turn detection** is what's supposed to recognize that "I want to schedule the
interview for" is an *incomplete thought* and keep waiting. This is the single biggest
factor in whether an agent feels natural or feels like it keeps interrupting you.

**How it decides** (increasingly smart options):
- **Silence timeout** — crudest: "0.7s of silence = done." Fast but dumb; cuts off
  slow talkers.
- **STT endpointing** — the STT provider guesses turn-completion from the words so far.
- **Semantic turn detection** — a small language model reads the partial sentence and
  judges whether it's *grammatically/semantically complete*. This is the smart 2026
  approach (LiveKit calls its version the `MultilingualModel`).

**Why this matters enormously for YOUR project:** interviews are full of long thinking
pauses. A candidate saying "My biggest weakness is... *(3 second pause)* ...probably
delegation" must not be interrupted at the pause. This is why `agent.py` has a comment
pointing you toward upgrading from VAD-based to semantic turn detection, and why
[03-core-components.md](03-core-components.md) flags it as your #1 UX risk.

**Analogy:** VAD notices you stopped making noise. Turn detection is the polite
listener who can tell the difference between "...and that's my answer." (your turn) and
"...and, um," (still my turn, hang on).

**In your `agent.py`:** currently *implicit* — with only a VAD provided and no
`turn_detection=` set, the session uses VAD-based turn-taking. The commented lines show
how to switch on the semantic model.

---

## 5. LLM — the Large Language Model (the brain)

**What it is:** the reasoning engine. It takes the text of what you said, plus the
conversation history and its system instructions, and produces the text of a reply.

**Why it exists:** it's the part that actually *understands* and *decides what to say*.
Everything else is plumbing to get audio in and out; this is the intelligence.

**What matters for voice** (vs. a chatbot):
- **Time-to-first-token (TTFT)** — how fast the *first word* of the reply comes out.
  In voice, waiting 2 seconds for the model to "think" feels broken, so a fast-starting
  model matters more than a slightly smarter slow one.
- **Streaming** — like STT, the LLM emits its answer word-by-word, so TTS can start
  speaking the beginning of the sentence before the LLM has finished the end.
- **Instructions (the system prompt)** — this is where you tell it *who to be*. In your
  `agent.py`, the Armenian `INSTRUCTIONS` string ("you are an Armenian-speaking voice
  interviewer...") is exactly this.
- **Tool calling** — LLMs can be given "tools" (functions) they can invoke, e.g. "save
  this answer" or "look up the next question." You're not using tools yet, but it's how
  the agent would *do* things beyond talking.

**In your `agent.py`:** `llm=google.LLM(model="gemini-3-flash-preview")` — Gemini 3
Flash, chosen because it scored best-for-the-money on Armenian
([05-armenian.md](05-armenian.md)).

---

## 6. TTS — Text-to-Speech

**What it is:** the mirror image of STT. It converts the LLM's reply text back into
natural-sounding speech audio.

**Why it exists:** it's how the agent gets a voice. Without it you'd have a chatbot that
reads; with it you have something that speaks.

**What matters for voice:**
- **Time-to-first-audio (TTFA)** — how fast the first sound comes out after receiving
  text. Same idea as TTFT, at the end of the pipeline.
- **Streaming synthesis** — start speaking from a partial sentence rather than waiting
  for the full reply. Critical for low latency.
- **Naturalness / prosody** — does it sound human (intonation, rhythm) or robotic?
- **Language coverage** — and here's your project's sharpest constraint: many TTS
  models simply don't support Armenian, and the *fastest* ones especially tend not to.
  That's why `agent.py` uses `eleven_v3` (which does cover Armenian) rather than the
  faster default, and why this is the #1 thing to verify. See
  [05-armenian.md](05-armenian.md).

**In your `agent.py`:** `tts=elevenlabs.TTS(model="eleven_v3")`.

---

## 7. The Orchestrator — `AgentSession` and `Agent`

**What it is:** the conductor. The five components above are just parts; something has
to run the actual conversation loop — feed audio to VAD and STT, wait for turn
detection, call the LLM, pipe its output to TTS, play the audio, and handle what
happens when you interrupt. That's `AgentSession`.

**`Agent` vs `AgentSession`:**
- **`Agent`** = *who* the assistant is: its instructions/personality (and its tools).
  In your code, `InterviewAgent` holds the Armenian interviewer instructions.
- **`AgentSession`** = *the machinery* that runs one live conversation using a chosen
  set of components (the STT/LLM/TTS/VAD you plug in).

**Why it exists:** so you don't hand-write the timing, streaming coordination, and
interruption logic. You declare the parts; LiveKit runs the race. This is the whole
value of using a framework instead of gluing APIs together yourself.

**In your `agent.py`:** the `AgentSession(...)` call wires the components together, and
`session.start(agent=InterviewAgent(), room=ctx.room)` kicks off the loop.

---

## 8. Interruption / barge-in — a behavior, not a component

**What it is:** what happens when you start talking *while the agent is still
speaking*. A good agent stops immediately and listens ("barge-in"), like a human would.

**How it works (using the parts above):** VAD instantly detects your incoming speech →
the orchestrator cancels the current TTS playback and throws away the queued audio →
the pipeline goes back to listening. The tricky bits are doing it *fast* and not
false-triggering on a cough or background noise.

You get this behavior for free from `AgentSession` — but for interviews you'll want to
tune how aggressive it is (do you want candidates to be able to talk over the agent's
question?). See [03-core-components.md](03-core-components.md).

---

## Quick reference: who does what in your `agent.py`

| Line | Component | Job in one sentence |
|------|-----------|---------------------|
| `silero.VAD.load()` | VAD | Detect *sound vs. silence*, instantly, locally. |
| `elevenlabs.STT(...scribe_v2_realtime...)` | STT | Turn Armenian speech into text, streaming. |
| *(implicit, via VAD)* | Turn detection | Decide when you're *done* talking (upgradeable to semantic). |
| `google.LLM("gemini-3-flash-preview")` | LLM | Read your text, decide the reply. |
| `elevenlabs.TTS("eleven_v3")` | TTS | Turn the reply text into Armenian speech. |
| `AgentSession(...)` / `session.start(...)` | Orchestrator | Run the whole loop and handle interruptions. |
| *(LiveKit, under the hood)* | Transport | Move audio in and out in real time. |

## Acronym cheat-sheet

- **VAD** — Voice Activity Detection: is there speech right now? (yes/no)
- **STT / ASR** — Speech-to-Text / Automatic Speech Recognition: audio → text
- **TTS** — Text-to-Speech: text → audio
- **LLM** — Large Language Model: the reasoning "brain"
- **WER** — Word Error Rate: STT accuracy (lower = better)
- **TTFT** — Time To First Token: how fast the LLM starts replying
- **TTFA** — Time To First Audio: how fast the TTS starts speaking
- **Endpointing** — another word for turn detection (deciding the turn ended)
- **Barge-in** — interrupting the agent mid-speech
- **WebRTC** — the real-time audio/video transport protocol

## Where to go next

- The numbers, providers, and latency budgets for each of these:
  [03-core-components.md](03-core-components.md).
- Why these components are arranged as a *pipeline* (vs. one speech-to-speech model):
  [01-landscape.md](01-landscape.md).
- Which specific choices work for Armenian: [05-armenian.md](05-armenian.md).
