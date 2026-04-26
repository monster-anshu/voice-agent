# Use a Python image with uv pre-installed
FROM ghcr.io/astral-sh/uv:python3.14-bookworm-slim

# Install the project into `/app`
WORKDIR /app

# Install system dependencies
RUN apt update && apt install -y make procps nano && apt clean

ENV UV_COMPILE_BYTECODE=1
ENV UV_LINK_MODE=copy
ENV UV_NO_DEV=1
ENV UV_TOOL_BIN_DIR=/usr/local/bin

COPY . /app

RUN --mount=type=cache,target=/root/.cache/uv \
--mount=type=bind,source=uv.lock,target=uv.lock \
--mount=type=bind,source=pyproject.toml,target=pyproject.toml \
uv sync --locked --no-install-project

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --locked

ENV PATH="/app/.venv/bin:$PATH"

# Pre-download NLTK data to prevent race conditions when multiple workers start
RUN uv run src/download.py

# Reset the entrypoint, don't invoke `uv`
ENTRYPOINT []

ENV ENVIRONMENT="production"

CMD ["uv", "run", "src/server.py"]