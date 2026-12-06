FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TESSERACT_CMD=/usr/bin/tesseract \
    TESSERACT_LANG=eng \
    CHROMA_PERSIST_DIRECTORY=/app/chroma_db \
    POLICY_DIRECTORY=/app/knowledge_base/policies

WORKDIR /app

# Install OCR and native runtime dependencies.
RUN apt-get update && apt-get install -y --no-install-recommends \
    tesseract-ocr \
    tesseract-ocr-eng \
    libgomp1 \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies.
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r requirements.txt

# Copy application code and policy documents.
COPY app ./app
COPY knowledge_base ./knowledge_base
COPY migrations ./migrations

# Prepare persistent data directories and a non-root user.
RUN useradd --create-home --uid 10001 appuser \
    && mkdir -p /app/chroma_db /app/uploads \
    && chown -R appuser:appuser /app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]


