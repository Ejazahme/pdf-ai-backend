# Backend Dockerfile
FROM python:3.13-slim

WORKDIR /app

# Install system deps (poppler-utils as pdf2image fallback; PyMuPDF is primary and needs no system deps)
RUN apt-get update && apt-get install -y \
    poppler-utils \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Create shared storage directory
RUN mkdir -p /app/shared_storage

EXPOSE 8000

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
