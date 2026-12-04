# BasisPulse AI - Screenshot Guide (screenshots only)

Capture the nine screenshots below yourself with **Win+Shift+S** and save them in `evidence/screenshots/`. The login-page screenshot is intentionally omitted because the signed-in dashboard already demonstrates authentication. Do not edit or fabricate screenshots.

| # | File name | What to show |
|---|---|---|
| 1 | `01-preflight.png` | PowerShell preflight output ending in `Preflight PASSED.` Own-stack ports should say they are used by Docker and OK. |
| 2 | `02-start-services.png` | `start.ps1` service table and backend health line. |
| 3 | `03-docker-ps.png` | `docker compose --env-file .env ps` with service states. |
| 4 | `04-overview.png` | Signed-in Operations Overview: live totals, DB status, recent incidents and authenticity badges. |
| 5 | `05-demo-inject.png` | Controlled Demo Lab after successfully injecting `st22_tsv_tnew`. |
| 6 | `06-incident-rca.png` | Investigation & RCA report: inference method, root cause, evidence, runbook and troubleshooting steps. |
| 7 | `07-remediation-audit.png` | Remediation & Audit with an approved action and audit entries. |
| 8 | `08-grafana.png` | BasisPulse dashboard in Grafana with Prometheus panels and Loki log streams. |
| 9 | `09-tests.png` | Current `test.ps1` output with actual test count, Ruff result and Bandit summary. |

Take each screenshot with **Win+Shift+S**, drag around the relevant window, and save/rename it in `evidence/screenshots/`. Check that Windows has not added a duplicate `.png` extension.
