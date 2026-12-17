# syntax=docker/dockerfile:1

# ---------- Этап 1: сборка фронтенда ----------
FROM node:22-alpine AS frontend-build
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# ---------- Этап 2: рантайм (бэкенд + собранный фронтенд) ----------
FROM python:3.13-slim AS runtime

COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

ENV UV_LINK_MODE=copy \
    HOMETRACKER_DATA_DIR=/data \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

WORKDIR /app

# Зависимости бэкенда из lock-файла (без самого проекта)
COPY backend/pyproject.toml backend/uv.lock ./backend/
RUN cd backend && uv sync --frozen --no-dev --no-install-project

# Код приложения и сборка фронтенда (бэкенд раздаёт её из /app/frontend/dist)
COPY backend/app ./backend/app
COPY --from=frontend-build /build/dist ./frontend/dist

# Непривилегированный пользователь и каталог данных (под volume)
RUN mkdir -p /data \
    && useradd --no-create-home --shell /usr/sbin/nologin appuser \
    && chown -R appuser:appuser /app /data

USER appuser

EXPOSE 8000
VOLUME /data

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/settings')"]

WORKDIR /app/backend
CMD ["/app/backend/.venv/bin/python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]