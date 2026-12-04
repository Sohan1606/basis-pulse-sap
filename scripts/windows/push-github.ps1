<# ============================================================================
# BasisPulse AI - push-github.ps1
# Creates the GitHub repo (gh CLI if available) and pushes this source tree.
# Never stores or prints credentials. Repo: github.com/Sohan1606/basis-pulse-sap
# ============================================================================ #>
[CmdletBinding()]
param(
    [string]$Repo = "basis-pulse-sap",
    [string]$Owner = "Sohan1606",
    [switch]$Private
)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot | Split-Path -Parent
Set-Location $root

Write-Host "=== BasisPulse AI - GitHub push ===" -ForegroundColor Cyan

# 0. Secret scan guard: refuse to commit obvious secrets
Write-Host "Scanning working tree for accidental secrets..."
$patterns = @('BEGIN (RSA |EC |OPENSSH )?PRIVATE KEY', 'AKIA[0-9A-Z]{16}', 'ghp_[A-Za-z0-9]{36}', 'xox[baprs]-')
$hits = Select-String -Path (Get-ChildItem -Recurse -File -Exclude "*.lock" | Where-Object { $_.FullName -notmatch "node_modules|\.git[\\/]|evidence[\\/]|\.venv-test[\\/]|__pycache__|\.pytest_cache|\.ruff_cache|dist[\\/]" } | Select-Object -ExpandProperty FullName) -Pattern $patterns -ErrorAction SilentlyContinue
if ($hits) {
    Write-Host "REFUSING to continue - possible secrets found:" -ForegroundColor Red
    $hits | ForEach-Object { Write-Host "  $($_.Path):$($_.LineNumber)" }
    exit 1
}
Write-Host "No obvious secrets found." -ForegroundColor Green

# 1. git init if needed
if (-not (Test-Path ".git")) {
    git init
    git branch -M main
    Write-Host "Initialized git repo on branch main."
}

# 2. stage + commit
git add -A
$status = git status --porcelain
if ($status) {
    git commit -m "BasisPulse AI v1.0.0 - AI-powered SAP-style operations & infrastructure intelligence platform (local-first, guarded remediation, deterministic RCA + optional Ollama)"
    Write-Host "Committed."
} else {
    Write-Host "Nothing to commit."
}

# 3. create remote repo + push (gh CLI path)
$gh = Get-Command gh -ErrorAction SilentlyContinue
$remoteUrl = "https://github.com/$Owner/$Repo.git"
if ($gh) {
    Write-Host "GitHub CLI detected. Ensuring repo $Owner/$Repo exists..."
    # NOTE: native command errors throw under ErrorActionPreference=Stop, so use $LASTEXITCODE, not the return value
    gh repo view "$Owner/$Repo" >$null 2>&1
    if ($LASTEXITCODE -ne 0) {
        $vis = if ($Private) { "--private" } else { "--public" }
        gh repo create "$Owner/$Repo" $vis --description "BasisPulse AI - AI-Powered SAP Operations and Infrastructure Intelligence Platform. Monitor. Investigate. Diagnose. Recover." 2>&1 | Out-Host
        if ($LASTEXITCODE -ne 0) { Write-Host "gh repo create failed - create it manually at https://github.com/new (name: $Repo, NO readme) then re-run this script." -ForegroundColor Yellow }
    }
    git remote remove origin 2>$null
    git remote add origin $remoteUrl
    git push -u origin main 2>&1 | Out-Host
} else {
    Write-Host "gh CLI not found. Manual steps:" -ForegroundColor Yellow
    Write-Host "  1. Create repo '$Repo' at https://github.com/new (do NOT initialize with README)."
    Write-Host "  2. Then run:"
    Write-Host "       git remote add origin $remoteUrl"
    Write-Host "       git push -u origin main"
    Write-Host "  (or install gh: winget install GitHub.cli, then 'gh auth login')"
}

# 4. verify
Write-Host ""
Write-Host "Verify upload at: https://github.com/$Owner/$Repo"
Write-Host "git ls-remote origin"
git ls-remote origin 2>$null | Select-Object -First 3
exit 0
