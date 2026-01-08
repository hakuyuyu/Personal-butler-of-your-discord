FROM python:3.10-slim

WORKDIR /app

# Install system dependencies (gcc needed for some python packages)
RUN apt-get update && apt-get install -y gcc && rm -rf /var/lib/apt/lists/*

# Copy requirements first for caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy source code
COPY . .

# Create volume for persistent state
VOLUME /app/data

# Environment variable to point DB to volume
ENV DB_PATH=/app/data/state.db

# Run the worker
CMD ["python", "main.py"]
