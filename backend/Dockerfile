# syntax=docker/dockerfile:1
# ── Backend Dockerfile ─────────────────────────────────────
# Uses BuildKit pip cache so rebuilds after code changes are fast.
# Heavy ML dependencies (~800MB) are cached across builds.

FROM python:3.11-slim

# System dependencies for Tesseract, PDF processing
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    tesseract-ocr-hin \
    libpango-1.0-0 \
    libpangocairo-1.0-0 \
    libgdk-pixbuf-2.0-0 \
    libffi-dev \
    libcairo2 \
    poppler-utils \
    libglib2.0-0 \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# ── Install Python dependencies (cached layer) ────────────
# Copy only requirements first so pip install is cached
# unless requirements.txt changes
COPY requirements.txt .
RUN --mount=type=cache,target=/root/.cache/pip \
    pip install -r requirements.txt

# ── Copy application code (changes often) ─────────────────
COPY . .

# Create required directories
RUN mkdir -p uploads reports models

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
