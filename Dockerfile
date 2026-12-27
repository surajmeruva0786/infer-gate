FROM ghcr.io/astral-sh/uv:0.9.27 AS uv
FROM python:3.11-slim-bookworm AS dependencies
COPY --from=uv /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-install-project --extra gateway --extra probe --extra collection

FROM python:3.11-slim-bookworm
WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 INFERGATE_DATA=/data
COPY --from=dependencies /app/.venv /app/.venv
COPY arc.py assets.py development.py features.py policy.py ./
COPY src/ src/
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s CMD ["/app/.venv/bin/python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8000/health', timeout=2).close()"]
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "src.infergate.gateway:app", "--host", "0.0.0.0", "--port", "8000", "--no-access-log"]
