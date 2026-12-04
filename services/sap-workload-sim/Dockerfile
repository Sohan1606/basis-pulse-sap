# syntax=docker/dockerfile:1
# BasisPulse AI - SAP workload simulator (SIMULATED data only). Non-root.
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN groupadd -g 10002 sim && useradd -u 10002 -g 10002 -m -s /usr/sbin/nologin sim && \
    mkdir -p /var/log/basispulse && chown sim:sim /var/log/basispulse
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY app ./app
RUN chown -R sim:sim /app
USER sim

EXPOSE 8001
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
  CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8001/health', timeout=4).status==200 else 1)"

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
