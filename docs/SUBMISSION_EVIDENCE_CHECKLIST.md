# BasisPulse AI - Submission Evidence Checklist

Maps each assessment requirement to a concrete, verifiable artifact in this repo. Capture screenshots yourself at runtime; `scripts/windows/collect-evidence.ps1` gathers the machine-generated evidence honestly.

| # | Assessment expectation | Where in this project | Evidence to submit |
|---|---|---|---|
| 1 | Linux infrastructure configuration | `scripts/linux/preflight.sh`, `ssh-audit.sh`, `system-audit.sh`; WSL2 Ubuntu 24.04 | `collect-evidence.ps1` -> `wsl-system-info.txt`, screenshots of script output |
| 2 | Secure connectivity | JWT+bcrypt auth, RBAC, Ed25519 ssh audit (manual hardening w/ rollback), localhost-only ports, internal-only DB/Loki | `tests/security/test_security.py` results, `docs/SECURITY.md` |
| 3 | Cloud & infrastructure engineering | Docker Compose multi-network stack, non-root, healthchecks, limits, volumes; honest cloud boundary doc | `docker compose ps` output, `docs/ARCHITECTURE.md`, `docs/QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md` |
| 4 | SAP environment exploration | Simulator with 8 SAP Basis scenarios + runbooks; boundary doc; free-offering research | Demo Lab screenshots, incident list with `SIMULATED_SAP_ERP_WORKLOAD` badges, `docs/SAP_INTEGRATION_BOUNDARY.md` |
| 5 | Docker & containerization | 4 Dockerfiles (non-root), compose with networks/volumes/healthchecks/limits | `docker compose config`, CI build job |
| 6 | API & database integration | 14 REST endpoints, OpenAPI docs, Postgres schema + Alembic, persistence tests | `/api/v1/docs` screenshot, `api-health.json`, Test 10 result |
| 7 | AI-assisted monitoring | 3-layer intelligence (rule engine / Ollama local / fallback), inference method exposed everywhere | RCA screenshot showing `DETERMINISTIC_FALLBACK` or `OLLAMA_LOCAL` |
| 8 | Automation & scripting | 8 PowerShell + 3 bash scripts, Makefile, failure-injection harness | script outputs in `evidence/logs/` |
| 9 | Security controls | See `docs/SECURITY.md` control table; bandit+trivy+ruff in CI | `evidence/security-scans/`, CI run link, Test 7/8/9 results |
| 10 | Testing, troubleshooting, docs | 32 pytest tests (unit/integration/security), failure-injection tests 2-10, 8 docs | `pytest-output.txt`, `tests/failure-injection/last-run.json`, docs |

## What to hand to Neha

1. **GitHub repo URL** - `https://github.com/Sohan1606/basis-pulse-sap` (after `push-github.ps1`)
2. **This ZIP** - `basis-pulse-sap.zip` (extracts to `basis-pulse-sap/`)
3. **Project overview** - README.md -Overview
4. **Architecture** - `docs/ARCHITECTURE.md` (Mermaid diagram)
5. **Execution logs** - `evidence/logs/<timestamp>/` from `collect-evidence.ps1` (docker ps, health JSON, metrics, pytest, bandit)
6. **Security test results** - pytest security suite + bandit/trivy outputs + CI run
7. **Screenshots** - Dashboard (all 8 pages), Grafana dashboard with real Loki/Prometheus data, Demo Lab injection -> incident -> RCA -> guarded remediation flow. Capture manually; do not fabricate.
8. **Demo video** - record: preflight -> setup -> start -> login -> inject ST22 scenario -> analyze (show inference method) -> approve remediation -> audit trail -> Grafana logs -> stop. ~5-8 min.
9. **Honest SAP statement** - `docs/SAP_INTEGRATION_BOUNDARY.md`: all SAP-style events are SIMULATED; no SAP license/tenant was provisioned; integration seam is ready.
10. **Question 4 evidence** - `docs/QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md` + your real Render/Vercel deployment URLs, logs, screenshots from previous projects.

## Known limitations (state these honestly)

- No genuine SAP connectivity (by design, -0 budget); simulator is clearly labelled.
- Ollama layer is optional and off by default; deterministic RCA is the default path.
- Alloy log collection relies on the Docker socket (read-only, collector-only) - on Docker Desktop this works; on rootless Docker use the file-based fallback noted in `monitoring/alloy/config.alloy` comments.
- Frontend bundle is a single chunk (~660 kB min) - fine locally; code-splitting is a future improvement.
- Rate limiting is per-IP in-memory (single backend replica).
