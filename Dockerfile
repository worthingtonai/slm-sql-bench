FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Copy project
COPY pyproject.toml README.md ./
COPY src ./src
COPY data ./data

# Install project
RUN pip install --no-cache-dir .

# Default command
ENTRYPOINT ["slm-sql-bench"]