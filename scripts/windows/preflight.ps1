<# ============================================================================
# BasisPulse AI - preflight.ps1
# STEP 1: checks the Windows 11 environment before anything is installed.
# Exits non-zero if a hard prerequisite is missing.
# ============================================================================ #>
[CmdletBinding()]
param()
$ErrorActionPreference = "Continue"

# Force WSL to emit UTF-8 (default UTF-16 output garbles string matching in PS 5.1)
$env:WSL_UTF8 = "1"

$script:results = @()
function Add-Check($Name, $Ok, $Detail) {
    # NOTE: must use $script: scope - a plain += inside a function stays function-local
    $script:results += [pscustomobject]@{ Check = $Name; Status = $(if ($Ok) { "OK" } else { "MISSING" }); Detail = $Detail }
    $icon = if ($Ok) { "[OK]  " } else { "[MISS]" }
    Write-Host "$icon $Name - $Detail"
}

Write-Host "=== BasisPulse AI preflight ===" -ForegroundColor Cyan

# 1. Windows version
$os = Get-CimInstance Win32_OperatingSystem
$build = [int]$os.BuildNumber
Add-Check "Windows 11 (build >= 22000)" ($build -ge 22000) "Build $build ($($os.Caption))"

# 2. WSL2
$wsl = Get-Command wsl -ErrorAction SilentlyContinue
$wslOk = $false; $wslDetail = "wsl.exe not found"
if ($wsl) {
    $ver = (wsl --version 2>$null) -join " "
    $wslOk = $true
    $wslDetail = if ($ver) { $ver } else { "WSL present (legacy WSL1?)" }
}
Add-Check "WSL2 CLI" $wslOk $wslDetail

# 3. Ubuntu distro in WSL (robust to UTF-16/CR/LF quirks of `wsl -l -q`)
$distros = @()
if ($wsl) {
    $raw = (wsl -l -q 2>$null | Out-String)
    $distros = ($raw -split "`r?`n") | ForEach-Object { $_.Trim() } | Where-Object { $_ -and $_ -notmatch "(?i)^name" }
}
$ubuntu = $distros | Where-Object { $_ -match "Ubuntu" } | Select-Object -First 1
Add-Check "Ubuntu distro in WSL" ($null -ne $ubuntu) "Installed: $($distros -join ', ')"

# 4. Docker Desktop + compose
$docker = Get-Command docker -ErrorAction SilentlyContinue
$dockerOk = $false; $dockerDetail = "docker CLI not found"
if ($docker) {
    try {
        $null = docker info 2>$null
        if ($LASTEXITCODE -eq 0) {
            $compose = (docker compose version 2>$null)
            $dockerOk = $true
            $dockerDetail = "engine running; compose: $compose"
        } else { $dockerDetail = "docker CLI found but engine not running (start Docker Desktop)" }
    } catch { $dockerDetail = "engine check failed" }
}
Add-Check "Docker engine + compose" $dockerOk $dockerDetail

# 5. Git
$git = Get-Command git -ErrorAction SilentlyContinue
Add-Check "Git" ($null -ne $git) $(if ($git) { (git --version) } else { "not found" })

# 6. PowerShell version
Add-Check "PowerShell >= 5.1" ($PSVersionTable.PSVersion.Major -ge 5) "v$($PSVersionTable.PSVersion)"

# 7. Required ports free (ports used by OUR OWN running Docker stack are OK)
$ports = @(3000, 8000, 8080, 9090)
foreach ($p in $ports) {
    $busy = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($null -eq $busy) {
        Add-Check "Port $p free" $true "free"
    } else {
        $proc = Get-Process -Id $busy.OwningProcess -ErrorAction SilentlyContinue
        $procName = if ($proc) { $proc.ProcessName } else { "unknown" }
        # Docker Desktop / our containers legitimately hold these ports when the stack is up
        $ours = $procName -match "docker|com.docker|wsl|vpnkit"
        Add-Check "Port $p free" $ours "$(if ($ours) { "used by our running Docker stack (PID $($busy.OwningProcess), $procName) - OK" } else { "IN USE by $procName (PID $($busy.OwningProcess))" })"
    }
}

# 8. Disk space on system drive (>= 15 GB recommended)
$drive = Get-PSDrive -Name $env:SystemDrive.TrimEnd(':') -ErrorAction SilentlyContinue
if ($drive) {
    $freeGB = [math]::Round($drive.Free / 1GB, 1)
    Add-Check "Disk free >= 15 GB" ($freeGB -ge 15) "$freeGB GB free on $($drive.Name):"
}

# 9. RAM
$mem = Get-CimInstance Win32_ComputerSystem
$ramGB = [math]::Round($mem.TotalPhysicalMemory / 1GB, 1)
Add-Check "RAM >= 8 GB" ($ramGB -ge 8) "$ramGB GB"

# 10. Optional: Ollama (for Layer-2 local AI; NOT required)
$ollama = Get-Command ollama -ErrorAction SilentlyContinue
Add-Check "Ollama (optional, Layer-2 AI)" ($null -ne $ollama) $(if ($ollama) { "found - set AI_ENABLED=true in .env after pulling a model" } else { "not installed - fine, deterministic fallback works" })

Write-Host ""
$missing = @($script:results | Where-Object { $_.Status -eq "MISSING" -and $_.Check -notmatch "Ollama" })
if ($missing.Count -gt 0) {
    Write-Host "Preflight FAILED. Install the missing items:" -ForegroundColor Red
    foreach ($m in $missing) { Write-Host "  - $($m.Check): $($m.Detail)" -ForegroundColor Yellow }
    Write-Host ""
    Write-Host "Install links:" -ForegroundColor Cyan
    Write-Host "  WSL2 + Ubuntu 24.04 : wsl --install -d Ubuntu-24.04"
    Write-Host "  Docker Desktop      : https://www.docker.com/products/docker-desktop/ (enable WSL2 backend)"
    Write-Host "  Git                 : https://git-scm.com/download/win"
    exit 1
}
Write-Host "Preflight PASSED." -ForegroundColor Green
exit 0
