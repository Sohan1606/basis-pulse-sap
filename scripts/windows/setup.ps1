<# ============================================================================
# BasisPulse AI - setup.ps1
# STEP 2: creates .env with cryptographically random secrets (never
# overwrites an existing .env), validates the compose file, prints the
# generated credentials ONCE (store them in a password manager).
# ============================================================================ #>
[CmdletBinding()]
param(
    [switch]$Force  # only with explicit confirmation does it regenerate secrets
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

function New-Secret([int]$Bytes = 32) {
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    $buf = New-Object byte[] $Bytes
    $rng.GetBytes($buf)
    return [Convert]::ToBase64String($buf).Replace("+", "-").Replace("/", "_").TrimEnd("=")
}

Write-Host "=== BasisPulse AI setup ===" -ForegroundColor Cyan

if (Test-Path ".env") {
    if (-not $Force) {
        Write-Host ".env already exists - keeping it (use -Force only if you intentionally want NEW secrets)." -ForegroundColor Yellow
    } else {
        Write-Host "WARNING: -Force given. Existing .env will be replaced with new secrets." -ForegroundColor Red
        $confirm = Read-Host "Type YES to regenerate all secrets"
        if ($confirm -ne "YES") { Write-Host "Aborted. Existing .env untouched."; exit 0 }
        Remove-Item ".env"
    }
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    $env = Get-Content ".env"
    $secrets = @{
        "POSTGRES_PASSWORD"            = New-Secret 24
        "JWT_SECRET"                   = New-Secret 32
        "INGEST_SECRET"                = New-Secret 24
        "SIM_INGEST_SECRET"            = New-Secret 24
        "SIM_INTERNAL_SECRET"          = New-Secret 24
        "GF_SECURITY_ADMIN_PASSWORD"   = New-Secret 24
        "BASISPULSE_ADMIN_PASSWORD"    = New-Secret 18
        "BASISPULSE_OPERATOR_PASSWORD" = New-Secret 18
        "BASISPULSE_VIEWER_PASSWORD"   = New-Secret 18
    }
    foreach ($key in $secrets.Keys) {
        $env = $env -replace "(?m)^$key=.*$", "$key=$($secrets[$key])"
    }
    $env | Set-Content ".env" -Encoding UTF8
    Write-Host "Created .env with generated secrets." -ForegroundColor Green

    Write-Host ""
    Write-Host "=== GENERATED CREDENTIALS (shown once - save them now) ===" -ForegroundColor Yellow
    foreach ($key in $secrets.Keys) { Write-Host ("  {0,-32} {1}" -f $key, $secrets[$key]) }
    Write-Host "===========================================================" -ForegroundColor Yellow
    Write-Host "Login to the dashboard with username 'admin' and BASISPULSE_ADMIN_PASSWORD." -ForegroundColor Cyan
}

# Validate compose file syntax (requires docker)
$docker = Get-Command docker -ErrorAction SilentlyContinue
if ($docker) {
    try {
        $null = docker compose --env-file .env config --quiet 2>$null
        if ($LASTEXITCODE -eq 0) { Write-Host "docker-compose.yml validates OK." -ForegroundColor Green }
        else { Write-Host "docker compose config reported errors - see start.ps1 output." -ForegroundColor Yellow }
    } catch { Write-Host "Could not validate compose file: $_" -ForegroundColor Yellow }
} else {
    Write-Host "docker CLI not found - run preflight.ps1 first." -ForegroundColor Red
    exit 1
}

# Security reminder: ensure .env is git-ignored
$gitignore = Get-Content ".gitignore" -ErrorAction SilentlyContinue
if ($gitignore -notcontains ".env") { Add-Content ".gitignore" ".env"; Write-Host "Added .env to .gitignore" }

Write-Host "Setup complete. Next: .\scripts\windows\start.ps1" -ForegroundColor Green
exit 0
