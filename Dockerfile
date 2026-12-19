# ---------- Stage 1: build the React frontend ----------
FROM node:24-slim AS frontend
WORKDIR /app/frontend
# Install dependencies first so this layer is cached until package files change.
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---------- Stage 2: run FastAPI, serving the built frontend ----------
FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PORT=8000 \
    DATABASE_URL=sqlite:////app/data/app.db

WORKDIR /app
COPY requirements.txt requirements.txt
RUN pip install -r requirements.txt

COPY backend/app backend/app
# main.py looks for the build at <repo>/frontend/dist, i.e. /app/frontend/dist here.
COPY --from=frontend /app/frontend/dist frontend/dist

# Run as a non-root user; SQLite lives in /app/data (wiped on every redeploy).
RUN useradd --create-home appuser && mkdir -p /app/data && chown appuser /app/data
USER appuser

WORKDIR /app/backend
EXPOSE 8000
# Render sets $PORT; default to 8000 locally. --proxy-headers trusts Render's HTTPS proxy.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
