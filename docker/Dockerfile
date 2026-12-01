# CryptoVision Pro - Docker Configuration
# Multi-stage build for production deployment

FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libpq-dev \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Set work directory
WORKDIR /app

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY sql/ ./sql/
COPY .env.template ./.env

# Create necessary directories
RUN mkdir -p logs data/extraction_logs data/load_logs

# Production stage
FROM base as production

# Expose Streamlit port
EXPOSE 8501

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8501/_stcore/health || exit 1

# Set entrypoint
ENTRYPOINT ["streamlit", "run"]
CMD ["src/dashboard.py", "--server.port=8501", "--server.address=0.0.0.0"]

# Development stage
FROM base as development

# Install development dependencies
RUN pip install pytest black flake8 mypy

# Expose ports
EXPOSE 8501 5000

# Default command for development
CMD ["bash"]
