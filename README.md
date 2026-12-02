# what-if-video-generator

Generates animated "what if" explainer videos. Each run goes through four stages:

1. **Script**: an LLM writes short beats as structured JSON (narration, emphasis words, characters per beat).
2. **Voice**: Cartesia Sonic generates narration WAV audio and word-timestamp metadata.
3. **Scenes**: beats are rendered as 2D scenes with role labels and word-highlighted captions.
4. **Assembly**: FFmpeg joins audio and scenes into an MP4.

Script generation now researches every chapter with Tavily, runs an independent factual review, and rewrites flagged chapters once. A second review blocks completion if concerns remain. Cartesia voice generation is implemented. Scene rendering and MP4 assembly are not implemented yet.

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

The voice command writes narration audio and a sibling `.timestamps.json` file containing the transcript, beat list, and Cartesia word timestamps. The configured voice is `a5136bf9-224c-4d76-b823-52bd5efcffcc`.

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
