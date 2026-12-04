# BasisPulse AI - Screenshot Guide (item 3 of the submission)

Capture these 10 screenshots yourself (Win+Shift+S) and save into `evidence/screenshots/` with these exact names.
Never edit or fabricate them - they must show the real running app.

| # | File | What to capture | How |
|---|------|-----------------|-----|
| 1 | `01-preflight.png` | `preflight.ps1` output, all `[OK]`, "Preflight PASSED." | PowerShell window |
| 2 | `02-start-services.png` | `start.ps1` final table: 8 containers running/healthy + health line `status=ok database=up` + URLs | PowerShell window |
| 3 | `03-docker-ps.png` | `docker compose --env-file .env ps` table | PowerShell window |
| 4 | `04-login.png` | Dashboard login page | http://localhost:8080/login |
| 5 | `05-overview.png` | Operations Overview with real numbers + recent incidents + SIMULATED badges | http://localhost:8080 after login |
| 6 | `06-demo-inject.png` | Controlled Demo Lab after injecting a scenario (success message) | click Inject on `st22_tsv_tnew` |
| 7 | `07-incident-rca.png` | Investigation & RCA page: RCA report, inference method badge, runbook codes, steps | open the incident, Run RCA analysis |
| 8 | `08-remediation-audit.png` | Remediation & Audit: approved action EXECUTED + audit trail rows (SUCCESS/DENIED) | execute VERIFY_DB with approval |
| 9 | `09-grafana.png` | Grafana "BasisPulse AI - Operations Overview": Prometheus panels with real data + Loki log panels | http://localhost:3000, admin / your GF password, Dashboards > BasisPulse AI |
| 10 | `10-tests.png` | `test.ps1` output ending `32 passed` (or 33) + ruff "All checks passed" + bandit 0 issues + `pytest=0 ruff=0 bandit=0` | PowerShell window |

Optional bonus: `11-ollama-local.png` - RCA report showing `OLLAMA_LOCAL` after running `.\scripts\windows\enable-ai.ps1`.

After capturing: `git add evidence/screenshots` is NOT needed (gitignored) - just keep the folder for submission alongside the repo.
