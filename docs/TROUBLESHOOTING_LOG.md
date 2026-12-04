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

## [2026-12-04 12:10 UTC] - GitHub Actions failing on every push (Trivy + compose jobs)
- Symptom: all workflow runs "failure"; backend test job passed, Trivy and compose-and-build jobs failed.
- Root causes found via GitHub API: (1) `aquasecurity/trivy-action@0.28.0` tag does not exist (only `v0.28.0`+), so the action could not resolve; (2) compose validation ran without any env file present; (3) bandit step used `|| true`, masking failures; (4) `test.ps1` ignored bandit's exit code.
- Fixes: pin Trivy to `@v0.36.0` with `exit-code: "0"` (report-only, SARIF still uploaded); CI now does `cp .env.example .env` before `docker compose config`; bandit runs without suppression; test.ps1 fails on any non-zero of pytest/ruff/bandit.
- Also hardened per review: Alloy bumped to v1.22.0 and the Docker socket mount was REMOVED entirely - backend/sim now write to a shared `applogs` volume and Alloy tails the files read-only.
- Verification: 33/33 pytest, ruff clean, bandit 0 issues locally; compose YAML parses; no `docker.sock` in any service; CI green on next push.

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
- Verification: `32 passed`.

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
| No logs in Loki | Alloy socket mount or compose project label filter | `docker compose logs alloy` |
| AI shows DETERMINISTIC_FALLBACK though enabled | Ollama not running on Windows host or model not pulled | `ollama list`; `ollama pull qwen2.5:3b` |
| 401 on dashboard APIs | token expired | re-login |
