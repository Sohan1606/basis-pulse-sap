# Failure-injection tests (Tests 2-5)

These exercise fault handling against the **running** stack (they need Docker):

| Test | How to run | Expected |
|------|-----------|----------|
| 2 - Simulated ST22 dump | `python tests/failure-injection/failure_injection.py --password <admin> ` or Demo Lab button / `POST /api/v1/demo/scenarios/st22_tsv_tnew` | Labelled SIMULATED event ingested -> incident -> RCA with runbook RB-ST22-MEMORY |
| 3 - SM37 job failure | scenario `sm37_job_failed` | Incident with severity MAJOR, runbook RB-SM37-JOB |
| 4 - Simulator container down | `docker compose stop sap-workload-sim` | Backend stays healthy; on `docker compose start sap-workload-sim` it recovers; outage visible in logs/metrics. Run with `--docker` flag for automation. |
| 5 - Database outage | `docker compose stop db` | `/api/v1/health` reports `database: down` / status `degraded`; `docker compose start db` restores; no data loss (volume persists - Test 10) |
| 10 - Persistence | inject incident -> `docker compose restart backend` -> incident still listed | Data survives restarts via the `pgdata` volume |

Automated API-level portion:

```powershell
python tests/failure-injection/failure_injection.py --password "<BASISPULSE_ADMIN_PASSWORD from .env>" --docker
```

The harness writes `tests/failure-injection/last-run.json`. Do not fabricate
results - only paste real output into evidence.
