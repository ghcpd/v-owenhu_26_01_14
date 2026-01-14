FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libxml2 \
    libxslt1.1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY input.py .
COPY input_backup.py .
COPY run_test.sh .
COPY auto_test.py .

# Create logs directory
RUN mkdir -p logs

# Set environment variables for testing
ENV CLOUD_PROJECT_ID="research-data-nexus"
ENV CLOUD_PRIVATE_KEY_ID="test-key-id"
ENV CLOUD_PRIVATE_KEY="test-key"
ENV CLOUD_CLIENT_EMAIL="test@example.com"
ENV LOCAL_ENCRYPTION_KEY="test-encryption-key"
ENV DIAG_AUTH_TOKEN="test-token"

# Make scripts executable
RUN chmod +x /app/run_test.sh /app/auto_test.py

CMD ["python", "auto_test.py"]
