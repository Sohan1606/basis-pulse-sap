# BasisPulse AI - Trivy findings and triage

## CI scan policy

GitHub Actions scans the source tree and the built backend, simulator, and frontend images.

- Full reports include Critical, High, Medium, and Low findings and upload as SARIF/workflow artifacts.
- CI fails on **fixable Critical/High** findings.
- Findings without an upstream fix remain visible in full reports and must be reviewed here. Medium/Low findings are also reported.
- A green gate means no fixable Critical/High findings crossed the gate; it does **not** assert every upstream unfixable advisory is absent.

## Local filesystem scan

- Tool: Trivy `0.77.0`
- Scan time: `2026-12-05 02:01 UTC`
- Scope: source tree, Python/npm lockfiles, Dockerfiles and configuration.
- Scanners: vulnerabilities, secrets, and misconfiguration; a separate npm dependency pass used Trivy's `--include-dev-deps` option.
- Result: **0 findings** in the filesystem scan and **0 findings** in the npm dev-dependency scan for the updated dependency versions and unprivileged frontend Dockerfile.

The remote review workspace had no Docker daemon, so it could not inspect built application images locally. GitHub Actions run #11 scanned the built images; its results are summarized below.

## Findings fixed during review

An earlier source scan reported these vulnerable dependency versions; they have since been updated and the source tree rescanned:

| Component | Earlier finding | Resolution |
|---|---|---|
| PyJWT 2.10.1 | Critical/High/Medium advisories | Updated to 2.15.1 |
| python-multipart 0.0.20 | High/Medium advisories | Updated to 0.0.34 |
| react-router 6.30.6 | High/Medium advisories | Updated React Router and lockfile to 7.18.5; frontend production build passed |
| pytest 8.3.4 | Medium advisory | Updated to pytest 9.2.0 and pytest-asyncio 1.5.0 |
| FastAPI 0.115.6 / Starlette 0.41.3 | Run #10 reported three fixable High Starlette advisories in backend and simulator images | Updated FastAPI to 0.165.1 and pinned Starlette to 1.10.0; the fresh local Trivy 0.77.0 filesystem and dev-dependency scans reported zero findings. Run #11 later passed the image gates; remaining Debian base-image advisories are summarized below. |
| Frontend Dockerfile | Root user configuration | Switched to `nginxinc/nginx-unprivileged:1.31.7-alpine3.24`, explicit UID 101, and container port 8080 |

Python Dockerfiles run Debian `apt-get update && apt-get upgrade` and the frontend image runs Alpine `apk upgrade` at build time.

## Upstream base-image advisories observed

A Trivy remote scan of upstream base-image tags before adding the build-time package updates reported 86 Critical/High package findings in `python:3.12-slim-bookworm` (80 had no `FixedVersion` in the DB at that scan; six listed a fix) and 27 Critical/High findings in `nginxinc/nginx-unprivileged:1.31.7-alpine3.24` (all listed fixes). These were upstream base tags before `apt-get upgrade`/`apk upgrade`, not the final application images. Those package-refresh steps are now in the Dockerfiles; the new CI image reports are needed to measure what remains.

## GitHub Actions run #10 (commit `74bd997`)

The runtime image gates reported three fixable High findings in `starlette 0.41.3` in both backend and simulator images:

| CVE | Severity | First fixed Starlette version |
|---|---|---|
| CVE-2025-62727 | High | 0.49.1 |
| CVE-2026-48818 | High | 1.1.0 |
| CVE-2026-54283 | High | 1.3.1 |

The follow-up raises FastAPI to 0.165.1 and pins Starlette to 1.10.0, which is above all three fixed versions. The local Trivy 0.77.0 filesystem and development-dependency scans of the updated source reported zero findings. GitHub Actions run #11 passed all fixable Critical/High image gates; its full image reports still contain unfixable Debian base-image advisories summarized below.

Run #10 also showed two scanner-version configuration problems: `setup-trivy` was given `0.77.0` instead of the release tag `v0.77.0`, and `trivy-action@v0.36.0` defaulted to Trivy 0.70.0. The follow-up pins both to `v0.77.0`.

## GitHub Actions run #11 built-image results (commit `13faa3b`, Trivy 0.77.0)

The `trivy-image-reports` artifact from [run #11](https://github.com/Sohan1606/basis-pulse-sap/actions/runs/47472141414) reports the following:

| Image | OS findings | Python package findings | Fixable Critical/High gate |
|---|---|---|---|
| Backend (`debian 12.15`) | 358 OS findings: 2 Critical, 78 High, 150 Medium, 128 Low | FastAPI/Starlette and app libraries: 0; bundled `pip 25.0.1`: 6 (5 Medium, 1 Low) | Passed; no fixable Critical/High findings |
| Simulator (`debian 12.15`) | 358 OS findings: 2 Critical, 78 High, 150 Medium, 128 Low | FastAPI/Starlette and app libraries: 0; consult artifact for bundled tool-package details | Passed; no fixable Critical/High findings |
| Frontend (`alpine 3.24.2`) | 0 | N/A | Passed |

The backend and simulator reports retain numerous Debian 12 advisories with no available fix or a `will_not_fix`/deferred status. Representative entries are:

| Package | CVE | Severity | Trivy disposition in run #11 |
|---|---|---|---|
| `zlib1g` | CVE-2023-45853 | Critical | `will_not_fix` |
| `libsqlite3-0` | CVE-2025-7458 | Critical | No fixed version reported |
| `util-linux` family | CVE-2026-53613 | High | No fixed version reported |
| `gzip` | CVE-2026-41992 | High | No fixed version reported |
| `libacl1` | CVE-2026-54369 | High | No fixed version reported |
| `ncurses` | CVE-2025-69720 | High | No fixed version reported |

A green gate here means the image report contained no **fixable** Critical/High findings; it does not mean all reported advisories are absent. The artifact contains the complete per-package results and should be retained with the submission evidence. Recheck on later image changes.
