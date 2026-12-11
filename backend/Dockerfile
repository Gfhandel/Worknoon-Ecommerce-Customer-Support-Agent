FROM python:3.11-slim

# Install uv from official binary image
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

# Enable bytecode compilation and put the uv virtualenv on PATH
ENV UV_COMPILE_BYTECODE=1
ENV PATH="/app/.venv/bin:$PATH"

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy configuration files and lockfile first for optimal layer caching
COPY pyproject.toml uv.lock README.md ./

# Install project dependencies into system environment
ENV UV_HTTP_TIMEOUT=180
RUN uv sync --frozen --no-dev --no-install-project

# Copy application source code
COPY . .

# Install project package
RUN uv sync --frozen --no-dev

# Run as non-root user
RUN useradd --create-home --shell /bin/bash appuser && chown -R appuser:appuser /app
USER appuser
ENV HOME=/home/appuser

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
