# BasisPulse AI - Technical Decisions

Every non-obvious choice, with the reason. Written so you can defend each one in the viva.

1. **Local-first, -0 budget.** All core services run in Docker Desktop on the laptop. No cloud VM, no paid API. Cloudflare Quick Tunnel/Tailscale are documented as *optional edge exposure of a local port* - explicitly **not** cloud VM provisioning (see `QUESTION_4_CLOUD_PROVISIONING_EVIDENCE.md`).
2. **FastAPI + SQLAlchemy + Alembic + PostgreSQL.** Matches your existing stack (FastAPI, PostgreSQL, Prisma-era SQL habits). ORM + parameterized queries only -> SQL-injection-safe. Alembic migrations in the container entrypoint; `create_all` for dev/tests.
3. **JWT + bcrypt + RBAC (ADMIN/OPERATOR/VIEWER).** Stateless auth, hashed passwords (cost 12), roles enforced via dependencies. Viewer can read, not remediate (HTTP 403, audited).
4. **Three-layer AI.** Deterministic rule engine always works (Layer 1 = also the fallback Layer 3). Ollama `qwen2.5:3b` fits 8 GB VRAM and runs natively on Windows; backend reaches it via `host.docker.internal`. Disabled by default; model never auto-downloaded. LLM output is JSON-only and never executed - remediation is allow-listed, approval-gated, and audited.
5. **Grafana Alloy, not Promtail.** Promtail reached EOL in March 2026; Alloy is Grafana's official successor. Alloy reads container logs through a **read-only** Docker socket mount into the *collector only* - never into app containers.
6. **PostgreSQL not published.** DB and Loki live on internal compose networks only; every host port is bound to `127.0.0.1`. Grafana admin uses a generated password; sign-up disabled.
7. **Non-root containers, healthchecks, resource limits, restart policies.** UID 10001/10002 in the images; `deploy.resources.limits` caps CPU/RAM; no `--privileged`.
8. **Authenticity labels as a first-class schema column.** `SIMULATED_SAP_ERP_WORKLOAD` is hard-coded in the simulator, enforced at ingest (422 on mislabel), shown in UI, and applied as a Loki label by Alloy. Simulated data can never masquerade as genuine.
9. **Dedupe + correlation.** Events with the same error_code+service within 15 min attach to the existing open incident; incidents from the same service within -5 min are correlated.
10. **Tests without Docker.** pytest runs the whole API against an isolated SQLite DB via env override, so CI and `test.ps1` need no Docker daemon. Docker-level fault injection (Tests 4/5) is a separate opt-in harness (`tests/failure-injection/`).
11. **PowerShell-first automation.** preflight -> setup (generates secrets, never overwrites `.env`) -> start (build + health-wait + URLs) -> test -> collect-evidence -> stop (keeps volumes) -> reset-demo -> push-github (with secret-pattern guard). Disruptive actions (secret regen, volume purge, sshd changes) require typed confirmation and have rollback notes.
12. **Pinned, stable versions.** Python 3.12 slim images, Node 22, Postgres 16-alpine, Prometheus v2.55.x, Loki 3.3.x, Alloy v1.6.x, Grafana OSS 11.4.x, nginx 1.27-alpine. Python deps pinned in `requirements.txt`. CI actions pinned to major versions.
13. **No pgvector.** Runbooks + PostgreSQL full-text search are sufficient for v1; adding pgvector later is a documented non-goal for the first working version.
14. **Frontend stack.** React 18 + TypeScript + Vite + react-router + axios + recharts + lucide. Built at image build time and served by nginx with `/api` proxied to the backend (relative URLs only - works in the sandboxed preview too). All dashboard data from live endpoints; zero hardcoded metrics.
15. **Evidence honesty.** `collect-evidence.ps1` writes only real command output with timestamps. Screenshots must be captured manually by you; nothing is fabricated.
