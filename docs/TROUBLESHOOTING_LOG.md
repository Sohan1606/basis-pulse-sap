# BasisPulse AI - Troubleshooting Log (template + real entries)

Rule: **only real issues actually encountered are recorded here.** Never invent failures.

Format per entry:

```
## [YYYY-MM-DD HH:MM UTC] - <short title>
- Symptom:
- Error message:
- Diagnostic commands:
- Root cause:
- Fix:
- Verification:
```

---

## [2026-12-04] - Backend restart loop: chmod denied on the application log volume
- Symptom: backend repeatedly restarted while database, simulator, and frontend were running.
- Error message: `chmod: changing permissions of '/var/log/basispulse': Operation not permitted`.
- Diagnostic commands: `docker compose --env-file .env ps` and `docker compose --env-file .env logs --no-color --tail=150 backend`.
- Root cause: the backend entrypoint tried to change permissions on the shared volume as non-root; the Compose dependency graph did not guarantee that the backend initialized the volume before Alloy mounted it.
- Fix: remove the runtime `chmod`, make backend and simulator healthchecks require ready file sinks, make Alloy wait for those healthy services before evaluating fixed-path sources, and use a versioned physical volume name so the root-owned legacy volume is not reused.
- Verification: the local Windows Compose stack is healthy; the runtime verifier found both Loki authenticity streams, and the failure-injection harness passed simulator/PostgreSQL recovery and incident-persistence checks. GitHub Actions run #11 passed the health-gated Alloy startup and Loki verification.

## [2026-12-04 22:07 UTC] - GitHub Actions run #10: Trivy setup, Starlette image gates, and Alloy startup race
- Symptom: backend tests and Compose image builds passed, but the Trivy and runtime-observability jobs failed on commit `74bd997`.
- Trivy errors: `setup-trivy` could not find tag `0.77.0` because the release tag is `v0.77.0`; `trivy-action@v0.36.0` defaulted to Trivy 0.70.0 and found three fixable High Starlette advisories in each Python image.
- Starlette findings: CVE-2025-62727 (fixed in 0.49.1), CVE-2026-48818 (fixed in 1.1.0), and CVE-2026-54283 (fixed in 1.3.1), all on Starlette 0.41.3.
- Alloy error: CI logs showed `loki.source.file` failing to stat both fixed paths because the files did not exist when Alloy evaluated its config. `service_started` allowed Alloy to start before the application file sinks were initialized.
- Fix in the current follow-up: use Trivy `v0.77.0`, upgrade FastAPI to 0.165.1 and pin Starlette 1.10.0; require backend and simulator healthchecks to confirm their file sinks are ready before Alloy starts.
- Verification: fresh local Trivy 0.77.0 filesystem and development-dependency scans reported zero findings; 33 pytest tests, Ruff, Bandit, local image builds, the Loki verifier, and failure-injection tests passed with the updated dependencies. GitHub Actions run #11 (commit `13faa3b`) passed all four jobs, including image gates, Alloy-to-Loki verification, and recovery checks; unfixable base-image advisories are documented in `TRIVY_FINDINGS.md`.

## [2026-12-04 12:10 UTC] - GitHub Actions failing on every push (Trivy + compose jobs)
- Symptom: all workflow runs "failure"; backend test job passed, Trivy and compose-and-build jobs failed.
- Root causes found via GitHub API: (1) `aquasecurity/trivy-action@0.28.0` tag does not exist (only `v0.28.0`+), so the action could not resolve; (2) compose validation ran without any env file present; (3) bandit step used `|| true`, masking failures; (4) `test.ps1` ignored bandit's exit code.
- Fixes in the current review patch: use Node 24-compatible official action majors and CodeQL v4; validate Compose after creating `.env`; run Bandit without suppressing exit codes; make `test.ps1` fail on pytest, Ruff, or Bandit failures; report all Trivy severities and gate fixable Critical/High. Add disposable full-stack runtime checks for Alloy/Loki labels and simulator/PostgreSQL outage recovery.
- Security/runtime changes: Alloy v1.22.0; no Docker socket mount; backend/simulator write separate files to a shared group-writable `applogs` volume and Alloy reads it read-only. Update vulnerable dependency pins and use nginx-unprivileged.
- Verification status: unit suite, Ruff, Bandit, frontend build, source Trivy scan, and Alloy config validation were run in the development workspace. This environment has no Docker daemon and no GitHub credentials, so the Compose runtime job and new Actions run still require verification after the patch is pushed. Do not treat the earlier CI run as validation of this revision.

## [2026-12-04 08:40 UTC] - Alloy crash-loop: "unrecognized attribute name tail_from_end"
- Symptom: `basispulse-alloy` Restarting (1); `docker logs` shows `/etc/alloy/config.alloy:56:3: unrecognized attribute name "tail_from_end"`.
- Root cause: `tail_from_end` is a Promtail/loki.source.file attribute; Alloy's `loki.source.docker` rejects it.
- Fix: removed the attribute from `monitoring/alloy/config.alloy`.
- Verification: alloy container reaches Running; logs flow to Loki.

## [2026-12-04 08:40 UTC] - Backend crash-loop: password authentication failed for user "basispulse"
- Symptom: `basispulse-backend` Restarting (1); alembic fails with `psycopg.OperationalError ... FATAL: password authentication failed`.
- Root cause: the `basispulse_pgdata` volume from the FIRST `setup.ps1` survived a later re-setup (volume rm was blocked because stopped containers still referenced it), so PostgreSQL kept the old password while the new `.env` carried a new one.
- Fix: `docker compose --env-file .env down` (removes containers), then `docker volume rm basispulse_pgdata`, then re-run `setup.ps1` + `start.ps1` so DB and backend share the same fresh secrets.
- Verification: backend healthy, `GET /api/v1/health` returns `database: up`.

## [2026-12-04 07:50 UTC] - PowerShell 5.1 parse error on unicode in .ps1 files
- Symptom: `Unexpected token 'set'` when running preflight.ps1 under Windows PowerShell 5.1.
- Root cause: em-dash/smart-quote bytes (UTF-8 read as ANSI by PS 5.1) acted as string delimiters.
- Fix: all `scripts/windows/*.ps1` converted to pure ASCII.
- Verification: scripts parse and run under PS 5.1.

## [2026-12-04 07:55 UTC] - `2>$dev/null` parsed as file path `C:\null`
- Symptom: `out-file : Access to the path 'C:\null' is denied` inside start.ps1 polling loop.
- Root cause: typo `2>$dev/null` - PS expands `$dev` to empty, treats `/null` as a file.
- Fix: replaced with `2>$null` in all scripts.
- Verification: start.ps1 completes and prints the service table.

## [2026-12-04 07:40 UTC] - Backend smoke test: 404 on /api/v1/health
- Symptom: `GET /api/v1/health` returned 404 in the TestClient smoke test.
- Error message: `HTTP/1.1 404 Not Found` from the mounted sub-application.
- Diagnostic commands: python TestClient probe against `app.main:app`.
- Root cause: the `api` sub-application was mounted at `/api/v1` **before** the health route was registered on the parent app, so the mount shadowed the parent route.
- Fix: moved `health` onto the mounted sub-application (`services/backend/app/main.py`).
- Verification: `GET /api/v1/health` -> 200 `{"status":"ok","database":"up"}`.

## [2026-12-04 07:41 UTC] - Duplicate index error on startup (sqlite)
- Symptom: `sqlalchemy.exc.OperationalError: index ix_log_events_error_code already exists`.
- Error message: as above, during `Base.metadata.create_all`.
- Diagnostic commands: TestClient startup traceback.
- Root cause: `error_code` had both `index=True` on the column and an explicit `Index(...)` in `__table_args__`.
- Fix: removed the column-level `index=True` (`services/backend/app/models.py`).
- Verification: app starts; full pytest suite green.

## [2026-12-04 07:43 UTC] - Audit insert failed: dict bound as SQL parameter
- Symptom: `PendingRollbackError ... Error binding parameter 6: type 'dict' is not supported` on `INSERT INTO audit_events`.
- Error message: as above.
- Diagnostic commands: pytest `test_full_incident_lifecycle` traceback.
- Root cause: `AuditEvent.detail` is a `Text` column but a raw dict was passed in `remediation.py`.
- Fix: `json.dumps(...)` around the detail payloads in `remediation.py`.
- Verification at that historical build step: `32 passed`; the current test count is tracked by the checked-out test suite and must be rerun for each release.

## [2026-12-04 07:44 UTC] - Ingest accepted a dict payload incorrectly serialized
- Symptom: `AttributeError: 'dict' object has no attribute 'model_dump_json'`.
- Root cause: `payload` field is typed `dict[str, Any]`, so calling `model_dump_json()` on it fails.
- Fix: `json.dumps(event.payload)` in `routers/ingest.py`.
- Verification: ingest returns 201 with classification.

---

### Common runtime issues you may hit (genuine guidance, not fabricated logs)

| Symptom | Likely cause | Command |
|---|---|---|
| `start.ps1` fails at `docker compose config` | `.env` missing a required var | `.\scripts\windows\setup.ps1` then retry |
| Backend container restarts in a loop | DB not ready / wrong `POSTGRES_PASSWORD` | `docker compose --env-file .env logs backend` |
| Port 8000/8080/3000 busy | another app on the port | `scripts/windows/preflight.ps1` shows the PID |
| Grafana shows "datasource not found" | provisioning mount path wrong | `docker compose logs grafana` |
| No logs in Loki | Check app file-sink health, shared-volume GID/mode, and Alloy source status | `docker compose exec backend ls -l /var/log/basispulse; docker compose logs alloy` |
| AI shows DETERMINISTIC_FALLBACK though enabled | Ollama not running on Windows host or model not pulled | `ollama list`; `ollama pull qwen2.5:3b` |
| 401 on dashboard APIs | token expired | re-login |
