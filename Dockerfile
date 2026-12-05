FROM python:3.11-slim

# Tesseract (with Hebrew + English data) for OCR, Chromium + fonts for HTML -> PDF
RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        tesseract-ocr tesseract-ocr-heb tesseract-ocr-eng \
        chromium fonts-liberation \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml README.md ./
COPY attendance_report/ attendance_report/
COPY tests/ tests/
RUN pip install --no-cache-dir -e ".[dev]"

ENTRYPOINT ["attendance-report"]
