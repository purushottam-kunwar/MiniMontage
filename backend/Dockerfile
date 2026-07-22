# MiniMontage backend. Bundles ffmpeg (the one heavy system dep) so rendering
# works out of the box. LLM/TTS providers that need external services (ollama,
# piper) are configured via env — see docker-compose.yml and the root README.
FROM python:3.14-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

RUN pip install --no-cache-dir uv

WORKDIR /app
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY app ./app

ENV DATABASE_PATH=/data/minimontage.db \
    STORAGE_DIR=/data/storage
VOLUME /data
EXPOSE 8000

CMD ["uv", "run", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
