FROM python:3.9-slim

WORKDIR /app

# Ensure logs flush immediately
ENV PYTHONUNBUFFERED=1

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .
