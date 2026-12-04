<# ============================================================================
# BasisPulse AI - collect-evidence.ps1
# STEP 5: collects ACTUAL runtime evidence into evidence/ (never fabricated).
# ============================================================================ #>
[CmdletBinding()]
param()
$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$out = "evidence/logs/$stamp"
New-Item -ItemType Directory -Force -Path $out | Out-Null
New-Item -ItemType Directory -Force -Path "evidence/security-scans" | Out-Null

Write-Host "=== Collecting evidence into $out ===" -ForegroundColor Cyan

"# BasisPulse AI evidence collected $((Get-Date -Format o))" | Out-File "$out/README.txt"

# 1. Docker compose status + config
if (Test-Path ".env") {
    docker compose --env-file .env ps 2>&1 | Out-File "$out/docker-compose-ps.txt"
    docker compose --env-file .env config 2>&1 | Out-File "$out/docker-compose-config.txt"
    docker compose --env-file .env logs --tail=200 2>&1 | Out-File "$out/docker-logs.txt"
    docker stats --no-stream 2>&1 | Out-File "$out/docker-stats.txt"
} else {
    docker compose ps 2>&1 | Out-File "$out/docker-compose-ps.txt"
}

# 2. API health + overview (with auth if possible)
try { Invoke-RestMethod "http://localhost:8000/api/v1/health" -TimeoutSec 10 | ConvertTo-Json -Depth 5 | Out-File "$out/api-health.json" } catch { "health probe failed: $_" | Out-File "$out/api-health.json" }
try { Invoke-RestMethod "http://localhost:8000/metrics" -TimeoutSec 10 | Out-File "$out/prometheus-metrics.txt" } catch { "metrics probe failed: $_" | Out-File "$out/prometheus-metrics.txt" }

$pw = $null
if (Test-Path ".env") { $l = Select-String -Path .env -Pattern "^BASISPULSE_ADMIN_PASSWORD=(.*)$"; if ($l) { $pw = $l.Matches[0].Groups[1].Value } }
if ($pw) {
    try {
        $login = Invoke-RestMethod "http://localhost:8000/api/v1/auth/login" -Method Post -Body (@{ username = "admin"; password = $pw } | ConvertTo-Json) -ContentType "application/json"
        $H = @{ Authorization = "Bearer $($login.access_token)" }
        Invoke-RestMethod "http://localhost:8000/api/v1/overview" -Headers $H | ConvertTo-Json -Depth 6 | Out-File "$out/api-overview.json"
        Invoke-RestMethod "http://localhost:8000/api/v1/incidents?limit=100" -Headers $H | ConvertTo-Json -Depth 6 | Out-File "$out/api-incidents.json"
        Invoke-RestMethod "http://localhost:8000/api/v1/audit?limit=200" -Headers $H | ConvertTo-Json -Depth 6 | Out-File "$out/api-audit.json"
        Invoke-RestMethod "http://localhost:8000/api/v1/runbooks" -Headers $H | ConvertTo-Json -Depth 6 | Out-File "$out/api-runbooks.json"
    } catch { "authenticated probes failed: $_" | Out-File "$out/api-auth-probes-error.txt" }
}

# 3. Security scans (if test venv exists)
$py = Join-Path $root ".venv-test/Scripts/python.exe"
if (Test-Path $py) {
    & $py -m bandit -r services/backend/app services/sap-workload-sim/app -f txt 2>&1 | Out-File "evidence/security-scans/bandit-$stamp.txt"
    & $py -m ruff check services/backend services/sap-workload-sim tests 2>&1 | Out-File "evidence/security-scans/ruff-$stamp.txt"
}
if (Get-Command trivy -ErrorAction SilentlyContinue) {
    trivy fs --scanners vuln,secret,misconfig --format json . 2>$null | Out-File "evidence/security-scans/trivy-fs-$stamp.json"
}

# 4. WSL / Linux evidence (genuine local infra)
wsl -d Ubuntu-24.04 -- bash -lc "uname -a; cat /etc/os-release | head -3; df -h /; free -h; timedatectl 2>/dev/null | head -5" 2>$null | Out-File "$out/wsl-system-info.txt"

Get-ChildItem -Recurse evidence | Select-Object FullName, Length | Out-File "$out/file-listing.txt"
Write-Host "Evidence collected under $out and evidence/security-scans" -ForegroundColor Green
Write-Host "NOTE: screenshots must be captured manually by you - do not fabricate them." -ForegroundColor Yellow
exit 0
