<# ============================================================================
# BasisPulse AI - stop.ps1
# STEP 6: stops services WITHOUT deleting the PostgreSQL volume (persistence).
# ============================================================================ #>
[CmdletBinding()]
param([switch]$PurgeVolumes)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root
Write-Host "=== BasisPulse AI stop ===" -ForegroundColor Cyan
if (Test-Path ".env") {
    docker compose --env-file .env down
} else {
    docker compose down
}
if ($PurgeVolumes) {
    Write-Host "WARNING: -PurgeVolumes removes ALL data volumes (incidents, audit trail, metrics history)." -ForegroundColor Red
    $c = Read-Host "Type PURGE to confirm"
    if ($c -eq "PURGE") {
        docker compose --env-file .env down -v 2>$null
        Write-Host "Volumes removed." -ForegroundColor Yellow
    } else {
        Write-Host "Aborted - volumes kept."
    }
} else {
    Write-Host "Stopped. Database volume 'pgdata' preserved (incidents persist across restarts)." -ForegroundColor Green
}
exit 0
