# what-if-video-generator

Generates animated "what if" explainer videos. Each run goes through four stages:

1. **Script**: an LLM writes short beats as structured JSON (narration, emphasis, characters, and optional girl/boy dialogue).
2. **Voice**: Cartesia Sonic generates one WAV using narrator and character voices, with per-segment word timestamps.
3. **Scenes**: beats are rendered as 2D scenes with role labels and word-highlighted captions.
4. **Assembly**: FFmpeg joins audio and scenes into an MP4.

Script generation researches each chapter with Tavily and asks the chapter-writing call to audit its claims against those sources before returning JSON. This removes the separate reviewer, rewrite, and second-review calls. A typical five-chapter run now uses six Groq calls total (one outline plus one per chapter), with at most one extra call per stage if output fails validation. Groq transient retries are capped at two retries with longer waits to avoid request bursts. This is a lower-cost self-check, not an independent fact-check; important claims should still be reviewed. Cartesia voice generation is implemented. Scene rendering and MP4 assembly are not implemented yet.

## Secrets and settings

API keys are read from environment variables. In CI they come from GitHub Actions secrets, never from the repo. For local runs, copy `.env.example` to `.env` (git-ignored).

| Variable | Used by |
|---|---|
| `GROQ_API_KEY` | script generation (Groq) |
| `CARTESIA_API_KEY` | narration (Cartesia TTS) |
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
```

The voice command writes one WAV in beat order: narrator narration followed by any dialogue for that beat. Its sibling `.timestamps.json` records each segment's beat, speaker, voice ID, text, and word timestamps.

Voice assignments:
- Narrator: `a5136bf9-224c-4d76-b823-52bd5efcffcc`
- Girl dialogue: `db6b0ed5-d5d3-463d-ae85-518a07d3c2b4`
- Boy dialogue: `b24f41fd-00a3-4cd8-992a-a0c9f13f3ef1`

Override character voices with `CARTESIA_GIRL_VOICE_ID` and `CARTESIA_BOY_VOICE_ID` if needed.

## Layout

```
src/whatif/
  config.py   # environment settings and provider defaults
  cli.py      # entry point: `whatif`
  llm.py      # Groq script generation requests
  script.py   # outline, beat generation, and validation
  voice.py    # Cartesia narration and timestamp output
.github/workflows/generate.yml   # manual script generation workflow
```
