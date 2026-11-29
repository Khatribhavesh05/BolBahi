# syntax=docker/dockerfile:1

# 1. Base stage: Python 3.13 on Debian Bookworm Slim with UV
ARG PYTHON_VERSION=3.13
FROM ghcr.io/astral-sh/uv:python${PYTHON_VERSION}-bookworm-slim AS base

ENV PYTHONUNBUFFERED=1
ENV UV_COMPILE_BYTECODE=1

# Local model cache directories accessible at build and runtime
ENV HF_HOME=/app/.cache/huggingface
ENV TORCH_HOME=/app/.cache/torch

# 2. Build stage: compile dependencies and cache ML models
FROM base AS build

RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    python3-dev \
  && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Copy dependency specifications and source code
COPY pyproject.toml uv.lock ./
COPY src/ ./src/

# Install locked dependencies into virtualenv (/app/.venv) without dev packages
RUN uv sync --locked --no-dev

# Pre-download and cache ML models (Silero VAD, ai-coustics, turn detector) at build time
RUN uv run python src/agent.py download-files

# 3. Production stage: minimal runtime without build tools
FROM base

ARG UID=10001
RUN adduser \
    --disabled-password \
    --gecos "" \
    --home "/app" \
    --shell "/sbin/nologin" \
    --uid "${UID}" \
    appuser

WORKDIR /app

# Copy application, virtualenv, and cached models from build stage
COPY --from=build --chown=appuser:appuser /app /app

# Set PATH to virtualenv binaries
ENV PATH="/app/.venv/bin:$PATH"

USER appuser

# Production agent server
CMD ["python", "src/agent.py", "start"]
