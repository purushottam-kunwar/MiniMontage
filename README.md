# MiniMontage

An educational, open-source AI engine that turns a text prompt into a narrated video —
script, stock images, voice narration, subtitles, and a final MP4. Built to learn how
modern AI-orchestration systems (pipelines, agents, providers, rendering) fit together,
with a strong bias toward **free, local, keyless** tools.

```text
prompt → script (LLM) → media (stock) → narration (TTS) → subtitles → render (ffmpeg) → video.mp4
```

## How it works

```text
Next.js frontend (:3000)
        │ HTTP
        ▼
FastAPI routes ── thin: validation + error mapping only
        ▼
VideoService ──── orchestrates use cases & status transitions
        ▼
Workflow / Agent ─ fixed step list (/generate) or a resumable
        │          observe→decide→act planner with retries (/agent)
        ▼
Tools ──────────── ScriptTool (JSON extraction + validation + retry),
        │          MediaTool (search→download, cached), NarrationTool,
        │          SubtitleTool, Renderer
        ▼
Providers ──────── swappable adapters: LLM (Ollama/Gemini via LiteLLM),
        │          media (Wikimedia Commons), TTS (Piper) — each with a
        ▼          `fake` impl so everything runs with no keys/installs
SQLite + storage/  (projects, downloaded assets, wav/srt/mp4 outputs)
```

Key ideas: routes hold no business logic; the service depends on interfaces
(repository, tools), so the whole stack is unit-testable offline; every external
system sits behind a provider chosen by env var.

### Pipeline steps (each is also its own endpoint)

| Step | Endpoint | What happens |
| --- | --- | --- |
| create | `POST /api/v1/videos` | Store prompt, get `project_id` |
| script | `POST /videos/{id}/script` | LLM → validated scenes (narration, keywords, durations) |
| media | `POST /videos/{id}/media` | Search stock images per scene (subject-anchored), download + cache |
| narration | `POST /videos/{id}/narration` | Piper TTS per scene, duration measured from the WAV |
| subtitles | `POST /videos/{id}/subtitles` | `.srt` timed from real narration durations |
| render | `POST /videos/{id}/render` | ffmpeg: scene clips → concat → soft-sub mux → MP4 |
| all-in-one | `POST /videos/{id}/generate` or `/agent` | Whole pipeline in one call |
| download | `GET /videos/{id}/video` | The finished MP4 |

## Run it on your machine

### Prerequisites

- **Python 3.14+** with [uv](https://docs.astral.sh/uv/) · **Node 20+** · **ffmpeg** (`brew install ffmpeg`)
- For real AI output (all free, all local):
  - **Ollama** — `brew install ollama && ollama pull llama3.2`, then `brew services start ollama`
  - **Piper TTS** — `uv tool install --python 3.12 piper-tts`, then download a voice
    (e.g. [`en_US-lessac-medium.onnx` + `.onnx.json`](https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/lessac/medium))

No time for installs? Set the `fake` providers (below) — the full pipeline runs with zero
keys and zero extra installs, just with a canned script and silent audio.

### 1. Backend

```bash
cd backend
cp .env.example .env        # then edit:
                            #   PIPER_EXECUTABLE=$HOME/.local/bin/piper
                            #   PIPER_MODEL=/path/to/en_US-lessac-medium.onnx
                            # or set any provider to "fake" to skip installs
uv sync
uv run uvicorn app.main:app --reload    # http://localhost:8000 — Swagger at /docs
```

### 2. Frontend

```bash
cd frontend
npm install
npm run dev                             # http://localhost:3000
```

Open <http://localhost:3000> — the pill in the top-right shows whether the backend is
reachable. Type a prompt, hit **Generate video**, watch the step-by-step progress
(≈1–2 min with real providers), then preview/download the MP4.

### Or via curl

```bash
ID=$(curl -s -XPOST localhost:8000/api/v1/videos -H 'content-type: application/json' \
      -d '{"prompt":"A 30-second documentary about Mount Everest."}' | jq -r .project_id)
curl -XPOST localhost:8000/api/v1/videos/$ID/agent
curl localhost:8000/api/v1/videos/$ID/video -o out.mp4
```

### Docker

```bash
docker compose up --build    # backend :8000 + frontend :3000, keyless defaults
```

### Tests

```bash
cd backend && uv run pytest   # 55 tests, fully offline (fake providers)
```

## Configuration (backend/.env)

| Variable | Options (first = suggested) | Notes |
| --- | --- | --- |
| `LLM_PROVIDER` | `ollama` · `gemini` · `openrouter` · `fake` | `gemini` needs `GEMINI_API_KEY` (free tier) |
| `LLM_MODEL` | `ollama/llama3.2`, `gemini/gemini-2.0-flash`, … | LiteLLM model id |
| `MEDIA_PROVIDER` | `wikimedia` · `fake` | Wikimedia needs no key |
| `TTS_PROVIDER` | `piper` · `fake` | Piper needs `PIPER_MODEL` (+ `PIPER_EXECUTABLE` if not on PATH) |
| `RENDERER` | `ffmpeg` · `fake` | ffmpeg binary must be installed |

## Status & scope

Working end to end: prompt → narrated, subtitled MP4. Deliberately out of scope for now
(educational project): background job queues, Postgres, auth, rate limiting. Rendering
runs inline in the request — fine for short clips; a worker queue is the natural next step.
