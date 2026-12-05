# BasisPulse AI - R3 Technical Defence (viva preparation)

Answer patterns for each topic you must be able to explain. Each answer is 3-5 sentences you can say aloud, plus the file to point at.

## Linux architecture
WSL2 runs a real Ubuntu 24.04 kernel-side VM on Hyper-V; the Windows host and WSL share the network stack but have separate filesystems. Inside WSL we audit users (`/etc/passwd` shells), sudo group, file permissions (600 keys, 644 configs), firewall (`ufw status`), listening sockets (`ss -tlnp`), disk/memory (`df`, `free`), time sync (`timedatectl`). Scripts: `scripts/linux/preflight.sh`, `system-audit.sh`, `ssh-audit.sh`. We deliberately do **not** enable the firewall or change sshd automatically - WSL shares the host network, and a mistake could lock you out; hardening is a manual step with rollback (`docs/SECURITY.md`).

## Docker architecture
Docker Desktop on Windows runs a Linux VM (WSL2 backend) hosting the daemon. Compose defines two bridge networks: `basispulse_app` (db, backend, sim, frontend) and `basispulse_mon` (backend, sim, prometheus, loki, alloy, grafana). Containers run as non-root with healthchecks, resource limits and `restart: unless-stopped`. Backend UID 10001 and simulator UID 10002 share GID 10001 only for the setgid `applogs` directory; Alloy waits for the app healthchecks to confirm both file sinks are ready, then gets that group read-only. No container mounts the Docker socket. No privileged containers.

## Network isolation
PostgreSQL and Loki publish **no ports** - reachable only inside their compose network. All host-published ports (8000, 8080, 3000, 9090) bind to `127.0.0.1` only, so nothing is exposed to the LAN. CORS is restricted to local origins. The frontend nginx proxies `/api` to the backend using relative URLs.

## PostgreSQL
Postgres 16-alpine with a named volume `pgdata` -> data survives `docker compose down` and container restarts (Test 10). The backend connects via SQLAlchemy with `postgresql+psycopg://`, pool pre-ping, and Alembic migrations applied at container start. All queries are ORM or parameterized `text()` - no string-built SQL.

## FastAPI
Async-capable ASGI app with a mounted `/api/v1` sub-application (this is why `health` lives on the sub-app - the mount shadows parent routes, a real bug I hit and logged in `TROUBLESHOOTING_LOG.md`). Pydantic validates every payload; a global exception handler returns safe 500s; middleware records Prometheus counters/histograms with bounded label cardinality; slowapi enforces rate limits.

## SAP Basis fundamentals
Basis is the middleware administration layer: work processes (dialog/background/update), the dispatcher, profiles (RZ10/RZ11), and the central transactions ST22 (short dumps), SM21 (system log), SM37 (jobs), SM58 (tRFC queues), SM50/SM66 (work process/operation monitor), SM12 (locks), SMICM (ICM/HTTP). Our runbooks map each simulated signature to these transactions.

## SAP HANA fundamentals
HANA is an in-memory column-store DB; the **indexserver** is its main engine. Memory issues are diagnosed from monitoring views `M_SERVICE_MEMORY`, `M_HOST_RESOURCE_UTILIZATION`, `M_EXPENSIVE_STATEMENTS`, plus the indexserver trace - not by guessing parameters. `global_allocation_limit` caps total memory vs host RAM.

## SAP BTP
SAP's PaaS: global accounts -> subaccounts -> spaces -> services (CF runtime, HANA Cloud, Destination service, Connectivity service, Audit Log). A trial subaccount is free with an SAP account (no card) but availability is intermittent. We did not provision one; the adapter seam (authenticity labels + ingest API) is ready.

## Cloud Connector
An on-prem agent (Java) that opens a secure reverse tunnel from your internal network to a BTP subaccount - internal systems appear in BTP without inbound firewall holes. Free to download with an SAP ID; needs pairing to a subaccount. Its `cloud-connector.log` would be the source of `GENUINE_SAP_CLOUD_CONNECTOR` telemetry.

## Grafana / Loki / Alloy / Prometheus
Prometheus scrapes `/metrics` (pull model, TSDB). Loki stores logs as label streams (query with LogQL). Alloy 1.22 tails `/var/log/basispulse/backend.log` and `sap-workload-sim.log` from a read-only shared volume and attaches explicit `GENUINE_LOCAL_INFRA` and `SIMULATED_SAP_ERP_WORKLOAD` labels. It does not use the Docker socket. Grafana OSS is provisioned via YAML: datasources and dashboard JSON - no hand-configured state, no fake stats.

## AI classification & RCA
Layer 1: deterministic signature matching -> severity, transaction codes, runbook match, time-window correlation, structured RCA (JSON: classification, root cause, evidence, confidence, steps, remediation, runbooks, inference method). Layer 2: Ollama `qwen2.5:3b` locally on the RTX 4060; strict JSON parse; untrusted framing for log text. Layer 3: fallback = Layer 1. The UI always shows which method produced the report.

## Authentication & remediation security
bcrypt (cost 12) password hashes; HS256 JWT with env-only secret and expiry. RBAC: VIEWER read-only; OPERATOR/ADMIN may remediate; ADMIN reads audit. Remediation is allow-listed (5 actions), requires `approve=true`, records before/after state, writes an audit event, and rechecks health. The LLM has **no code path** to remediation - its output is data, never commands.

## Every important decision
See `docs/TECHNICAL_DECISIONS.md` (15 numbered decisions with reasons). Headline: local-first -0; Alloy not Promtail; DB unpublished; authenticity enforced in schema+API+UI+logs; tests run without Docker via sqlite override.
