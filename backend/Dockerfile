# Base image with Python
FROM ubuntu:20.04 as base

# Install Python and system dependencies
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y \
    python3.8 \
    python3-pip \
    python3.8-venv \
    curl \
    git \
    build-essential \
    libpq-dev \
    tesseract-ocr \
    tesseract-ocr-rus \
    && rm -rf /var/lib/apt/lists/*

# Create symlink for python
RUN ln -s /usr/bin/python3.8 /usr/bin/python


# Set work directory
WORKDIR /app

# Install Python dependencies
COPY backend/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Development stage
FROM base as development

# Install additional development dependencies
RUN pip install pytest pytest-asyncio httpx

# Install Playwright and browsers
RUN playwright install-deps && \
    playwright install chromium

# Copy application code
COPY backend/ .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]

# Worker stage for Celery workers
FROM base as worker

# Install Playwright and browsers for automation
RUN playwright install-deps && \
    playwright install chromium

# Copy application code
COPY backend/ .

# Run as non-root user for security
RUN useradd --create-home --shell /bin/bash worker
USER worker

CMD ["celery", "-A", "app.workers.celery_app", "worker", "--loglevel=info"]

# Production stage
FROM base as production

# Install Playwright and browsers
RUN playwright install-deps && \
    playwright install chromium

# Copy application code
COPY backend/ .

# Create non-root user and setup directories
RUN useradd --create-home --shell /bin/bash appuser && \
    mkdir -p /app/uploads && \
    chown -R appuser:appuser /app && \
    chmod 755 /app/uploads
USER appuser

EXPOSE 8000

CMD ["gunicorn", "app.main:app", "-w", "4", "-k", "uvicorn.workers.UvicornWorker", "--bind", "0.0.0.0:8000"]