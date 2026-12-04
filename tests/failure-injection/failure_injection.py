#!/usr/bin/env python3
"""Failure-injection harness for a running BasisPulse AI stack.

Usage from the repository root:
    python tests/failure-injection/failure_injection.py --password <admin-password> --docker

With --docker, the harness stops and restores the simulator and PostgreSQL,
checks their health after recovery, and verifies that an incident persists.
Both services are restarted in a finally block even if a check fails.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path

import httpx

REPORT_PATH = Path("tests/failure-injection/last-run.json")


def _compose(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["docker", "compose", "--env-file", ".env", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def _container_healthy(name: str) -> bool:
    result = subprocess.run(
        ["docker", "inspect", "--format", "{{.State.Health.Status}}", name],
        capture_output=True,
        text=True,
        check=False,
    )
    return result.returncode == 0 and result.stdout.strip() == "healthy"


def _wait_container_healthy(name: str, timeout: int = 90) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if _container_healthy(name):
            return True
        time.sleep(2)
    return False


def _wait_database_state(client: httpx.Client, headers: dict[str, str], expected: str, timeout: int) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            response = client.get("/api/v1/health", headers=headers)
            if response.status_code == 200 and response.json().get("database") == expected:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(2)
    return False


def _write_report(report: dict) -> int:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    report["finished_at"] = datetime.now(UTC).isoformat()
    report["all_ok"] = all(item["ok"] for item in report["checks"])
    REPORT_PATH.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(f"Report written to {REPORT_PATH} - all_ok={report['all_ok']}")
    return 0 if report["all_ok"] else 1


def _run_container_faults(
    client: httpx.Client,
    headers: dict[str, str],
    incident_id: str | None,
    check: Callable[[str, bool, str], None],
) -> None:
    try:
        stopped = _compose("stop", "--timeout", "1", "sap-workload-sim")
        check("stop simulator container", stopped.returncode == 0, stopped.stderr[-200:])
        time.sleep(3)
        try:
            response = client.get("/api/v1/health", headers=headers)
            backend_ok = response.status_code == 200 and response.json().get("database") == "up"
            check("backend survives simulator outage", backend_ok, f"HTTP {response.status_code}")
        except httpx.HTTPError as exc:
            check("backend survives simulator outage", False, str(exc))

        started = _compose("start", "sap-workload-sim")
        sim_healthy = started.returncode == 0 and _wait_container_healthy("basispulse-sim")
        check("simulator healthcheck healthy after recovery", sim_healthy)
        try:
            response = client.post("/api/v1/demo/scenarios/st22_timeout", headers=headers)
            emitted = response.status_code == 200 and response.json().get("emitted") is True
            check("simulator API emits after recovery", emitted, f"HTTP {response.status_code}")
        except httpx.HTTPError as exc:
            check("simulator API emits after recovery", False, str(exc))

        stopped = _compose("stop", "--timeout", "1", "db")
        db_stopped = stopped.returncode == 0
        check("stop PostgreSQL container", db_stopped, stopped.stderr[-200:])
        if db_stopped:
            detected = _wait_database_state(client, headers, "down", timeout=30)
            check("backend reports PostgreSQL outage", detected)

            started = _compose("start", "db")
            db_container_healthy = started.returncode == 0 and _wait_container_healthy("basispulse-db")
            db_api_recovered = _wait_database_state(client, headers, "up", timeout=90)
            check(
                "PostgreSQL and backend health recovered",
                db_container_healthy and db_api_recovered,
                f"container_healthy={db_container_healthy} api_database_up={db_api_recovered}",
            )
            if incident_id and db_api_recovered:
                persisted = client.get(f"/api/v1/incidents/{incident_id}", headers=headers)
                check("incident persisted across database restart", persisted.status_code == 200)
    finally:
        # Safety net: restore both services even if a check fails.
        _compose("start", "db")
        _compose("start", "sap-workload-sim")
        _wait_container_healthy("basispulse-db", timeout=90)
        _wait_container_healthy("basispulse-sim", timeout=90)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://localhost:8000")
    parser.add_argument("--username", default="admin")
    parser.add_argument("--password", required=True)
    parser.add_argument("--docker", action="store_true", help="run simulator and PostgreSQL stop/recovery tests")
    args = parser.parse_args()

    report: dict = {"started_at": datetime.now(UTC).isoformat(), "checks": []}

    def check(name: str, ok: bool, detail: str = "") -> None:
        report["checks"].append({"name": name, "ok": ok, "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")

    try:
        with httpx.Client(base_url=args.base, timeout=20.0) as client:
            login = client.post(
                "/api/v1/auth/login",
                json={"username": args.username, "password": args.password},
            )
            check("login", login.status_code == 200, f"HTTP {login.status_code}")
            if login.status_code != 200:
                return _write_report(report)
            headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

            check("no-token returns 401", client.get("/api/v1/overview").status_code == 401)
            check("health returns 200", client.get("/api/v1/health").status_code == 200)

            for scenario in ("st22_tsv_tnew", "sm37_job_failed"):
                try:
                    response = client.post(f"/api/v1/demo/scenarios/{scenario}", headers=headers)
                    emitted = response.status_code == 200 and response.json().get("emitted") is True
                    check(f"inject {scenario}", emitted, f"HTTP {response.status_code}")
                except httpx.HTTPError as exc:
                    check(f"inject {scenario}", False, f"request failed: {exc}")

            time.sleep(1)
            response = client.get("/api/v1/incidents", headers=headers, params={"limit": 20})
            incidents = response.json().get("items", []) if response.status_code == 200 else []
            check("incidents created", bool(incidents), f"{len(incidents)} incident(s)")
            incident_id = incidents[0]["id"] if incidents else None

            if incident_id:
                try:
                    analysis = client.post(f"/api/v1/incidents/{incident_id}/analyze", headers=headers)
                    ok = analysis.status_code == 200 and analysis.json().get("inference_method") in (
                        "DETERMINISTIC_FALLBACK",
                        "OLLAMA_LOCAL",
                    )
                    check("RCA generated", ok, f"HTTP {analysis.status_code}")
                except httpx.HTTPError as exc:
                    check("RCA generated", False, f"request failed: {exc}")
                try:
                    remediation = client.post(
                        f"/api/v1/incidents/{incident_id}/remediate",
                        headers=headers,
                        json={"action": "VERIFY_DB", "approve": True, "note": "failure-injection harness"},
                    )
                    ok = remediation.status_code == 200 and remediation.json().get("remediation", {}).get("status") == "EXECUTED"
                    check("guarded remediation executed", ok, f"HTTP {remediation.status_code}")
                except httpx.HTTPError as exc:
                    check("guarded remediation executed", False, f"request failed: {exc}")

            if args.docker:
                _run_container_faults(client, headers, incident_id, check)
    except (httpx.HTTPError, OSError, subprocess.SubprocessError) as exc:
        check("harness completed without an unexpected exception", False, str(exc))

    return _write_report(report)


if __name__ == "__main__":
    sys.exit(main())
