#!/bin/bash
# One-time host setup for the `assessment` project on RHEL (architecture §9.1, §17.1, §17.4).
# Idempotent: it creates what is missing and changes nothing that exists. Run as root:
#
#   deploy/production/host/setup-host.sh STAGING_ADDRESS [ROOT]
#
# STAGING_ADDRESS is the staging server's IP address (D-100); use `none` before staging
# exists (local-only mode). ROOT defaults to /srv/argos. Review each step on the server; the
# operator guide (I-12) walks through it. Never run it on a laptop.
set -euo pipefail

STAGING=${1:?usage: setup-host.sh STAGING_ADDRESS [ROOT]}
ROOT=${2:-/srv/argos}
HERE=$(cd "$(dirname "$0")" && pwd)

[ "$(id -u)" -eq 0 ] || { echo "run as root" >&2; exit 1; }

# 1. The group that owns the protocol's directories; the containers run in it (gid 10001).
getent group argos >/dev/null || groupadd --gid 10001 argos

# 2. Three restricted accounts for staging, each with one forced command (authorized_keys).
for user in argos-pull argos-receipt argos-restore; do
  if ! id "$user" >/dev/null 2>&1; then
    useradd --system --create-home --home-dir "/var/lib/$user" --gid argos --shell /bin/bash "$user"
    passwd --lock "$user" >/dev/null
  fi
  install -d -m 0700 -o "$user" -g argos "/var/lib/$user/.ssh"
  touch "/var/lib/$user/.ssh/authorized_keys"
  chown "$user:argos" "/var/lib/$user/.ssh/authorized_keys"
  chmod 0600 "/var/lib/$user/.ssh/authorized_keys"
done

# 3. Directories. The ledger volume and the backup volume should be separate file systems
#    mounted at $ROOT/ledger and $ROOT/backup before this runs (Rule 1).
install -d -m 0750 -o root -g argos "$ROOT"
for d in ledger backup backup/mirror backup/dumps state receipts restore-inbox; do
  install -d -m 2770 -o root -g argos "$ROOT/$d"
done
install -d -m 0700 -o 999 -g 999 "$ROOT/mysql" "$ROOT/keyring"
# The keyring component does not create a missing file; an empty one is initialized on the
# first start. Never replace an existing keyring: the encrypted tables need it.
[ -e "$ROOT/keyring/component_keyring_file" ] \
  || install -m 0600 -o 999 -g 999 /dev/null "$ROOT/keyring/component_keyring_file"

# 4. What staging may read: the ledger and the dumps, read-only, under one rrsync root.
install -d -m 0750 -o root -g argos "$ROOT/pull" "$ROOT/pull/ledger" "$ROOT/pull/dumps"
for pair in "ledger:ledger" "backup/dumps:dumps"; do
  src="$ROOT/${pair%%:*}" dst="$ROOT/pull/${pair##*:}"
  grep -qs " $dst " /etc/fstab || echo "$src $dst none bind,ro 0 0" >> /etc/fstab
  mountpoint -q "$dst" || mount "$dst"
done

# 5. The forced commands.
if [ ! -x /usr/local/bin/rrsync ]; then
  for candidate in /usr/bin/rrsync /usr/share/doc/rsync/support/rrsync; do
    if [ -f "$candidate" ]; then install -m 0755 "$candidate" /usr/local/bin/rrsync; break; fi
  done
fi
[ -x /usr/local/bin/rrsync ] || { echo "rrsync not found: install rsync" >&2; exit 1; }
install -m 0755 "$HERE/argos-receive-receipt" /usr/local/bin/argos-receive-receipt

# 6. sshd: keys only, no forwarding or terminals for the three accounts.
conf=/etc/ssh/sshd_config.d/50-argos.conf
if [ ! -f "$conf" ]; then
  cat > "$conf" <<'CONF'
Match User argos-pull,argos-receipt,argos-restore
    AuthenticationMethods publickey
    PasswordAuthentication no
    PermitTTY no
    AllowTcpForwarding no
    AllowAgentForwarding no
    X11Forwarding no
    PermitTunnel no
CONF
  sshd -t && systemctl reload sshd
fi

# 7. firewalld: SSH from staging's address (the operator's own SSH rule is unchanged).
if [ "$STAGING" != "none" ] && command -v firewall-cmd >/dev/null; then
  firewall-cmd --permanent --new-zone=argos-staging 2>/dev/null || true
  firewall-cmd --permanent --zone=argos-staging --add-source="$STAGING"
  firewall-cmd --permanent --zone=argos-staging --add-service=ssh
  firewall-cmd --reload
fi

# 8. Keys: the ledger key (also in the owner's offline recovery kit) and staging's receipt key.
install -d -m 0750 -o root -g argos /etc/argos /etc/argos/keys
echo "Next: write /etc/argos/keys/ledger.key (argos-ops new-ledger-key), copy staging's"
echo "staging-receipt.pub to /etc/argos/keys/, fill /etc/argos/argos.env, and install the"
echo "authorized_keys lines (host/authorized_keys.example) with staging's address: $STAGING"
