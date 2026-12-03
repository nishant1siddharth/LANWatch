# LANWatch – Dockerfile
# Runs in DEMO MODE by default (no real LAN required)
# For real ARP scanning, run locally with --privileged and LANWATCH_DEMO_MODE=false

FROM python:3.11-slim

# Non-root user for security
RUN groupadd -r lanwatch && useradd -r -g lanwatch -d /app -s /sbin/nologin lanwatch

WORKDIR /app

# Install system deps (net-tools for arp fallback, libpcap for Scapy)
RUN apt-get update && apt-get install -y --no-install-recommends \
    net-tools \
    iputils-ping \
    libpcap-dev \
    && rm -rf /var/lib/apt/lists/*

# Install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Create required directories with correct ownership
RUN mkdir -p instance logs && chown -R lanwatch:lanwatch /app

USER lanwatch

# Environment defaults (overridable at runtime)
ENV FLASK_ENV=production \
    LANWATCH_DEMO_MODE=true \
    PORT=8080

EXPOSE 8080

# Gunicorn: reads PORT env var, single worker for Code Engine free tier
CMD gunicorn \
      --bind "0.0.0.0:${PORT}" \
      --workers 1 \
      --threads 4 \
      --timeout 120 \
      --access-logfile - \
      --error-logfile - \
      wsgi:application
