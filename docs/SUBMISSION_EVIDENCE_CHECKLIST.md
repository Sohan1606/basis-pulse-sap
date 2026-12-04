# BasisPulse AI - Submission Evidence Checklist

Maps each assessment requirement to a concrete, verifiable artifact in this repo. Capture screenshots yourself at runtime; `scripts/windows/collect-evidence.ps1` gathers the machine-generated evidence honestly.

| # | Assessment expectation | Where in this project | Evidence to submit |
|---|---|---|---|
| 1 | Linux infrastructure configuration | `scripts/linux/preflight.sh`, `ssh-audit.sh`, `system-audit.sh`; WSL2 Ubuntu 24.04 | `collect-evidence.ps1` -> `wsl-system-info.txt`, screenshots of script output |
| 2 | Secure connectivity | JWT+bcrypt auth, RBAC, Ed25519 ssh audit (manual hardening w/ rollback), localhost-only ports, internal-only DB/Loki | `tests/security/test_security.py` results, `docs/SECURITY.md` |
| 3 | Cloud & infrastructure engineering | Docker Compose multi-network stack, non-root, healthchecks, limits, volumes; honest cloud boundary doc | `docker compose ps` output, `docs/ARCHITECTURE.md`, `docs/QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md` |
| 4 | SAP environment exploration | Simulator with 8 SAP Basis scenarios + runbooks; boundary doc; free-offering research | Demo Lab screenshots, incident list with `SIMULATED_SAP_ERP_WORKLOAD` badges, `docs/SAP_INTEGRATION_BOUNDARY.md` |
| 5 | Docker & containerization | non-root app images, Compose networks/volumes/healthchecks/resource limits | `docker compose config`, CI image build and runtime jobs |
| 6 | API & database integration | 14 REST endpoints, OpenAPI docs, Postgres schema + Alembic, persistence tests | `/api/v1/docs` screenshot, `api-health.json`, Test 10 result |
| 7 | AI-assisted monitoring | 3-layer intelligence (rule engine / Ollama local / fallback), inference method exposed everywhere | RCA screenshot showing `DETERMINISTIC_FALLBACK` or `OLLAMA_LOCAL` |
| 8 | Automation & scripting | 9 PowerShell + 3 bash scripts, Makefile, failure-injection harness | script outputs in `evidence/logs/` |
| 9 | Security controls | See `docs/SECURITY.md`; Bandit/Ruff and Trivy filesystem + image scans in CI | `evidence/security-scans/`, current CI run/artifacts, Test 7/8/9 results |
| 10 | Testing, troubleshooting, docs | 33 pytest tests defined; separate Docker harness checks simulator/PostgreSQL outage and recovery; CI runtime job verifies Alloy/Loki logs | Current pytest output, runtime CI log, `tests/failure-injection/last-run.json`, docs |

## What to hand to Neha

1. **GitHub repo URL** - `https://github.com/Sohan1606/basis-pulse-sap` (after `push-github.ps1`)
2. **This ZIP** - `basis-pulse-sap.zip` (extracts to `basis-pulse-sap/`)
3. **Project overview** - README.md -Overview
4. **Architecture** - `docs/ARCHITECTURE.md` (Mermaid diagram)
5. **Execution logs** - `evidence/logs/<timestamp>/` from `collect-evidence.ps1` (docker ps, health JSON, metrics, pytest, bandit)
6. **Security test results** - pytest security suite + bandit/trivy outputs + CI run
7. **Screenshots** - the nine requested dashboard, demo, RCA, remediation, Grafana, and test screenshots in `evidence/screenshots/`. Capture manually; do not fabricate.
8. **Honest SAP statement** - `docs/SAP_INTEGRATION_BOUNDARY.md`: all SAP-style events are SIMULATED; no SAP license/tenant was provisioned; integration seam is ready.
9. **Question 4 evidence** - `docs/QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md` + your real Render/Vercel deployment URLs, logs, screenshots from previous projects (attach separately).

## Known limitations (state these honestly)

- No genuine SAP connectivity (by design, -0 budget); simulator is clearly labelled.
- Ollama layer is optional and off by default; deterministic RCA is the default path.
- Alloy tails backend and simulator application files from the shared `applogs` volume (read-only in Alloy). No container mounts the Docker socket; the CI runtime job checks both Loki authenticity labels.
- Frontend bundle is a single chunk (~660 kB min) - fine locally; code-splitting is a future improvement.
- Rate limiting is per-IP in-memory (single backend replica).
