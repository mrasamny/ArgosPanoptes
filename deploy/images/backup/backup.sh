#!/bin/bash
# Nightly encrypted dumps of the application database to the local backup volume
# (architecture §17.4; D-099, D-100). Each file is encrypted to the owner's offline age public
# key before anything is written: the plaintext exists only in the pipe. Files are written
# under a hidden temporary name, synced, then renamed, so staging never pulls a partial file.
#
#   argos-backup run     wait for ARGOS_BACKUP_HOUR (UTC) each day, then dump
#   argos-backup once    dump now
#
# Environment: ARGOS_DB_HOST (mysql), ARGOS_DB_NAME (argos), ARGOS_DB_BACKUP_PASSWORD,
# ARGOS_BACKUP_RECIPIENT (age1…), ARGOS_BACKUP_HOUR (2), ARGOS_BACKUP_KEEP (14).
set -euo pipefail
umask 027

DUMPS=${ARGOS_DUMP_DIR:-/srv/argos/dumps}
HOST=${ARGOS_DB_HOST:-mysql}
NAME=${ARGOS_DB_NAME:-argos}
HOUR=${ARGOS_BACKUP_HOUR:-2}
KEEP=${ARGOS_BACKUP_KEEP:-14}
: "${ARGOS_BACKUP_RECIPIENT:?the age public key of the owner is required}"
: "${ARGOS_DB_BACKUP_PASSWORD:?}"

log() { printf '{"time":"%s","logger":"argos.backup","message":"%s"}\n' "$(date -u +%FT%TZ)" "$*"; }

dump_once() {
  local ts out tmp defaults
  ts=$(date -u +%Y%m%dT%H%M%SZ)
  out="$DUMPS/argos-$ts.sql.age"
  tmp="$DUMPS/.argos-$ts.sql.age.partial"
  defaults=$(mktemp)
  trap 'rm -f "$defaults" "$tmp"' RETURN
  printf '[client]\nuser=backup\npassword=%s\nhost=%s\n' "$ARGOS_DB_BACKUP_PASSWORD" "$HOST" > "$defaults"
  # A consistent snapshot without locking writers (InnoDB). No binary log exists (DB-09).
  mysqldump --defaults-extra-file="$defaults" --single-transaction --quick --triggers \
    --add-drop-trigger --hex-blob --no-tablespaces --set-gtid-purged=OFF --databases "$NAME" \
    | age --encrypt --recipient "$ARGOS_BACKUP_RECIPIENT" --output "$tmp"
  sync "$tmp"
  mv "$tmp" "$out"
  sync "$DUMPS"
  log "backup written: $(basename "$out")"
  # Keep the newest $KEEP on the host; staging keeps its own nightly and monthly copies.
  ls -1 "$DUMPS"/argos-*.sql.age 2>/dev/null | sort | head -n "-$KEEP" | while read -r old; do
    rm -f -- "$old"
    log "backup removed by retention: $(basename "$old")"
  done
}

case "${1:-run}" in
  once)
    dump_once
    ;;
  run)
    last=""
    while true; do
      today=$(date -u +%F)
      if [ "$(date -u +%-H)" -ge "$HOUR" ] && [ "$last" != "$today" ]; then
        if dump_once; then last=$today; else log "backup failed; retrying in 10 minutes"; fi
      fi
      sleep 600
    done
    ;;
  *)
    echo "usage: argos-backup run|once" >&2
    exit 2
    ;;
esac
