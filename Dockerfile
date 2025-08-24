# Professional ETH Trading Bot - Docker Image
FROM python:3.11-slim

# Set environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIPENV_VENV_IN_PROJECT=1 \
    PIPENV_CACHE_DIR=/tmp/pipenv_cache

# Set work directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    make \
    wget \
    curl \
    git \
    build-essential \
    pkg-config \
    && rm -rf /var/lib/apt/lists/*

# Install TA-Lib via pip (easier and more reliable)
# Note: This might have fewer features than compiling from source, 
# but sufficient for our trading indicators

# Copy requirements file and install dependencies
COPY requirements.txt ./

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy project files
COPY . .

# Create directories for logs and data
RUN mkdir -p /app/logs /app/data

# Create non-root user for security
RUN groupadd -r ethtrader && useradd -r -g ethtrader ethtrader
RUN chown -R ethtrader:ethtrader /app
USER ethtrader

# Health check
HEALTHCHECK --interval=60s --timeout=30s --start-period=10s --retries=3 \
    CMD python -c "import os; exit(0 if os.path.exists('eth_trading_signals.json') else 1)"

# Default command - runs continuous monitoring every 30 minutes
CMD ["python", "eth-indicator.py", "--continuous", "30"]