#!/usr/bin/env bash
# ============================================================================
# BasisPulse AI - system-audit.sh
# Collects GENUINE_LOCAL_INFRA evidence from this Linux host: users,
# permissions, services, firewall, disk, memory, network, time sync.
# All commands are read-only.
# ============================================================================
set -u
OUT="${1:-/tmp/basispulse-system-audit.txt}"
{
echo "# BasisPulse AI - system audit - $(date -u +'%Y-%m-%dT%H:%M:%SZ')"
echo "## host: $(hostname) | $(uname -a)"
echo "## os: $(grep PRETTY /etc/os-release 2>/dev/null)"

echo; echo "## Users with login shells"
awk -F: '$7 !~ /(nologin|false)$/ {print $1" uid="$3" shell="$7}' /etc/passwd

echo; echo "## sudo group members"
getent group sudo 2>/dev/null || true

echo; echo "## Key file permissions"
stat -c '%a %U:%G %n' /etc/shadow /etc/passwd 2>/dev/null
[ -d "$HOME/.ssh" ] && stat -c '%a %U:%G %n' "$HOME/.ssh" "$HOME/.ssh/"* 2>/dev/null || true

echo; echo "## Firewall (ufw) status"
ufw status verbose 2>/dev/null || echo "ufw not installed/not active"

echo; echo "## Listening sockets"
ss -tlnp 2>/dev/null | head -20 || netstat -tlnp 2>/dev/null | head -20

echo; echo "## Disk usage"
df -h | grep -v tmpfs

echo; echo "## Memory"
free -h

echo; echo "## Load"
uptime

echo; echo "## Time sync"
timedatectl 2>/dev/null | grep -Ei 'synchronized|NTP|RTC' || date -u

echo; echo "## Failed login attempts (last 20)"
grep -a "Failed password" /var/log/auth.log 2>/dev/null | tail -20 || journalctl -u ssh --no-pager 2>/dev/null | grep -i "failed" | tail -20 || echo "(no auth log readable)"

echo; echo "## Enabled systemd services (subset)"
systemctl list-units --type=service --state=running --no-pager 2>/dev/null | head -25

echo; echo "## Docker (if present)"
docker ps --format 'table {{.Names}}\t{{.Status}}\t{{.Ports}}' 2>/dev/null || echo "docker not available in this context"
} | tee "$OUT"
echo
echo "Audit written to $OUT"
