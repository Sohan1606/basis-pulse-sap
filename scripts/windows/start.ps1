<# ============================================================================
# BasisPulse AI - start.ps1
# STEP 3: builds images and starts all services, waits for health, prints URLs.
# ============================================================================ #>
[CmdletBinding()]
param(
    [switch]$NoBuild  # reuse existing images
)
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

if (-not (Test-Path ".env")) {
    Write-Host "No .env found. Run .\scripts\windows\setup.ps1 first." -ForegroundColor Red
    exit 1
}
$docker = Get-Command docker -ErrorAction SilentlyContinue
if (-not $docker) { Write-Host "docker CLI not found. Run preflight.ps1." -ForegroundColor Red; exit 1 }
try { $null = docker info 2>$null } catch { }
if ($LASTEXITCODE -ne 0) { Write-Host "Docker engine not running. Start Docker Desktop." -ForegroundColor Red; exit 1 }

Write-Host "=== BasisPulse AI start ===" -ForegroundColor Cyan

Write-Host "Validating compose configuration..."
$null = docker compose --env-file .env config --quiet 2>$null
if ($LASTEXITCODE -ne 0) {
    Write-Host "docker compose config FAILED:" -ForegroundColor Red
    docker compose --env-file .env config 2>&1 | Select-Object -First 20
    exit 1
}

$buildArg = @()
if (-not $NoBuild) { $buildArg = @("--build") }
Write-Host "Starting services (this builds images on first run - several minutes)..."
docker compose --env-file .env up -d @buildArg 2>&1 | Out-Null
if ($LASTEXITCODE -ne 0) { Write-Host "docker compose up failed (exit $LASTEXITCODE)" -ForegroundColor Red }

Write-Host "Waiting for health checks (up to 120s)..."
$deadline = (Get-Date).AddSeconds(120)
$healthy = @{}
do {
    Start-Sleep -Seconds 5
    $ps = docker compose --env-file .env ps --format json 2>$null | ConvertFrom-Json
    if ($ps -isnot [array]) { $ps = @($ps) }
    foreach ($s in $ps) {
        $name = $s.Name
        $health = $s.Health
        if ($health -eq "healthy" -or $health -eq "") { $healthy[$name] = $health }
    }
    $all = docker compose --env-file .env ps --format json 2>$null | ConvertFrom-Json
    if ($all -isnot [array]) { $all = @($all) }
    $pending = @($all | Where-Object { $_.Health -eq "starting" -or $_.State -ne "running" })
    if ($pending.Count -eq 0) { break }
} while ((Get-Date) -lt $deadline)

Write-Host ""
Write-Host "=== Service status ===" -ForegroundColor Cyan
docker compose --env-file .env ps --format "table {{.Name}}\t{{.State}}\t{{.Health}}\t{{.Ports}}"

Write-Host ""
Write-Host "=== Health probe ===" -ForegroundColor Cyan
try {
    $h = Invoke-RestMethod -Uri "http://localhost:8000/api/v1/health" -TimeoutSec 10
    Write-Host ("Backend health: status={0} database={1} ai={2}" -f $h.status, $h.database, $h.ai.method) -ForegroundColor Green
} catch {
    Write-Host "Backend health probe failed: $_" -ForegroundColor Red
}

$failed = docker compose --env-file .env ps --format json 2>$null | ConvertFrom-Json
if ($failed -isnot [array]) { $failed = @($failed) }
$bad = @($failed | Where-Object { $_.State -ne "running" -or $_.Health -eq "unhealthy" })
if ($bad.Count -gt 0) {
    Write-Host ""
    Write-Host "Some services failed to start:" -ForegroundColor Red
    foreach ($b in $bad) { Write-Host "  - $($b.Name) state=$($b.State) health=$($b.Health)" -ForegroundColor Yellow }
    Write-Host "Inspect with: docker compose --env-file .env logs <service>"
}

Write-Host ""
Write-Host "=== BasisPulse AI URLs ===" -ForegroundColor Green
Write-Host "  Dashboard (React) : http://localhost:8080"
Write-Host "  Backend API       : http://localhost:8000/api/v1/health"
Write-Host "  OpenAPI docs      : http://localhost:8000/api/v1/docs"
Write-Host "  Prometheus metrics: http://localhost:8000/metrics"
Write-Host "  Grafana OSS       : http://localhost:3000  (admin / GF_SECURITY_ADMIN_PASSWORD in .env)"
Write-Host "  Prometheus UI     : http://localhost:9090"
Write-Host ""
Write-Host "Sign in to the dashboard with username 'admin' + the BASISPULSE_ADMIN_PASSWORD from .env"
exit 0
