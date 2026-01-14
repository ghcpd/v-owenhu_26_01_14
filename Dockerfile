FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY . /app

# Default command runs the automated test
CMD ["python", "-u", "auto_test.py"]
