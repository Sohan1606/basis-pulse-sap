#!/usr/bin/env bash
# ============================================================================
# BasisPulse AI - ssh-audit.sh
# Audits (read-only) the SSH configuration of this WSL Ubuntu host and
# verifies Ed25519 key presence. NEVER changes sshd_config automatically.
# Any hardening change is a MANUAL step with rollback - see docs/SECURITY.md.
# ============================================================================
set -u
echo "=== BasisPulse AI - SSH audit (read-only) ==="

echo "--- sshd effective config (security-relevant) ---"
if command -v sshd >/dev/null 2>&1; then
  sshd -T 2>/dev/null | grep -Ei '^(permitrootlogin|passwordauthentication|pubkeyauthentication|kbdinteractiveauthentication|permitemptypasswords|allowusers|denyusers|maxauthtries|logingracetime|clientaliveinterval|usepam|port|listenaddress)' || echo "sshd -T unavailable (sshd not installed or not root)"
else
  echo "sshd not installed in this WSL distro."
fi

echo ""
echo "--- key inventory (~/.ssh) ---"
if [ -d "$HOME/.ssh" ]; then
  ls -la "$HOME/.ssh" | grep -E 'id_|authorized_keys|config' || echo "(no key files)"
  for k in "$HOME"/.ssh/id_ed25519 "$HOME"/.ssh/id_ed25519.pub; do
    [ -f "$k" ] && echo "FOUND: $k ($(stat -c '%a %U' "$k"))"
  done
  echo "Key permissions check: private keys must be 600, dir 700."
  [ -f "$HOME/.ssh" ] && stat -c '%a %n' "$HOME/.ssh"
  [ -f "$HOME/.ssh/id_ed25519" ] && stat -c '%a %n' "$HOME/.ssh/id_ed25519"
else
  echo "~/.ssh does not exist. Generate a key with: ssh-keygen -t ed25519 -C 'basispulse-local'"
fi

echo ""
echo "--- generate an Ed25519 keypair if missing (local dev only) ---"
if [ ! -f "$HOME/.ssh/id_ed25519" ]; then
  read -rp "Generate ~/.ssh/id_ed25519 now? [y/N] " ans
  if [ "$ans" = "y" ] || [ "$ans" = "Y" ]; then
    ssh-keygen -t ed25519 -C "basispulse-local-$(hostname)" -f "$HOME/.ssh/id_ed25519" -N ""
    chmod 700 "$HOME/.ssh"; chmod 600 "$HOME/.ssh/id_ed25519"; chmod 644 "$HOME/.ssh/id_ed25519.pub"
    echo "Generated. Public key:"; cat "$HOME/.ssh/id_ed25519.pub"
  fi
fi

echo ""
echo "--- MANUAL hardening checklist (do NOT automate on a shared machine) ---"
cat <<'EOF'
To harden sshd manually (edit /etc/ssh/sshd_config, then 'sudo systemctl restart ssh'):
  PasswordAuthentication no      (after installing your pubkey in authorized_keys)
  PermitRootLogin no
  MaxAuthTries 3
Rollback: keep a backup: sudo cp /etc/ssh/sshd_config /etc/ssh/sshd_config.bak
EOF
