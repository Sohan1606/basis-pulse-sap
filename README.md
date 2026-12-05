<div align="center">

# BasisPulse AI

### AI-Powered SAP Operations & Infrastructure Intelligence Platform

**Monitor. Investigate. Diagnose. Recover.**

[![repo](https://img.shields.io/badge/GitHub-Sohan1606%2Fbasis--pulse--sap-black?logo=github)](https://github.com/Sohan1606/basis-pulse-sap)
![local-first](https://img.shields.io/badge/local--first-yes-green)
![cost](https://img.shields.io/badge/cost-%E2%82%B90-brightgreen)
[![CI](https://github.com/Sohan1606/basis-pulse-sap/actions/workflows/ci.yml/badge.svg)](https://github.com/Sohan1606/basis-pulse-sap/actions/workflows/ci.yml)
![license](https://img.shields.io/badge/license-MIT-blue)

> A complete, working operations platform that runs **entirely on a laptop** - no cloud bills, no API keys, no SAP license - yet demonstrates the full lifecycle of modern SAP-style operations engineering: **monitor - investigate - diagnose - recover**.

</div>

---

## What I built (plain language)

Operations teams get flooded with SAP-style incidents - short dumps (ST22), failed background jobs (SM37), blocked RFC queues (SM58), HANA memory errors. Cloud AIOps tools solve this, but they cost money and send your logs to someone else's servers.

**BasisPulse AI is my answer:** a professional, local-first platform that does the whole job on my own machine:

1. **A simulator** generates realistic SAP-style incidents (clearly labelled `SIMULATED` - never fake-claimed as a real SAP system).
2. **A FastAPI backend + PostgreSQL** ingests the events, classifies them with a deterministic rule engine, correlates related incidents, and writes a structured **root-cause analysis report** with runbook steps.
3. **An optional local AI layer** (Ollama, `qwen2.5:3b`, on my RTX 4060) can enrich the RCA - with automatic fallback if it's off. Every report shows which engine produced it.
4. **Guarded remediation:** only 5 allow-listed actions exist, they need an operator/admin role **and** an explicit approval click, and every action is recorded in an **audit trail** with before/after state. The AI can never execute anything.
5. **A React + TypeScript dashboard** (8 pages, dark enterprise UI) shows live incidents, RCA, logs, infrastructure health, remediation and config - every number from a real API call.
6. **Real observability:** Prometheus scrapes live `/metrics`; Grafana Alloy 1.22 waits for healthy backend and simulator file sinks before tailing their files from a shared read-only volume and shipping them to Loki with explicit authenticity labels. The versioned volume avoids reusing a legacy root-owned log volume. No Docker socket is mounted.
7. **Security built in:** JWT + bcrypt auth, RBAC (admin/operator/viewer), rate limiting, CORS restrictions, non-root containers, internal-only database, localhost-only ports, prompt-injection resistance tests, and CI that runs ruff + pytest + bandit + Trivy on every push.

## Verification - run against the current commit

This repository includes automated checks, but **a previous pass is not a result for a newer commit**. Use the live [GitHub Actions page](https://github.com/Sohan1606/basis-pulse-sap/actions) and rerun the local commands below when evaluating this version.

| Area | Verification command / workflow | Evidence produced |
|---|---|---|
| Python unit, API and security tests | `python -m pytest tests -v` or `scripts/windows/test.ps1` | current pytest output |
| Lint and Python security | `ruff check services/backend services/sap-workload-sim tests`; `bandit -r services/backend/app services/sap-workload-sim/app` | current Ruff and Bandit reports |
| Trivy dependency / secret / misconfiguration scan | GitHub Actions Trivy jobs | full filesystem and image reports; fixable Critical/High findings fail CI; see `docs/TRIVY_FINDINGS.md` for unfixed-finding policy |
| Compose validation and builds | `docker compose --env-file .env config --quiet`; GitHub Actions compose job | validation and image build logs |
| Runtime observability | GitHub Actions `runtime-observability` or `bash scripts/linux/verify-observability.sh` on Docker | checks that backend and simulator log files reach Loki with the intended authenticity labels |
| Failure injection | Windows after `test.ps1`: `.venv-test\Scripts\python.exe tests\failure-injection\failure_injection.py --password <admin-password> --docker` | simulator outage, PostgreSQL outage/recovery, service health and incident persistence checks |

The committed `evidence/` directory contains artifacts from the Windows run at its recorded timestamp. Refresh it after testing a newer commit; do not present older evidence as verification of new changes.

## Quick start (Windows PowerShell, 3 commands)

```powershell
.\scripts\windows\preflight.ps1   # check prerequisites (Windows 11, WSL2, Docker Desktop, Git)
.\scripts\windows\setup.ps1       # generate .env secrets (printed once - save them)
.\scripts\windows\start.ps1       # build + start all 8 services, prints URLs
# Dashboard: http://localhost:8080  (admin + password from setup)  |  API docs: http://localhost:8000/api/v1/docs
# Grafana:   http://localhost:3000  |  Prometheus: http://localhost:9090
```

Then: **Controlled Demo Lab - Inject `st22_tsv_tnew` - open the incident - Run RCA analysis - Remediation & Audit - approve VERIFY_DB**.

- Repo: `https://github.com/Sohan1606/basis-pulse-sap`
- ZIP deliverable: `basis-pulse-sap.zip` (extracts to `basis-pulse-sap/`)
- Built for: Windows 11 + WSL2 Ubuntu 24.04 + Docker Desktop (developed on HP OMEN 16, i7-14650HX, RTX 4060 8 GB, 16 GB RAM)

---

## 1. Problem statement

Operations teams drowning in SAP-style incidents (ST22 dumps, SM37 job failures, SM58 tRFC blocks, HANA memory pressure) need fast, trustworthy triage. Cloud AIOps tools cost money and send your logs off-box. BasisPulse AI shows that a **fully local** platform can ingest events, classify them deterministically, correlate them, produce an explainable RCA, and apply only **safe, human-approved** fixes - with a hard guarantee that simulated demo data is never presented as a real SAP system.

## 2. Features

- Real observability pipeline: **Prometheus** (metrics) + **Grafana Alloy 1.22 -> Loki** (backend/simulator file logs, no Docker socket) + **Grafana OSS** (provisioned dashboard)
- 14 REST endpoints with OpenAPI docs, JWT auth, RBAC (ADMIN/OPERATOR/VIEWER), rate limiting, audit trail
- SAP-style **workload simulator** with 9 injectable scenarios (ST22 x3, SM37, SM58, HANA memory, DB connectivity, service availability, prompt-injection probe) - always labelled `SIMULATED_SAP_ERP_WORKLOAD`
- **3-layer intelligence:** deterministic rule engine -> optional local Ollama (`qwen2.5:3b`) -> automatic fallback; inference method always displayed
- **Guarded remediation:** allow-listed actions only, explicit approval, before/after state, audit events
- React + TypeScript dashboard: 8 pages, dark enterprise UI, every value from a live endpoint
- Automated unit/integration/security tests that run **without Docker**; separate failure-injection harness for simulator and PostgreSQL outage/recovery
- DevSecOps CI: Ruff -> pytest -> Bandit -> Trivy filesystem and image scans -> Compose validation/build -> runtime Loki and failure-injection checks
- 9 PowerShell + 3 bash automation scripts

## 3. Architecture

```mermaid
flowchart LR
    subgraph App network
        FE[Frontend nginx+React :8080] --> BE[Backend FastAPI :8000]
        SIM[sap-workload-sim SIMULATED] -->|ingest| BE
        BE --> DB[(PostgreSQL internal-only)]
    end
    subgraph Monitoring network
        BE -->|scrape /metrics| PROM[Prometheus :9090]
        SIM -->|scrape /metrics| PROM
        ALLOY[Alloy] -->|logs| LOKI[Loki]
        GRAF[Grafana :3000] --> PROM
        GRAF --> LOKI
    end
    BE -. optional .-> OLLAMA[Ollama on Windows host]
```

Full detail: [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md). Security model: [docs/SECURITY.md](docs/SECURITY.md). Genuine-vs-simulated SAP boundary: [docs/SAP_INTEGRATION_BOUNDARY.md](docs/SAP_INTEGRATION_BOUNDARY.md).

## 4. Technology stack

| Layer | Tech |
|---|---|
| Backend | Python 3.12, FastAPI, SQLAlchemy 2, Alembic, Pydantic, PyJWT, bcrypt, slowapi, prometheus-client, httpx |
| Simulator | Python 3.12, FastAPI, prometheus-client |
| Frontend | React 18, TypeScript, Vite, React Router 7, axios, recharts, lucide-react, nginx-unprivileged 1.31.7 |
| Data | PostgreSQL 16 (volume `pgdata`, no published port) |
| Observability | Prometheus 2.55, Loki 3.3, Grafana Alloy 1.22 (file-based app logs; no Docker socket), Grafana OSS 11.4, nginx-unprivileged 1.31.7 |
| AI (optional) | Ollama native on Windows, `qwen2.5:3b` (fits 8 GB VRAM) |
| Automation | PowerShell 5.1+ scripts, bash scripts, Makefile, GitHub Actions |

All dependencies pinned; everything free/open-source; **no paid APIs, no credit card, no auto model downloads**.

## 5. Repository structure

```
basis-pulse-sap/
--- README.md  LICENSE  .gitignore  .env.example  pyproject.toml  pytest.ini
--- docker-compose.yml  Makefile
--- scripts/windows/   preflight setup start stop test reset-demo collect-evidence push-github enable-ai (.ps1)
--- scripts/linux/     preflight.sh  ssh-audit.sh  system-audit.sh
--- services/backend/  FastAPI app + Alembic + Dockerfile + requirements.txt
--- services/sap-workload-sim/  simulator + Dockerfile
--- services/frontend/ React+TS+Vite + nginx + Dockerfile
--- monitoring/        alloy/ loki/ prometheus/ grafana/ (provisioning + dashboard)
--- tests/             unit/ integration/ security/ failure-injection/
--- .github/workflows/ ci.yml
--- docs/              ARCHITECTURE SECURITY SAP_INTEGRATION_BOUNDARY TRIVY_FINDINGS
-                      QUESTION_4_CLOUD_PROVISIONING_EVIDENCE TROUBLESHOOTING_LOG
-                      TECHNICAL_DECISIONS R3_TECHNICAL_DEFENCE SUBMISSION_EVIDENCE_CHECKLIST SCREENSHOTS_GUIDE
--- evidence/          logs/ screenshots/ security-scans/ (populated at runtime)
```

## 6. Installation & exact execution (Windows PowerShell)

```powershell
# 0. Extract the ZIP and open PowerShell in the project folder
Expand-Archive .\basis-pulse-sap.zip -DestinationPath .
cd .\basis-pulse-sap

# 1. Prerequisites: Windows 11, WSL2 + Ubuntu 24.04, Docker Desktop (WSL2 backend), Git, Python 3.11+
#    Install missing pieces:
#    wsl --install -d Ubuntu-24.04
#    Docker Desktop: https://www.docker.com/products/docker-desktop/
#    Git: https://git-scm.com/download/win   |   Python: https://python.org

# 2. Check the environment
.\scripts\windows\preflight.ps1

# 3. Generate .env with random secrets (prints credentials ONCE - save them; never overwrites existing .env)
.\scripts\windows\setup.ps1

# 4. Build images and start everything (first run takes a few minutes), waits for health, prints URLs
.\scripts\windows\start.ps1

# 5. Open the dashboard
#    http://localhost:8080   -> sign in as 'admin' with BASISPULSE_ADMIN_PASSWORD from .env
#    API docs:  http://localhost:8000/api/v1/docs
#    Grafana:   http://localhost:3000  (admin / GF_SECURITY_ADMIN_PASSWORD)
#    Prometheus: http://localhost:9090

# 6. Run the test suite (pytest + ruff + bandit; no Docker needed)
.\scripts\windows\test.ps1

# 7. Failure-injection demos (with the stack running; test.ps1 created .venv-test)
$adminLine = Get-Content .env | Where-Object { $_.StartsWith("BASISPULSE_ADMIN_PASSWORD=") } | Select-Object -First 1
if (-not $adminLine) { throw "BASISPULSE_ADMIN_PASSWORD is missing from .env." }
$adminPassword = $adminLine.Substring($adminLine.IndexOf("=") + 1)
& .\.venv-test\Scripts\python.exe tests\failure-injection\failure_injection.py --password $adminPassword --docker
if ($LASTEXITCODE -ne 0) { throw "Failure-injection checks failed." }
#    or click "Inject scenario" in the dashboard's Controlled Demo Lab

# 8. Optional local AI (Layer 2): install Ollama on Windows, pull the model MANUALLY, enable, restart
#    winget install Ollama.Ollama
#    ollama pull qwen2.5:3b
#    set AI_ENABLED=true in .env ; .\scripts\windows\start.ps1 -NoBuild equivalent: docker compose --env-file .env up -d backend

# 9. Collect real evidence (never fabricated)
.\scripts\windows\collect-evidence.ps1

# 10. Reset demo state (closes only SIMULATED incidents)
.\scripts\windows\reset-demo.ps1

# 11. Stop safely (keeps the database volume - incidents persist)
.\scripts\windows\stop.ps1
#    .
scripts\windows\stop.ps1 -PurgeVolumes   # ONLY if you want to delete all data (asks for PURGE)
```

WSL-side Linux evidence (run inside WSL):

```bash
wsl -d Ubuntu-24.04 -- bash basis-pulse-sap/scripts/linux/preflight.sh
wsl -d Ubuntu-24.04 -- bash basis-pulse-sap/scripts/linux/system-audit.sh
wsl -d Ubuntu-24.04 -- bash basis-pulse-sap/scripts/linux/ssh-audit.sh
```

## 7. API summary

| Method | Endpoint | Auth | Purpose |
|---|---|---|---|
| GET | `/api/v1/health` | public | service + DB + AI status |
| POST | `/api/v1/auth/login` | public | JWT issue |
| GET | `/api/v1/overview` | user | dashboard aggregates |
| GET/POST | `/api/v1/incidents`, `/api/v1/incidents/{id}` | user | list / detail |
| POST | `/api/v1/ingest` | X-Ingest-Secret | event ingest (validates authenticity) |
| POST | `/api/v1/incidents/{id}/analyze` | user | RCA (Ollama or deterministic) |
| POST | `/api/v1/incidents/{id}/remediate` | operator+ | guarded remediation (approve=true) |
| GET | `/api/v1/runbooks` | user | troubleshooting runbooks |
| GET | `/api/v1/audit` | admin | audit trail |
| GET/POST | `/api/v1/demo/scenarios[/...]`, `/api/v1/demo/reset` | operator+ | demo lab |
| GET | `/api/v1/config` | user | non-secret runtime config |
| GET | `/metrics` | public | Prometheus metrics |

## 8. Optional local AI (one command - great for demos/internship interviews)

The platform works fully without AI (deterministic rule engine). To add a **local LLM** (Ollama on your GPU, free, offline):

```powershell
.\scripts\windows\enable-ai.ps1     # pulls qwen2.5:3b once, sets AI_ENABLED=true, restarts backend, verifies
```

Then run any incident analysis - the RCA report will show `inference_method: OLLAMA_LOCAL` instead of `DETERMINISTIC_FALLBACK`. See [docs/AI_LAYER.md](docs/AI_LAYER.md) for the safety design (structured JSON only, log text treated as untrusted, LLM output never executed).

## 9. Testing

```powershell
.\scripts\windows\test.ps1          # full suite into evidence/
python -m pytest tests -v            # if you already have a venv with requirements installed
```

The current suite contains 33 unit/integration/security tests. The Docker failure-injection harness checks simulator and PostgreSQL outage/recovery and incident persistence. The Actions runtime job starts the complete stack and verifies Loki receives backend and simulated workload logs with correct authenticity labels. Check the current Actions run and regenerate local evidence for the commit under review; older results are not proof for new code.

## 10. GitHub push (exact commands)

```powershell
cd basis-pulse-sap
.\scripts\windows\push-github.ps1                 # uses gh CLI if installed; guards against committing secrets
# Manual alternative:
#   1. Create repo 'basis-pulse-sap' at https://github.com/new (empty, no README)
#   2. git init ; git branch -M main ; git add -A
#      git commit -m "BasisPulse AI v1.0.0 - local-first SAP-ops intelligence platform"
#   3. git remote add origin https://github.com/Sohan1606/basis-pulse-sap.git
#   4. git push -u origin main
#   5. Verify: https://github.com/Sohan1606/basis-pulse-sap  and  git ls-remote origin
```

## 11. Troubleshooting

See [docs/TROUBLESHOOTING_LOG.md](docs/TROUBLESHOOTING_LOG.md) - includes real issues hit during this build (mount shadowing of `/api/v1/health`, duplicate index, audit dict binding) plus a runtime symptom table.

## 12. Screenshots to capture (manually, for submission)

1. `preflight.ps1` output  2. `start.ps1` service table + URLs  3. `docker compose ps`  4. Operations Overview with real numbers  5. Demo Lab inject -> Incident appears with **SIMULATED** badge  6. Investigation page with RCA + inference method  7. Remediation approval + audit trail  8. Grafana dashboard with Prometheus panels + Loki logs  9. Current pytest/Ruff/Bandit output. See `docs/SCREENSHOTS_GUIDE.md` for filenames; login screenshot is intentionally omitted.

## 13. Known limitations

- No genuine SAP connectivity (-0 constraint); all SAP-style events are explicitly simulated - see `docs/SAP_INTEGRATION_BOUNDARY.md`.
- Ollama layer optional/off by default; deterministic engine is the default.
- Single-replica rate limiting (in-memory per IP).
- Frontend ships one JS chunk (~660 kB min); code-splitting is future work.

## 14. Assessment evidence & honesty statements (for the VEGAH review)

Everything the assessment asks to see, and where it lives:

| Item | Location |
|---|---|
| Question 4 - cloud provisioning evidence (honest: Render/Vercel app deployments from previous projects vs. SAP workload provisioning; what evidence to collect; why local != SAP provisioning) | [docs/QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md](docs/QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md) + your real Render/Vercel URLs, deploy logs and screenshots from previous projects (attach separately) |
| Genuine vs simulated SAP boundary (nothing here is a real SAP system; all SAP-style events are labelled SIMULATED_SAP_ERP_WORKLOAD) | [docs/SAP_INTEGRATION_BOUNDARY.md](docs/SAP_INTEGRATION_BOUNDARY.md) |
| Architecture (Mermaid diagram) | [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) |
| Security controls | [docs/SECURITY.md](docs/SECURITY.md) |
| Technical decisions | [docs/TECHNICAL_DECISIONS.md](docs/TECHNICAL_DECISIONS.md) |
| Viva / R3 technical defence prep | [docs/R3_TECHNICAL_DEFENCE.md](docs/R3_TECHNICAL_DEFENCE.md) |
| Real troubleshooting log (issues actually hit during the build) | [docs/TROUBLESHOOTING_LOG.md](docs/TROUBLESHOOTING_LOG.md) |
| Submission evidence checklist (maps outputs to requirements) | [docs/SUBMISSION_EVIDENCE_CHECKLIST.md](docs/SUBMISSION_EVIDENCE_CHECKLIST.md) |
| Screenshot capture guide | [docs/SCREENSHOTS_GUIDE.md](docs/SCREENSHOTS_GUIDE.md) |
| Optional local AI layer (Ollama, one command) | [docs/AI_LAYER.md](docs/AI_LAYER.md) + `scripts/windows/enable-ai.ps1` |
| Runtime evidence (docker ps, health JSON, metrics, API dumps, Bandit/Ruff, screenshots) | `evidence/logs/`, `evidence/security-scans/`, `evidence/screenshots/` (attach the folder separately; refresh for the commit being submitted) |
| Trivy review | [docs/TRIVY_FINDINGS.md](docs/TRIVY_FINDINGS.md) records scan scope, fixed findings, and what remains to verify |

## 15. License

MIT - see [LICENSE](LICENSE).
