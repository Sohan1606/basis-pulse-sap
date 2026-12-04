# BasisPulse AI - Trivy findings and triage

## CI scan policy

GitHub Actions scans the source tree and the built backend, simulator, and frontend images.

- Full reports include Critical, High, Medium, and Low findings and upload as SARIF/workflow artifacts.
- CI fails on **fixable Critical/High** findings.
- Findings without an upstream fix remain visible in full reports and must be reviewed here. Medium/Low findings are also reported.
- A green gate means no fixable Critical/High findings crossed the gate; it does **not** assert every upstream unfixable advisory is absent.

## Local filesystem scan

- Tool: Trivy `0.77.0`
- Scan time: `2026-12-04 21:17 UTC`
- Scope: source tree, Python/npm lockfiles, Dockerfiles and configuration.
- Scanners: vulnerabilities, secrets, and misconfiguration; a separate npm dependency pass used Trivy's `--include-dev-deps` option.
- Result: **0 findings** in the filesystem scan and **0 findings** in the npm dev-dependency scan for the updated dependency versions and unprivileged frontend Dockerfile.

The development environment has no Docker daemon, so it could not inspect Docker-built application images. GitHub Actions' runtime job performs those image scans after building the stack.

## Findings fixed during review

An earlier source scan reported these vulnerable dependency versions; they have since been updated and the source tree rescanned:

| Component | Earlier finding | Resolution |
|---|---|---|
| PyJWT 2.10.1 | Critical/High/Medium advisories | Updated to 2.15.1 |
| python-multipart 0.0.20 | High/Medium advisories | Updated to 0.0.34 |
| react-router 6.30.6 | High/Medium advisories | Updated React Router and lockfile to 7.18.5; frontend production build passed |
| pytest 8.3.4 | Medium advisory | Updated to pytest 9.2.0 and pytest-asyncio 1.5.0 |
| Frontend Dockerfile | Root user configuration | Switched to `nginxinc/nginx-unprivileged:1.31.7-alpine3.24`, explicit UID 101, and container port 8080 |

Python Dockerfiles run Debian `apt-get update && apt-get upgrade` and the frontend image runs Alpine `apk upgrade` at build time.

## Upstream base-image advisories observed

A Trivy remote scan of upstream base-image tags before adding the build-time package updates reported 86 Critical/High package findings in `python:3.12-slim-bookworm` (80 had no `FixedVersion` in the DB at that scan; six listed a fix) and 27 Critical/High findings in `nginxinc/nginx-unprivileged:1.31.7-alpine3.24` (all listed fixes). These were upstream base tags before `apt-get upgrade`/`apk upgrade`, not the final application images. Those package-refresh steps are now in the Dockerfiles; the new CI image reports are needed to measure what remains.

**Current unresolved built-image CVEs: pending the next GitHub Actions image-scan artifacts.** Inspect `trivy-image-reports` for the pushed commit and record remaining findings here with package, CVE, severity, fix availability, and disposition. Do not call an unfixed advisory resolved merely because the fixable-severity gate permits it.
