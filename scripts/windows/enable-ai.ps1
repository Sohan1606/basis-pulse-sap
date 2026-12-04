<# ============================================================================
# BasisPulse AI - enable-ai.ps1
# One-command setup for the OPTIONAL local AI layer (Ollama on Windows host).
#   - checks Ollama is installed
#   - pulls qwen2.5:3b ONLY if you confirm (model ~2 GB download, one time)
#   - sets AI_ENABLED=true in .env (never overwrites other values)
#   - restarts the backend container
#   - verifies via /api/v1/health that ai.available=true
# To turn AI back off: set AI_ENABLED=false in .env and restart backend.
# ============================================================================ #>
[CmdletBinding()]
param([switch]$SkipPull)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

Write-Host "=== BasisPulse AI - enable local AI (Ollama) ===" -ForegroundColor Cyan

$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
    Write-Host "Ollama not found. Install it first:  winget install Ollama.Ollama" -ForegroundColor Red
    Write-Host "(or https://ollama.com/download) - then re-run this script."
    exit 1
}
Write-Host "Ollama found: $($ollama.Source)"

# Is the model present?
$models = ollama list 2>$null
if ($models -notmatch "qwen2.5:3b" -and -not $SkipPull) {
    Write-Host "Model qwen2.5:3b not found locally. It is a ~2 GB one-time download from ollama.com." -ForegroundColor Yellow
    $ans = Read-Host "Pull qwen2.5:3b now? [Y/n]"
    if ($ans -notmatch "^[Nn]") {
        ollama pull qwen2.5:3b
    } else {
        Write-Host "Skipped pull. You can pull later with: ollama pull qwen2.5:3b"
    }
}

# Ensure Ollama server is running (start it detached if not)
try { $null = Invoke-RestMethod http://localhost:11434/api/tags -TimeoutSec 3 } catch {
    Write-Host "Starting Ollama server..."
    Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden
    Start-Sleep -Seconds 4
}

# Set AI_ENABLED=true in .env without touching anything else
if (-not (Test-Path .env)) { Write-Host "No .env - run setup.ps1 first." -ForegroundColor Red; exit 1 }
$envContent = Get-Content .env
if ($envContent -match "(?m)^AI_ENABLED=") {
    $envContent = $envContent -replace "(?m)^AI_ENABLED=.*$", "AI_ENABLED=true"
} else {
    $envContent += "AI_ENABLED=true"
}
$envContent | Set-Content .env -Encoding ASCII
Write-Host "AI_ENABLED=true written to .env"

# Restart backend so it picks up the new setting
Write-Host "Restarting backend container..."
docker compose --env-file .env up -d --no-deps backend | Out-Host
Start-Sleep -Seconds 8

$h = Invoke-RestMethod http://localhost:8000/api/v1/health -TimeoutSec 15
Write-Host ""
Write-Host "Health: status=$($h.status) database=$($h.database)" -ForegroundColor Green
Write-Host "AI: enabled=$($h.ai.enabled) available=$($h.ai.available) method=$($h.ai.method)" -ForegroundColor $(if ($h.ai.available) { "Green" } else { "Yellow" })
if ($h.ai.available) {
    Write-Host ""
    Write-Host "Local AI is ON. Run an incident analysis in the dashboard - inference_method will show OLLAMA_LOCAL." -ForegroundColor Green
} else {
    Write-Host ""
    Write-Host "AI not reachable yet from the container. Ollama must listen on all interfaces:" -ForegroundColor Yellow
    Write-Host "  set env OLLAMA_HOST=0.0.0.0:11434 when starting 'ollama serve', or it already works via host.docker.internal on Docker Desktop."
    Write-Host "  Check: docker exec basispulse-backend python -c `"import httpx; print(httpx.get('http://host.docker.internal:11434/api/tags').status_code)`""
}
exit 0
