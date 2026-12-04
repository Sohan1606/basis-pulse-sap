#!/usr/bin/env bash
# ============================================================================
# BasisPulse AI - Linux/WSL preflight: checks the Ubuntu 24.04 environment.
# Run inside WSL:  wsl -d Ubuntu-24.04 -- bash basis-pulse-sap/scripts/linux/preflight.sh
# ============================================================================
set -u
PASS=0; FAIL=0
check() { # name, ok(0/1), detail
  if [ "$2" -eq 0 ]; then echo "[OK]   $1 - $3"; PASS=$((PASS+1)); else echo "[MISS] $1 - $3"; FAIL=$((FAIL+1)); fi
}

echo "=== BasisPulse AI - Linux preflight (WSL2 Ubuntu) ==="

# OS
if grep -q "Ubuntu 24.04" /etc/os-release 2>/dev/null; then check "Ubuntu 24.04 LTS" 0 "$(grep PRETTY /etc/os-release)"; else check "Ubuntu 24.04 LTS" 1 "$(cat /etc/os-release 2>/dev/null | head -2 | tr '\n' ' ')"; fi

# Docker inside WSL (Docker Desktop integration) or native
command -v docker >/dev/null 2>&1; check "docker CLI" $? "$(docker --version 2>/dev/null || echo not found)"
docker info >/dev/null 2>&1; check "docker engine" $? "$(docker info 2>/dev/null | grep -m1 'Server Version' || echo 'engine not reachable')"

# Tools
for t in git curl jq python3 pip3 ssh ssh-keygen ufw systemctl ss; do
  command -v "$t" >/dev/null 2>&1; check "tool: $t" $? "$(command -v $t || echo missing)"
done

# Disk / memory
echo "--- disk ---"; df -h / | tail -1
echo "--- memory ---"; free -h | head -2

# Time sync (systemd-timesyncd or chrony)
systemctl is-active systemd-timesyncd >/dev/null 2>&1; check "time sync (systemd-timesyncd)" $? "$(timedatectl show -p NTPSynchronized --value 2>/dev/null || echo unknown)"

# SSH server status (informational)
ss -tlnp 2>/dev/null | grep -q ':22 '; check "sshd listening on :22" $? "$(ss -tln 2>/dev/null | grep ':22 ' || echo 'not listening (fine for local dev)')"

# Firewall status (informational only - we never enable it automatically)
ufw status 2>/dev/null | head -1 | xargs -I{} echo "ufw: {}"

echo ""
echo "preflight done: $PASS ok, $FAIL missing"
[ "$FAIL" -eq 0 ] || true
exit 0
