# Containerization and Deployment Setup

This directory contains Docker configurations and deployment automation for the AIprojects repository.

## Structure

- `Dockerfile` - Multi-stage Docker build for Python AI/ML applications
- `docker-compose.yml` - Orchestration for multi-service AI applications
- `Dockerfile.notebook` - Specialized container for Jupyter notebooks
- `Dockerfile.gpu` - GPU-enabled container for deep learning workloads
- `.dockerignore` - Docker ignore patterns
- `scripts/` - Deployment and container management scripts

## Quick Start

```bash
# Build the main application container
docker build -t ai-projects .

# Run with docker-compose
docker-compose up -d

# For GPU workloads
docker build -f Dockerfile.gpu -t ai-projects-gpu .
```

## Features

- Multi-stage builds for optimized image sizes
- GPU support for deep learning workloads
- Jupyter notebook integration
- Environment-based configuration
- Volume mounts for data persistence
- Health checks and monitoring
