# Failure-injection tests

The API/unit/security suite runs without Docker (`python -m pytest tests -v`). The additional harness requires the Compose stack running from the repository root and `.env` populated.

## Automated harness

Run `scripts/windows/test.ps1` first. It creates `.venv-test` and installs the pinned dependencies, including `httpx`, so the harness does not depend on packages installed in system Python.

```powershell
$adminLine = Get-Content .env | Where-Object { $_.StartsWith("BASISPULSE_ADMIN_PASSWORD=") } | Select-Object -First 1
if (-not $adminLine) { throw "BASISPULSE_ADMIN_PASSWORD is missing from .env." }
$adminPassword = $adminLine.Substring($adminLine.IndexOf("=") + 1)
& .\.venv-test\Scripts\python.exe tests\failure-injection\failure_injection.py --password $adminPassword --docker
if ($LASTEXITCODE -ne 0) { throw "Failure-injection checks failed." }
```

The harness prints every check as `[PASS]` or `[FAIL]` and writes `tests/failure-injection/last-run.json` (ignored by Git). It does not delete volumes or user data. Its `finally` block attempts to start the simulator and PostgreSQL even if a check fails.

## Checks performed with `--docker`

| Check | Fault/action | Verification |
|---|---|---|
| Authentication | Login and protected route without a token | login is 200; missing token is 401 |
| Scenario injection | Inject simulated ST22 and SM37 events | API says `emitted=true`; incidents and RCA can be queried |
| Guarded remediation | Execute `VERIFY_DB` with admin approval | HTTP 200 and `EXECUTED` status |
| Simulator outage | Stop simulator container | backend remains available and database remains up |
| Simulator recovery | Restart simulator | Docker health becomes `healthy`; a new scenario is emitted through its API |
| PostgreSQL outage | Stop the DB container briefly | backend health endpoint remains reachable and reports `database: down` |
| PostgreSQL recovery | Start the same DB container and volume | DB health is `healthy`; backend reports `database: up` |
| Persistence | Fetch the pre-outage incident by ID | incident still exists after DB recovery; `pgdata` preserved it |

## Alloy -> Loki runtime proof

GitHub Actions runs `scripts/linux/verify-observability.sh` against a fresh disposable stack. It checks backend and simulator file sinks, injects a simulated event, and queries Loki to verify:

- backend stream `authenticity="GENUINE_LOCAL_INFRA"`
- simulator stream `authenticity="SIMULATED_SAP_ERP_WORKLOAD"`

Alloy reads the shared `applogs` volume read-only. The Docker socket is not mounted into any container.

For a manual run on the Windows laptop, use the PowerShell failure-injection command above after starting the Compose stack. Don't label checks as passed until you have their actual terminal output.
