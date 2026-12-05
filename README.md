# what-if-video-generator

Generates animated "what if" explainer videos. Each run goes through four stages:

1. **Script**: an LLM writes short beats as structured JSON (narration, emphasis, characters, and required character dialogue with multiple girl/boy voices).
2. **Voice**: optionally, Cartesia Sonic generates one WAV using narrator and character voices, with per-segment word timestamps. This requires sufficient Cartesia credits for every narration and dialogue segment.
3. **Scenes**: an art-direction pass (`whatif direct`) gives every recurring character a fixed look and voice, then each beat is rendered as real 24 FPS animation: characters walk in, blink, gesture and move their mouths on dialogue lines, the background moves (clocks, heart monitor, clouds, passing cars), the camera pushes in or out, and captions follow the spoken words from the Cartesia timestamps. Rendering takes roughly twice the video's length on a 2-core machine.
4. **Assembly**: FFmpeg interpolates the scene keyframes, aligns scene durations to the mixed-voice narration length, and muxes the WAV into `output/final.mp4`.

Script generation researches each chapter with Tavily and asks the chapter-writing call to audit its claims against those sources before returning JSON. This removes the separate reviewer, rewrite, and second-review calls. A typical five-chapter run now uses six Groq calls total (one outline plus one per chapter), with at most one extra call per stage if output fails validation. Groq transient retries are capped at two retries with longer waits to avoid request bursts. This is a lower-cost self-check, not an independent fact-check; important claims should still be reviewed. Cartesia voice generation is implemented but is an optional workflow step so a low-credit account does not invalidate a successfully generated script. Enable the workflow's **Generate Cartesia audio** input only when at least one Cartesia account has enough credits. If the primary key fails during a segment, generation switches to the optional secondary key and keeps using it for the remaining segments. The workflow generates the full MP4 when **Generate Cartesia audio** is enabled (enabled by default). If disabled, it intentionally produces script and sample scene images only; no video can be assembled without narration audio.

## Secrets and settings

API keys are read from environment variables. In CI they come from GitHub Actions secrets, never from the repo. For local runs, copy `.env.example` to `.env` (git-ignored).

| Variable | Used by |
|---|---|
| `GROQ_API_KEY` | script generation (Groq) |
| `CARTESIA_API_KEY` | primary narration key (Cartesia TTS) |
| `CARTESIA_API_KEY_SECONDARY` | optional fallback key; used after the primary key fails during synthesis |
| `CARTESIA_API_KEY_TERTIARY` | optional second fallback; used after both the primary and secondary keys have failed |
| `TAVILY_API_KEY` | required chapter research (Tavily Search) |
| `LLM_MODEL` | optional Groq model ID |
| `CARTESIA_VOICE_ID` | optional voice override; project default is configured |
| `CARTESIA_MODEL` | optional model override; defaults to `sonic-3.6` |

## Run

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e .
cp .env.example .env   # then fill in API keys
whatif check           # validates Groq and Cartesia configuration
whatif script "What if the Roman Empire never fell?" --minutes 8
whatif voice output/script.json --out output/narration.wav
whatif direct output/script.json --out output/scenes.json
whatif video output/script.json output/narration.wav --out output/final.mp4 \
  --directed output/scenes.json --timings output/narration.timestamps.json
```

The voice command writes one WAV in beat order: narrator narration followed by any dialogue for that beat. Its sibling `.timestamps.json` records each segment's beat, speaker, voice ID, text, and word timestamps.

Voice assignments:
- Narrator: `0dbf0e38-5ffc-4074-a498-f9bc6a002ac0`
- `girl_1`: `db6b0ed5-d5d3-463d-ae85-518a07d3c2b4`
- `girl_2`: `5f21130c-c643-4e44-8d24-e0a63f32e4e2`
- `girl_3`: `9626c31c-bec5-4cca-baa8-f8ba9e84c8bc`
- `boy_1`: `30894953-bcce-41fe-892c-15ce19c843ff`
- `boy_2`: `b24f41fd-00a3-4cd8-992a-a0c9f13f3ef1`

The script generator must include dialogue in at least two beats per chapter. Speaker labels stay consistent for recurring characters and select the corresponding voice. Override the comma-separated voice pools with `CARTESIA_GIRL_VOICE_IDS` and `CARTESIA_BOY_VOICE_IDS` if needed.

## Layout

```
src/whatif/
  config.py   # environment settings and provider defaults
  cli.py      # entry point: `whatif`
  llm.py      # Groq script generation requests
  script.py   # outline, beat generation, and validation
  voice.py    # Cartesia narration and timestamp output
  render/video.py # beat plans, per-beat animated clips, crossfades, MP4 assembly
  render/animate.py, anim.py, timeline.py # frame engine, motion functions, word-timed captions
  direct.py       # art direction: cast, speaker-to-character map, scene specs
.github/workflows/generate.yml   # manual script generation workflow
```
