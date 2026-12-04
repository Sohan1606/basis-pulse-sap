# syntax=docker/dockerfile:1
# BasisPulse AI - SAP workload simulator (SIMULATED data only). Non-root.
FROM python:3.12-slim-bookworm

# Apply current Debian security updates at build time. CI scans the built image.
RUN apt-get update && apt-get upgrade -y --no-install-recommends && rm -rf /var/lib/apt/lists/*

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN groupadd -g 10001 basispulse && \
    useradd -u 10002 -g 10001 -m -s /usr/sbin/nologin sim && \
    install -d -o 10002 -g 10001 -m 2770 /var/log/basispulse
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
RUN chown -R sim:basispulse /app
USER sim

EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=4).status==200 else 1)"

CMD ["sh", "-c", "umask 0007 && exec uvicorn app.main:app --host 0.0.0.0 --port 8001"]
