<# ============================================================================
# BasisPulse AI - reset-demo.ps1
# STEP 7: resets simulator faults and (optionally) closes demo incidents via
# the authenticated API. Never touches your files or volumes.
# ============================================================================ #>
[CmdletBinding()]
param(
    [string]$Username = "admin",
    [string]$Password,
    [string]$BaseUrl = "http://localhost:8000"
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

if (-not $Password) {
    if (Test-Path ".env") {
        $line = Select-String -Path .env -Pattern "^BASISPULSE_ADMIN_PASSWORD=(.*)$"
        if ($line) { $Password = $line.Matches[0].Groups[1].Value }
    }
}
if (-not $Password) { $Password = Read-Host "Admin password" -AsSecureString; $Password = [Runtime.InteropServices.Marshal]::PtrToStringAuto([Runtime.InteropServices.Marshal]::SecureStringToBSTR($Password)) }

Write-Host "=== BasisPulse AI demo reset ===" -ForegroundColor Cyan
$body = @{ username = $Username; password = $Password } | ConvertTo-Json
$login = Invoke-RestMethod -Uri "$BaseUrl/api/v1/auth/login" -Method Post -Body $body -ContentType "application/json"
$H = @{ Authorization = "Bearer $($login.access_token)" }

$r = Invoke-RestMethod -Uri "$BaseUrl/api/v1/demo/reset" -Method Post -Headers $H
Write-Host "Simulator reset: simulator_reset=$($r.simulator_reset)" -ForegroundColor Green

# Close any OPEN simulated incidents after verified reset (approved remediation)
$incs = Invoke-RestMethod -Uri "$BaseUrl/api/v1/incidents?status=OPEN&limit=100" -Headers $H
foreach ($i in $incs.items) {
    if ($i.authenticity -eq "SIMULATED_SAP_ERP_WORKLOAD") {
        try {
            $null = Invoke-RestMethod -Uri "$BaseUrl/api/v1/incidents/$($i.id)/remediate" -Method Post -Headers $H -ContentType "application/json" -Body (@{ action = "CLOSE_INCIDENT"; approve = $true; note = "demo reset" } | ConvertTo-Json)
            Write-Host "  closed demo incident $($i.id) ($($i.title))"
        } catch { Write-Host "  could not close $($i.id): $_" -ForegroundColor Yellow }
    }
}
Write-Host "Demo reset complete. Only SIMULATED incidents were touched." -ForegroundColor Green
exit 0
