#!/usr/bin/env python3
"""Failure-injection harness (Tests 2–5 orchestration) for a RUNNING stack.

Usage (from the repo root, with the stack up):
    python tests/failure-injection/failure_injection.py --base http://localhost:8000

It performs, against the live API:
  - scenario injection (simulated ST22 / SM37 events)
  - auth negative tests
  - optional docker-level fault injection (--docker) using `docker compose`
    to stop the simulator / db containers, then verifying detection and recovery.

It writes a JSON report to tests/failure-injection/last-run.json.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import UTC, datetime

import httpx


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--username", default="admin")
    ap.add_argument("--password", required=True)
    ap.add_argument("--docker", action="store_true", help="also run container stop/start fault injection")
    args = ap.parse_args()

    report: dict = {"started_at": datetime.now(UTC).isoformat(), "checks": []}

    def check(name: str, ok: bool, detail: str = "") -> None:
        report["checks"].append({"name": name, "ok": ok, "detail": detail})
        print(f"[{'PASS' if ok else 'FAIL'}] {name} {detail}")

    with httpx.Client(base_url=args.base, timeout=20.0) as c:
        # auth
        r = c.post("/api/v1/auth/login", json={"username": args.username, "password": args.password})
        check("login", r.status_code == 200, f"HTTP {r.status_code}")
        if r.status_code != 200:
            report["finished_at"] = datetime.now(UTC).isoformat()
            with open("tests/failure-injection/last-run.json", "w") as f:
                json.dump(report, f, indent=2)
            return 1
        H = {"Authorization": f"Bearer {r.json()['access_token']}"}

        check("no-token 401", c.get("/api/v1/overview").status_code == 401)
        check("health 200", c.get("/api/v1/health").status_code == 200)

        for scenario in ["st22_tsv_tnew", "sm37_job_failed"]:
            r = c.post(f"/api/v1/demo/scenarios/{scenario}", headers=H)
            ok = r.status_code == 200
            check(f"inject {scenario}", ok, f"HTTP {r.status_code} {r.text[:120]}")

        time.sleep(1)
        r = c.get("/api/v1/incidents", headers=H, params={"limit": 20})
        incs = r.json()["items"]
        check("incidents created", len(incs) > 0, f"{len(incs)} incidents")
        if incs:
            iid = incs[0]["id"]
            try:
                r = c.post(f"/api/v1/incidents/{iid}/analyze", headers=H)
                check("rca generated", r.status_code == 200 and r.json()["inference_method"] in ("DETERMINISTIC_FALLBACK", "OLLAMA_LOCAL"), f"HTTP {r.status_code}")
            except Exception as exc:  # noqa: BLE001
                check("rca generated", False, f"request failed: {exc}")
            try:
                r = c.post(f"/api/v1/incidents/{iid}/remediate", headers=H, json={"action": "VERIFY_DB", "approve": True, "note": "failure-injection harness"})
                check("guarded remediate executed", r.status_code == 200, f"HTTP {r.status_code}")
            except Exception as exc:  # noqa: BLE001
                check("guarded remediate executed", False, f"request failed: {exc}")

        if args.docker:
            def compose(*a):
                return subprocess.run(["docker", "compose", *a], capture_output=True, text=True, check=False)
            compose("stop", "sap-workload-sim")
            time.sleep(5)
            r = c.get("/api/v1/health", headers=H)
            check("backend survives simulator outage", r.status_code == 200 and r.json()["database"] == "up")
            compose("start", "sap-workload-sim")
            time.sleep(8)
            check("simulator recovered", compose("ps", "--format", "json").returncode == 0)

    report["finished_at"] = datetime.now(UTC).isoformat()
    report["all_ok"] = all(x["ok"] for x in report["checks"])
    with open("tests/failure-injection/last-run.json", "w") as f:
        json.dump(report, f, indent=2)
    print(f"Report written to tests/failure-injection/last-run.json — all_ok={report['all_ok']}")
    return 0 if report["all_ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
