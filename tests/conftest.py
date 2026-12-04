"""Shared pytest fixtures.

Tests run against an isolated SQLite database — no Docker or PostgreSQL needed.
Set the env vars BEFORE importing the app (config is read at import time).
"""
from __future__ import annotations

import os
import sys
import tempfile

BACKEND = os.path.join(os.path.dirname(__file__), "..", "services", "backend")
sys.path.insert(0, os.path.abspath(BACKEND))

_tmpdb = tempfile.NamedTemporaryFile(prefix="basispulse-test-", suffix=".db", delete=False)
_tmpdb_path = _tmpdb.name
_tmpdb.close()

os.environ.update(
    {
        "DATABASE_URL": f"sqlite:///{_tmpdb_path}",
        "JWT_SECRET": "pytest-secret-pytest-secret-pytest-secret",
        "INGEST_SECRET": "pytest-ingest-secret",
        "SIM_INTERNAL_SECRET": "pytest-sim-secret",
        "BASISPULSE_ADMIN_PASSWORD": "test-admin-pass",
        "BASISPULSE_OPERATOR_PASSWORD": "test-operator-pass",
        "BASISPULSE_VIEWER_PASSWORD": "test-viewer-pass",
        "AI_ENABLED": "false",
        "APP_ENV": "development",
    }
)

import pytest
from app.main import app
from fastapi.testclient import TestClient


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def admin_headers(client):
    r = client.post("/api/v1/auth/login", json={"username": "admin", "password": "test-admin-pass"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def operator_headers(client):
    r = client.post("/api/v1/auth/login", json={"username": "operator", "password": "test-operator-pass"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="session")
def viewer_headers(client):
    r = client.post("/api/v1/auth/login", json={"username": "viewer", "password": "test-viewer-pass"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


INGEST_HEADERS = {"X-Ingest-Secret": "pytest-ingest-secret"}


def ingest_simulated_event(client, scenario_message: str, error_code: str, txn: str | None = "ST22", severity: str = "CRITICAL"):
    return client.post(
        "/api/v1/ingest",
        headers=INGEST_HEADERS,
        json={
            "source_service": "sap-workload-sim",
            "severity": severity,
            "authenticity": "SIMULATED_SAP_ERP_WORKLOAD",
            "transaction_code": txn,
            "error_code": error_code,
            "message": message if (message := scenario_message) else "",
            "payload": {"simulated": True},
        },
    )
