# BasisPulse AI - Architecture

**AI-Powered SAP Operations and Infrastructure Intelligence Platform**
Tagline: **Monitor. Investigate. Diagnose. Recover.**

## High-level architecture

```mermaid
flowchart TB
    subgraph HOST["Windows 11 laptop (HP OMEN 16)"]
        OLLAMA["Ollama (optional, native Windows)<br/>qwen2.5:3b on RTX 4060 - Layer 2 AI<br/>model downloaded MANUALLY, never auto"]
        subgraph DOCKER["Docker Desktop (WSL2 backend)"]
            subgraph APP["network: basispulse_app"]
                FE["frontend (nginx + React/TS/Vite)<br/>127.0.0.1:8080"]
                BE["backend (FastAPI, non-root)<br/>127.0.0.1:8000 - /api/v1 + /metrics"]
                SIM["sap-workload-sim (FastAPI, non-root)<br/>internal only - SIMULATED_SAP_ERP_WORKLOAD"]
                DB[("PostgreSQL 16<br/>NO published port<br/>volume: pgdata")]
            end
            subgraph MON["network: basispulse_mon"]
                PROM["Prometheus :9090 (127.0.0.1)<br/>scrapes backend + sim /metrics"]
                LOKI["Loki (internal)<br/>log storage"]
                ALLOY["Grafana Alloy<br/>tails app log files from shared volume (no docker.sock)<br/>ships to Loki"]
                GRAF["Grafana OSS :3000 (127.0.0.1)<br/>provisioned datasources + dashboard"]
            end
        end
    end

    SIM -- "POST /api/v1/ingest (X-Ingest-Secret)<br/>label: SIMULATED_SAP_ERP_WORKLOAD" --> BE
    BE -- "SQLAlchemy (parameterized)" --> DB
    BE -. "optional HTTP (host.docker.internal:11434)<br/>JSON-only output, never executes commands" .-> OLLAMA
    FE -- "proxied /api/v1" --> BE
    PROM -- "scrape /metrics" --> BE
    PROM -- "scrape /metrics" --> SIM
    ALLOY -- "loki.source.file" --> LOKI
    GRAF -- "query" --> PROM
    GRAF -- "query" --> LOKI
```

## Component responsibilities

| Component | Role |
|---|---|
| `services/backend` | FastAPI + SQLAlchemy + Alembic. Auth (JWT/bcrypt), RBAC, ingest with authenticity enforcement, deterministic rule engine (Layer 1), optional Ollama client (Layer 2), fallback RCA (Layer 3), guarded remediation, audit trail, Prometheus metrics. |
| `services/sap-workload-sim` | Emits **explicitly simulated** SAP-style events (ST22/SM37/SM58/HANA-style/etc.), always labelled `SIMULATED_SAP_ERP_WORKLOAD`. REST endpoints to inject/reset scenarios. |
| `services/frontend` | React + TypeScript + Vite dashboard (8 pages). Every value comes from a live backend endpoint. Dark enterprise UI. |
| PostgreSQL 16 | Users, log events, incidents, runbooks, RCA reports, remediation actions, audit events. Persistent volume `pgdata`. Internal network only. |
| Prometheus | Scrapes real `/metrics` from backend and simulator. |
| Grafana Alloy 1.22 | Waits for healthy backend and simulator file-sink checks before tailing their files from the shared `applogs` volume (mounted read-only in Alloy) and sending labelled streams to Loki. This ensures the fixed-path files exist before Alloy evaluates its sources. No Docker socket is mounted. |
| Loki | Log storage/query. Reachable only inside the monitoring network. |
| Grafana OSS | Provisioned datasources (Prometheus, Loki) + provisioned dashboard. Localhost-bound admin UI with generated password. |

## Three-layer intelligence

1. **Deterministic rule engine** (always on): signature matching -> severity, transaction codes, runbook retrieval, correlation, structured RCA. No network, no model.
2. **Local AI (optional)**: Ollama on the Windows host (`host.docker.internal:11434`), model `qwen2.5:3b`. Output parsed as JSON only; **never** executed; log text sent as untrusted data.
3. **Fallback**: if Ollama is unreachable/unparseable, Layer 1 produces the RCA and the report says `DETERMINISTIC_FALLBACK`.

Every RCA report exposes `inference_method` = `OLLAMA_LOCAL` | `DETERMINISTIC_FALLBACK`.

## Authenticity model

Every log event and incident carries an `authenticity` label:

- `GENUINE_LOCAL_INFRA` - produced by this project's own Linux/Docker/PostgreSQL/FastAPI stack.
- `GENUINE_SAP_CLOUD_CONNECTOR` / `GENUINE_SAP_BTP` - reserved for real SAP telemetry (none present in this project; see `docs/SAP_INTEGRATION_BOUNDARY.md`).
- `SIMULATED_SAP_ERP_WORKLOAD` - synthetic events from `sap-workload-sim`.

The ingest API **rejects** (HTTP 422) any event carrying SAP transaction/error codes that is not labelled simulated.

## Guarded remediation

Allow-list only: `RESET_SIMULATOR`, `RESTART_SIMULATOR`, `VERIFY_DB`, `RECHECK_HEALTH`, `CLOSE_INCIDENT`.
Requires OPERATOR/ADMIN role **and** `approve=true`. Records before/after state + audit event + post-action health state. The LLM has no code path to remediation.

## Security boundaries

- PostgreSQL and Loki have **no published ports**; all host ports bound to `127.0.0.1`.
- All containers run as non-root UID 10001/10002; no privileged containers; no container mounts the Docker socket; Alloy reads app log files from a shared read-only volume.
- JWT (HS256) + bcrypt password hashing; CORS restricted; slowapi rate limiting; safe error responses; secrets only in `.env` (git-ignored, generated by `setup.ps1`).
