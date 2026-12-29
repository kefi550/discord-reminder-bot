FROM python:3.13-slim-trixie AS builder
COPY --from=ghcr.io/astral-sh/uv:0.14.0 /uv /bin/
WORKDIR /app
COPY pyproject.toml uv.lock ./
# Install the exact versions in uv.lock
RUN uv sync --locked --no-dev --no-python-downloads

FROM python:3.13-slim-trixie
RUN useradd --uid 1000 --create-home app && install -d -o app -g app /data
WORKDIR /app
COPY --from=builder /app/.venv ./.venv
COPY src/*.py ./
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1
USER 1000
# The default SQLite file is created in the working directory
WORKDIR /data
CMD ["python", "/app/main.py"]
