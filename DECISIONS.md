# Decisions Log

Architecture and tooling decisions for **voice-interview-armenian**, with the reasoning
behind each so a future session (or teammate) can see *why*, not just *what*.

Format per entry: **Decision → Why → Alternatives rejected → Confidence / revisit trigger.**

Session that produced these: 2026-07-16/17 (initial research + scaffold). Full research
backing most of these lives in [`knowledge/`](knowledge/).

---

## Architecture

### D1. Cascading pipeline (STT → LLM → TTS), not speech-to-speech
- **Why:** Armenian is low-resource. End-to-end speech-to-speech models (OpenAI Realtime,
  Gemini Live) have weak Armenian coverage and hide the intermediate text. A cascade lets us
  pick a dedicated Armenian STT and TTS independently, and gives us the transcript at every
  hop - valuable for an interview product (scoring, review, logging, debugging).
- **Rejected:** speech-to-speech (lower latency, more natural prosody, but poor language
  coverage, ~10x cost, weaker reasoning, no text to inspect).
- **Confidence:** High. This is the load-bearing decision. Revisit only if a strong
  Armenian-capable S2S model appears. See [knowledge/01-landscape.md](knowledge/01-landscape.md).

---

## Framework & environment

### D2. LiveKit Agents (Python) as the framework
- **Why:** open source, WebRTC transport built in, first-class STT→LLM→TTS pipeline, and it
  handles the genuinely hard parts (turn detection, interruptions, session scaling). Matches
  the goal of building a product we control.
- **Rejected:** Vapi (closed-source managed, fast but less control), Pipecat (viable close
  alternative; chosen LiveKit for batteries-included transport + optional managed Cloud).
- **Confidence:** High. See [knowledge/02-livekit-agents.md](knowledge/02-livekit-agents.md).

### D3. uv-managed project (`uv init --bare` + `uv add`)
- **Why:** `uv` is the standard here; a managed project gives a `pyproject.toml` + `uv.lock`
  for reproducibility. `--bare` avoids scaffold clutter (no sample `main.py`, left `README.md`
  untouched).
- **Rejected:** `uv venv` + `uv pip install` (simpler but no dependency tracking/lockfile).
- **Confidence:** High.

### D4. Python 3.12.11 (uv-managed), not system 3.10.10
- **Why:** `uv` auto-downloaded a managed 3.12 because we only constrained `>=3.10`. 3.12 is
  faster and fully supported by LiveKit Agents, so we kept it. Self-contained in the project.
- **Confidence:** High. No downside observed.

### D5. Exact-pinned dependency versions (`==`, not `>=`)
- **Why:** user request; also makes the deprecated turn-detection API we rely on (see D15) safe
  from removal in a future minor version. Pinned all deps to installed versions; re-locked.
- **Note:** `requires-python` left as `>=3.10` - that's a Python-range constraint, not a package
  pin, so `>=` is correct there.
- **Confidence:** High.

### D6. Installed the cloud-API stack only; excluded local Whisper/Qwen
- **Why:** every installed plugin is a lightweight cloud-API client except Silero/turn-detector
  (small CPU ONNX). Deliberately did **not** install local Whisper or Qwen - they pull
  `torch`+`transformers` (multi-GB) and are pointless on this machine's Intel Iris Xe (no CUDA).
- **Installed:** livekit-agents, plugins for elevenlabs/google/silero/turn-detector/deepgram/
  openai/noise-cancellation, python-dotenv. (deepgram/openai kept as benchmark/fallback options.)
- **Confidence:** High. Revisit local models only with a CUDA machine.

---

## Component choices (the stack)

### D7. STT = ElevenLabs Scribe v2 **realtime**
- **Code:** `elevenlabs.STT(model_id="scribe_v2_realtime", language_code="hy")`
- **Why:** the default `scribe_v1` does NOT stream (`streaming=False`); a live agent needs
  streaming, so `scribe_v2_realtime` is required. ElevenLabs Scribe is reported strong on
  Armenian.
- **Rejected/fallback:** Google STT (`chirp_2/3`, language `hy-AM` - confirmed in its language
  list) is a solid Armenian fallback but needs GCP service-account creds vs. one ElevenLabs key.
  Self-hosted fine-tuned Whisper is the cost/offline fallback.
- **Confidence:** Medium. Armenian accuracy on the *realtime* variant is unverified - test on
  real audio. See [knowledge/05-armenian.md](knowledge/05-armenian.md).

### D8. LLM = Google Gemini 3 Flash
- **Code:** `google.LLM(model="gemini-3-flash-preview")` (API-key auth via `GOOGLE_API_KEY`,
  not Vertex).
- **Why:** user requested it; also top value-for-money on the Armenian ArmBench benchmark.
- **Rejected/fallback:** Qwen 3.5 27B (best open-source on ArmBench) if self-hosting/data-control
  is ever needed. `gemini-2.5-flash` is the stable non-preview fallback.
- **Confidence:** Medium-High. `-preview` models can shift; validate on Armenian interview prompts.

### D9. TTS = ElevenLabs `eleven_v3`
- **Code:** `elevenlabs.TTS(model="eleven_v3")`
- **Why:** `eleven_v3` is the ElevenLabs model that actually lists Armenian. The faster default
  (`eleven_turbo_v2_5`) and `flash` tiers likely don't cover Armenian.
- **Trade-off:** v3 is higher quality but not the lowest-latency tier - this is the project's
  main latency risk.
- **Rejected/fallback:** `eleven_multilingual_v2` if v3 is gated on the account plan.
- **Confidence:** Low-Medium. **#1 thing to verify** (availability + Armenian pronunciation).
  Mitigation: pre-render scripted interview questions so only dynamic replies pay live TTS.

### D10. VAD = Silero, loaded inline (not prewarmed)
- **Code:** `vad=silero.VAD.load()` inside the entrypoint.
- **Why:** simplest for a minimal/console agent. Known trade-off: reloads per session in
  dev/production. Prewarm via `WorkerOptions(prewarm_fnc=...)` + `ctx.proc.userdata` before scaling.
- **Confidence:** High for now; revisit at deployment.

### D11. No noise cancellation in the minimal agent
- **Why:** `noise_cancellation.BVC()` is a LiveKit **Cloud** feature and would break local
  `console` mode. Plugin is installed for later Cloud deployment, just not wired in yet.
- **Confidence:** High.

### D12. No explicit `await ctx.connect()`
- **Why:** verified in installed source (`agent_session.py:874`) that `session.start(room=...)`
  auto-connects when room IO is used. An explicit connect would be redundant.
- **Confidence:** High (source-verified for 1.6.5).

### D13. `console` mode as the primary test path
- **Why:** wires local mic/speakers straight into the pipeline - no LiveKit server or Cloud
  account needed, only the two provider keys (ELEVEN_API_KEY, GOOGLE_API_KEY). Fastest way to
  hear Armenian end-to-end. `dev` mode (needs `LIVEKIT_*`) is for a real room/frontend later.
- **Confidence:** High.

### D14. File logging to `logs/<script>.log` (reversed 2026-07-17)
- **Original decision:** no custom file logging - let LiveKit's `cli.run_app` own logging.
- **Reversed because:** LiveKit only logs to the terminal (`cli/log.py` uses
  `StreamHandler(sys.stdout)`, no file handler), so nothing was persisted and a full session's
  logs vanished when the terminal cleared. Each agent now adds a `FileHandler` to the root logger
  at startup, mirroring logs to `logs/agent.log` / `logs/agent_en_test.log` (UTF-8, so Armenian
  is preserved). It coexists with LiveKit's terminal handler - both receive the same records.
  `*.log` is already gitignored.
- **Confidence:** High.

---

## Turn detection

### D15. Semantic turn detection via `MultilingualModel` (local), not `inference.TurnDetector` (Cloud)
- **Code:** `turn_handling={"turn_detection": MultilingualModel(), ...}`
- **Why:** `MultilingualModel` runs locally on CPU (no LiveKit Cloud), so it works in `console`
  mode today. The deprecation-recommended `inference.TurnDetector()` requires `LIVEKIT_API_KEY`
  (Cloud) - switch to it when deploying to Cloud.
- **Cost:** requires a one-time model download (`uv run python agent.py download-files`; done).
- **Confidence:** High for local dev. The plugin module is marked deprecated but functional on
  pinned 1.6.5 (D5 protects us). Revisit at Cloud deployment.

### D16. Used the `turn_handling` dict API, not the deprecated kwargs
- **Why:** `turn_detection=` / `min_endpointing_delay=` / `max_endpointing_delay=` as top-level
  `AgentSession` args are deprecated in 1.6.5. The `turn_handling` TypedDict (passable as a plain
  dict) is the current path and avoids deprecation warnings.
- **Confidence:** High (source-verified in `voice/turn.py`).

### D17. `endpointing.max_delay = 6.0s` (up from default 3.0s) for interview pauses
- **Why:** interviews have long thinking pauses; `max_delay` is the hard cap on how long the
  agent waits before ending an ambiguous turn. Raising it stops candidates being cut off
  mid-thought. `min_delay` kept at 0.5s.
- **Armenian caveat:** if the multilingual model doesn't cover Armenian, it falls back to VAD
  timing (`base.py:256`) - but `max_delay` applies either way, so this helps regardless.
- **Confidence:** Medium. 6.0s is a starting guess, not tuned - may feel too patient on clear
  end-of-answer silence; try 4.0-5.0s after live testing.

---

## Process / meta decisions

### D18. Research done as a focused inline pass (no subagent fan-out)
- **Why:** user chose this; also respects the global rule to conserve session quota. Web-searched
  rather than relying on training data (voice AI moves fast).
- **Confidence:** High.

### D19. Code review done inline (single agent), not the multi-agent `/code-review`
- **Why:** the codebase is ~75 lines; the multi-agent review fans out 8+ agents and would be
  overkill + quota drain. Verified findings against installed source instead of guessing.
- **Confidence:** High. Reconsider `/code-review` if the codebase grows substantially.

### D20. All persistence in repo files, not auto-memory
- **Why:** user's global rule - memory must be reviewable, shareable, and version-controlled.
  Knowledge lives in [`knowledge/`](knowledge/); decisions here; nothing written to auto-memory.
- **Confidence:** High.

---

## Open items / unverified (carry-forward)

These are the decisions whose assumptions still need real-world confirmation:

- **D7/D9** - Armenian STT accuracy and TTS availability/pronunciation: **test on real audio.**
- **D17** - tune `max_delay` after hearing it with real speech.
- **D9** - confirm `eleven_v3` is enabled on the ElevenLabs plan; else fall back.
- **D15** - confirm whether the multilingual turn detector covers Armenian (else it's VAD timing).

See the verification checklist in [knowledge/05-armenian.md](knowledge/05-armenian.md).
