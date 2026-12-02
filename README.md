# what-if-video-generator

Generates animated "what if" explainer videos. Each run goes through four stages:

1. **Script**: an LLM writes short beats as structured JSON (narration, emphasis words, characters per beat).
2. **Voice**: a TTS provider narrates the script and returns word-level timestamps.
3. **Scenes**: beats are rendered as 2D scenes with role labels and word-highlighted captions.
4. **Assembly**: FFmpeg joins audio and scenes into an MP4.

Stages 1–2 and the CLI are scaffolded. Stages 3–4 are not implemented yet.

## Secrets

API keys are read from environment variables. In CI they come from GitHub Actions secrets, never from the repo. For local runs, copy `.env.example` to `.env` (git-ignored).

| Variable | Used by |
|---|---|
| `CLOUDFLARE_ACCOUNT_ID` | script generation (Workers AI) |
| `CLOUDFLARE_API_TOKEN` | script generation (Workers AI token with read access) |
| `CARTESIA_API_KEY` | narration (Cartesia TTS, with word timestamps) |
| `LLM_MODEL` | optional Workers AI model ID (`@cf/...`) |

## Local run

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e .
cp .env.example .env   # then fill in keys
whatif check           # validates configuration, makes no API calls
```

## Layout

```
src/whatif/
  config.py   # reads and validates environment variables
  cli.py      # entry point: `whatif`
.github/workflows/generate.yml   # manual trigger; passes secrets as env
```
