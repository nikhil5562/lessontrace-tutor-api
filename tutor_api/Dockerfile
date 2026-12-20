# syntax=docker/dockerfile:1.7
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.7 /uv /bin/uv

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libgomp1 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app/tutor_api
ENV UV_PROJECT_ENVIRONMENT=/app/tutor_api/.venv \
    MODEL_CACHE_DIR=/app/models

COPY tutor_api/pyproject.toml tutor_api/uv.lock ./
RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev --no-install-project

COPY tutor_api/ /app/tutor_api/
COPY course_content/python-fundamentals-v2/ /app/course_content/python-fundamentals-v2/
COPY course_content/catalog.json /app/course_content/catalog.json

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen --no-dev
RUN uv run --no-sync python scripts/fetch_python_wasm.py
RUN uv run --no-sync python - <<'PY'
from tutor.config import get_settings
from tutor.embeddings import FastEmbedEmbedder
from tutor.hybrid import LocalReranker

settings = get_settings()
FastEmbedEmbedder(
    settings.embedding_model,
    settings.embedding_query_prefix,
    settings.model_cache_dir,
)
LocalReranker(settings.model_cache_dir).model
PY

FROM python:3.12-slim AS runtime

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates libgomp1 \
    && rm -rf /var/lib/apt/lists/* \
    && groupadd --system --gid 10001 tutor \
    && useradd --uid 10001 --gid tutor --create-home --home-dir /home/tutor tutor

WORKDIR /app/tutor_api
ENV PATH=/app/tutor_api/.venv/bin:$PATH \
    HOME=/home/tutor \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    MODEL_CACHE_DIR=/app/models
COPY --from=builder --chown=10001:10001 /app /app

USER tutor
RUN SANDBOX_TIMEOUT_S=60 python - <<'PY'
from time import perf_counter

from tutor.sandbox import get_sandbox

started = perf_counter()
result = get_sandbox().run("print(1)")
elapsed = perf_counter() - started
if result.exit_code != 0 or result.stdout.strip() != "1":
    raise SystemExit(f"Wasmtime cache warm-up failed: {result}")
print(f"WASMTIME_COLD_RUN_SECONDS={elapsed:.3f}")
PY
EXPOSE 8000
CMD ["uvicorn", "tutor.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
