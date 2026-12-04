<# ============================================================================
# BasisPulse AI - test.ps1
# STEP 4: runs the backend test suite (pytest against an isolated SQLite DB -
# no Docker needed), ruff lint, and bandit. Requires Python on PATH.
# ============================================================================ #>
[CmdletBinding()]
param()
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

Write-Host "=== BasisPulse AI tests ===" -ForegroundColor Cyan

$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) { $python = Get-Command python3 -ErrorAction SilentlyContinue }
if (-not $python) {
    Write-Host "Python not found on PATH. Install Python 3.11+ from https://python.org and re-run." -ForegroundColor Red
    exit 1
}
Write-Host "Using $($python.Source) $((& $python.Source --version 2>&1))"

$venv = Join-Path $root ".venv-test"
if (-not (Test-Path $venv)) {
    Write-Host "Creating test virtualenv at .venv-test ..."
    & $python.Source -m venv $venv
    if ($LASTEXITCODE -ne 0) { Write-Host "Virtualenv creation failed." -ForegroundColor Red; exit $LASTEXITCODE }
}
$py = Join-Path $venv "Scripts/python.exe"
Write-Host "Installing/updating pinned test dependencies..."
& $py -m pip install -q -r services/backend/requirements.txt
$installExit = $LASTEXITCODE
if ($installExit -ne 0) { Write-Host "Dependency installation failed (exit $installExit)." -ForegroundColor Red; exit $installExit }

Write-Host ""
Write-Host "--- pytest (unit + integration + security) ---" -ForegroundColor Cyan
& $py -m pytest tests -v 2>&1 | Tee-Object -FilePath "evidence/logs/pytest-output.txt"
$pytestExit = $LASTEXITCODE

Write-Host ""
Write-Host "--- ruff lint ---" -ForegroundColor Cyan
& $py -m ruff check services/backend services/sap-workload-sim tests 2>&1 | Tee-Object -FilePath "evidence/logs/ruff-output.txt"
$ruffExit = $LASTEXITCODE

Write-Host ""
Write-Host "--- bandit security scan ---" -ForegroundColor Cyan
& $py -m bandit -r services/backend/app services/sap-workload-sim/app -f txt 2>&1 | Tee-Object -FilePath "evidence/security-scans/bandit.txt" | Select-Object -Last 12
$banditExit = $LASTEXITCODE

Write-Host ""
Write-Host "=== Results: pytest=$pytestExit ruff=$ruffExit bandit=$banditExit ===" -ForegroundColor $(if ($pytestExit -eq 0 -and $ruffExit -eq 0 -and $banditExit -eq 0) { "Green" } else { "Red" })
if ($pytestExit -ne 0 -or $ruffExit -ne 0 -or $banditExit -ne 0) { exit 1 }
exit 0
