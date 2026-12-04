"""Prometheus metrics exposed at /metrics."""
from __future__ import annotations

from prometheus_client import Counter, Gauge, Histogram, Info

APP_INFO = Info("basispulse_backend", "BasisPulse AI backend build information")
APP_INFO.info({"service": "basispulse-backend", "version": "1.0.0"})

REQUESTS_TOTAL = Counter(
    "basispulse_http_requests_total",
    "Total HTTP requests by path, method and status",
    ["path", "method", "status"],
)
REQUEST_LATENCY = Histogram(
    "basispulse_http_request_duration_seconds",
    "HTTP request latency in seconds",
    ["path", "method"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10),
)
INGEST_EVENTS_TOTAL = Counter(
    "basispulse_ingest_events_total",
    "Ingested log events by authenticity and severity",
    ["authenticity", "severity"],
)
INCIDENTS_TOTAL = Counter(
    "basispulse_incidents_created_total",
    "Incidents created by severity and authenticity",
    ["severity", "authenticity"],
)
INCIDENTS_OPEN = Gauge(
    "basispulse_incidents_open",
    "Number of currently open incidents",
)
ANALYSIS_LATENCY = Histogram(
    "basispulse_incident_analysis_duration_seconds",
    "Time taken to produce an RCA report",
    buckets=(0.01, 0.05, 0.1, 0.25, 0.5, 1, 2.5, 5, 10, 30),
)
AI_INFERENCE_TOTAL = Counter(
    "basispulse_ai_inference_total",
    "AI inference attempts by method and outcome",
    ["method", "outcome"],
)
REMEDIATIONS_TOTAL = Counter(
    "basispulse_remediations_total",
    "Remediation executions by action and status",
    ["action", "status"],
)
DB_UP = Gauge("basispulse_database_up", "1 if the database answered SELECT 1 on last check")
