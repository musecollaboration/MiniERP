FROM python:3.11-slim

WORKDIR /app

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update && \
    apt-get install -y --no-install-recommends \
        gcc \
        build-essential \
        libpq-dev \
        tesseract-ocr \
        libtesseract-dev \
        poppler-utils \
        lsof && \
    rm -rf /var/lib/apt/lists/*

COPY . .

RUN pip install --upgrade pip && \
    pip install -r requirements.txt

CMD ["uvicorn", "accounting.main:app", "--host", "0.0.0.0", "--port", "8000"]
