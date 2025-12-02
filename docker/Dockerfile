# Multi-stage Docker build for AI/ML applications
FROM python:3.11-slim as base

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd --create-home --shell /bin/bash app \
    && mkdir -p /app \
    && chown -R app:app /app

USER app
WORKDIR /app

# Install Python dependencies in a virtual environment
COPY --chown=app:app requirements/ requirements/
RUN python -m venv /app/venv \
    && /app/venv/bin/pip install --upgrade pip \
    && /app/venv/bin/pip install -r requirements/base.txt

# Production stage
FROM base as production

# Copy application code
COPY --chown=app:app . .

# Install production dependencies
RUN /app/venv/bin/pip install -r requirements/production.txt

# Create data and model directories
RUN mkdir -p /app/data /app/models /app/logs

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD /app/venv/bin/python -c "import sys; sys.exit(0)" || exit 1

# Expose port
EXPOSE 8000

# Default command
CMD ["/app/venv/bin/python", "app.py"]

# Development stage
FROM base as development

# Install development dependencies
RUN /app/venv/bin/pip install -r requirements/development.txt

# Install additional development tools
RUN /app/venv/bin/pip install \
    jupyter \
    jupyterlab \
    ipykernel

# Copy application code
COPY --chown=app:app . .

# Create development directories
RUN mkdir -p /app/notebooks /app/data /app/models

# Expose Jupyter port
EXPOSE 8888

# Default command for development
CMD ["/app/venv/bin/jupyter", "lab", "--ip=0.0.0.0", "--port=8888", "--no-browser", "--allow-root"]
