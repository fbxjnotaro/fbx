FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    libpq5 \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml uv.lock ./
COPY packages ./packages
COPY apps ./apps
COPY alembic.ini .
COPY alembic ./alembic

RUN uv sync --frozen --no-dev --group auth

ENV PYTHONPATH=/app:/app/packages
ENV PATH="/app/.venv/bin:$PATH"

EXPOSE 8000

CMD ["sh", "-c", "alembic upgrade head && uvicorn apps.fbx_api.main:app --host 0.0.0.0 --port 8000"]
