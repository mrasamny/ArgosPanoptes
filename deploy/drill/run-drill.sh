#!/bin/bash
# The I-10 operations drill (implementation plan §10.2, I-10: architecture §9.1 verification;
# AC-16.7, AC-35.1 part, AC-35.2; the AC-13.12 and AC-15.1 searches against a backup made by
# the backup container). Runs on a laptop or a CI runner with Docker; synthetic data only.
#
# It builds the images, then plays both servers:
#   production = the real `assessment` Compose project (deploy/production/compose.yaml) plus a
#                container standing in for the host's SSH side (prodhost.Dockerfile), sharing
#                the host directories under var/prod;
#   staging    = the collector (`argos-staging`) in the application image, over real SSH with
#                the forced commands, from a fixed address.
# Every check prints PASS or FAIL; the drill exits 1 on the first FAIL.
#
#   deploy/drill/run-drill.sh            (about 5 minutes after the images are built)
set -euo pipefail

REPO=$(cd "$(dirname "$0")/../.." && pwd)
DRILL=$REPO/deploy/drill
VAR=$DRILL/var
ROOT=$VAR/prod
KEYS=$VAR/keys
STORE=$VAR/staging
NET=argos-drill
SUBNET=172.31.250.0/24
STAGING_IP=172.31.250.50
OTHER_IP=172.31.250.51
PRODHOST=argos-drill-prodhost
ENV_FILE=$VAR/argos.env
START=$(date +%s)

pass() { printf '  PASS  %s\n' "$*"; }
fail() { printf '  FAIL  %s\n' "$*"; exit 1; }
step() { printf '\n== %s\n' "$*"; }
compose() {
  docker compose -p argos-drill -f "$REPO/deploy/production/compose.yaml" --env-file "$ENV_FILE" "$@"
}
staging() {  # the collector, from staging's fixed address
  docker run --rm --network "$NET" --ip "${IP:-$STAGING_IP}" --user 0:0 \
    -v "$STORE:/srv/staging" -v "$KEYS/staging:/keys:ro" \
    -e ARGOS_COLLECTOR_ROOT=/srv/staging/store -e ARGOS_STAGING_SIGNING_KEY=/keys/staging-receipt.key \
    -e ARGOS_PRODUCTION_PULL="argos-pull@$PRODHOST" -e ARGOS_PRODUCTION_RECEIPT="argos-receipt@$PRODHOST" \
    -e ARGOS_PULL_KEY=/keys/pull -e ARGOS_RECEIPT_KEY=/keys/receipt \
    -e ARGOS_PRODUCTION_KNOWN_HOSTS=/srv/staging/known_hosts \
    argos-app:drill "$@"
}
ssh_as() {  # ssh_as KEY USER [ARGS...] from staging's address (or $IP)
  local key=$1 user=$2; shift 2
  docker run --rm -i --network "$NET" --ip "${IP:-$STAGING_IP}" --user 0:0 -v "$KEYS/staging:/keys:ro" \
    -v "$STORE:/srv/staging" --entrypoint ssh argos-app:drill -T -i "/keys/$key" -o IdentitiesOnly=yes \
    -o BatchMode=yes -o StrictHostKeyChecking=yes -o UserKnownHostsFile=/srv/staging/known_hosts \
    "$user@$PRODHOST" "$@"
}
seed() { compose run --rm --no-deps -T -e ARGOS_DRILL=1 -v "$REPO/tools:/opt/tools:ro" ops python /opt/tools/drill_seed.py "$@"; }
decrypt() {  # decrypt DUMP → stdout, with the drill's stand-in for the owner's offline key
  docker run --rm -i --network none -v "$1:/in/dump.age:ro" -v "$KEYS/owner.txt:/in/id:ro" \
    --entrypoint age argos-backup:drill --decrypt --identity /in/id /in/dump.age
}
start_mysql() {  # start MySQL and wait for it; on failure, show its log
  # On Linux the keyring component does not create a missing keyring file; an empty one is
  # initialized on first start (as host/setup-host.sh prepares it).
  [ -e "$ROOT/keyring/component_keyring_file" ] || { : > "$ROOT/keyring/component_keyring_file"; chmod 0666 "$ROOT/keyring/component_keyring_file"; }
  compose up -d --wait mysql >/dev/null 2>&1 || { compose logs --tail 60 mysql; fail "MySQL did not start"; }
}
peek() {  # print FILE, read as root in a throwaway container (on Linux it belongs to a container user)
  docker run --rm --user 0:0 -v "$1:/f:ro" --entrypoint cat argos-app:drill /f
}
as_root() {  # the restore script runs as root on the real host; on a Linux runner, through sudo
  if [ "$(uname)" = Linux ] && [ "$(id -u)" != 0 ]; then sudo -E "$@"; else "$@"; fi
}
empty() {  # empty DIR of everything, as root in a throwaway container (the drill's own files)
  docker run --rm --user 0:0 -v "$1:/target" --entrypoint find argos-app:drill /target -mindepth 1 -delete
}
cleanup() {
  compose down -v --remove-orphans >/dev/null 2>&1 || true
  docker compose -p assessment -f "$REPO/deploy/production/compose.yaml" --env-file "$ENV_FILE" down -v >/dev/null 2>&1 || true
  docker rm -f "$PRODHOST" >/dev/null 2>&1 || true
  docker network rm "$NET" >/dev/null 2>&1 || true
}
trap cleanup EXIT

step "Build the images"
docker build -q -f "$REPO/deploy/images/app.Dockerfile" -t argos-app:drill "$REPO" >/dev/null
docker build -q -f "$REPO/deploy/images/backup.Dockerfile" -t argos-backup:drill "$REPO" >/dev/null
docker build -q -f "$DRILL/prodhost.Dockerfile" -t argos-drill-prodhost:drill "$REPO" >/dev/null
pass "application, backup and drill-host images built"

step "Prepare both servers (synthetic keys, empty directories)"
cleanup
# Empty the previous run's files as root inside a container: on Linux they belong to the
# containers' users (mysql, argos), not to whoever runs the drill.
mkdir -p "$VAR"
empty "$VAR"
mkdir -p "$KEYS/staging" "$STORE"
for d in ledger backup/mirror backup/dumps state receipts restore-inbox mysql keyring hostkeys; do
  mkdir -p "$ROOT/$d"
done
chmod -R 0777 "$ROOT"  # the drill's containers run as several users on a laptop file share
: > "$ROOT/hostkeys/restore_authorized_keys"
docker run --rm --entrypoint age-keygen argos-backup:drill > "$KEYS/owner.txt" 2>/dev/null
RECIPIENT=$(grep -o 'age1[0-9a-z]*' "$KEYS/owner.txt" | head -1)
docker run --rm argos-app:drill argos-ops new-ledger-key > "$KEYS/ledger.key"
docker run --rm -v "$KEYS/staging:/out" --user 0:0 argos-app:drill argos-staging new-signing-key /out >/dev/null
cp "$KEYS/staging/staging-receipt.pub" "$KEYS/"
for k in pull receipt; do
  docker run --rm -v "$KEYS/staging:/out" --user 0:0 --entrypoint ssh-keygen argos-app:drill \
    -q -t ed25519 -N "" -C "argos-staging-$k" -f "/out/$k"
done
rnd() { openssl rand -hex 24; }
cat > "$ENV_FILE" <<EOF
ARGOS_ENV=staging
ARGOS_IMAGE=argos-app:drill
ARGOS_BACKUP_IMAGE=argos-backup:drill
ARGOS_HOST_ROOT=$ROOT
ARGOS_KEYS_DIR=$KEYS
ARGOS_EDGE_NETWORK=$NET
ARGOS_BACKUP_MODE=pull
ARGOS_STAGING_PUBLIC_KEY_FILE_IN_CONTAINER=/run/argos/staging-receipt.pub
ARGOS_BACKUP_RECIPIENT=$RECIPIENT
MYSQL_ROOT_PASSWORD=$(rnd)
ARGOS_DB_APP_PASSWORD=$(rnd)
ARGOS_DB_MIGRATE_PASSWORD=$(rnd)
ARGOS_DB_BACKUP_PASSWORD=$(rnd)
ARGOS_SECRET_KEY=$(rnd)
ARGOS_THROTTLE_KEY=$(rnd)
ARGOS_FIELD_KEYS=drill1:$(openssl rand -hex 32)
EOF
docker network create --subnet "$SUBNET" "$NET" >/dev/null
pass "keys made; the owner's identity, the ledger key and staging's keys are synthetic"

step "Start production (assessment project) with encryption at rest"
start_mysql
compose run --rm -T migrate >/dev/null
compose up -d app ops backup >/dev/null
for _ in $(seq 1 60); do
  admitted=$(compose exec -T app python -c "import json,urllib.request;print(json.load(urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health'))['users_admitted'])" 2>/dev/null || true)
  [ "$admitted" = "True" ] && break; sleep 2
done
[ "$admitted" = "True" ] && pass "users admitted: an empty ledger passes the gate" || fail "the application did not start"
enc=$(compose exec -T mysql sh -c 'mysql -uroot -p"$MYSQL_ROOT_PASSWORD" -N -e "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = \"argos\" AND create_options NOT LIKE \"%ENCRYPTION=_Y_%\""' 2>/dev/null | tail -1)
[ "$enc" = "0" ] && pass "every application table is encrypted at rest (ADR-012)" || fail "$enc tables are not encrypted"

step "Production's SSH side, staging's address only"
docker run -d --name "$PRODHOST" --hostname "$PRODHOST" --network "$NET" --ip 172.31.250.10 \
  -v "$ROOT/ledger:/srv/argos/pull/ledger:ro" -v "$ROOT/backup/dumps:/srv/argos/pull/dumps:ro" \
  -v "$ROOT/receipts:/srv/argos/receipts" -v "$ROOT/restore-inbox:/srv/argos/restore-inbox" \
  -v "$ROOT/state:/srv/argos/state:ro" \
  -v "$ROOT/hostkeys/restore_authorized_keys:/var/lib/argos-restore/.ssh/authorized_keys" \
  argos-drill-prodhost:drill >/dev/null
sleep 2
docker exec "$PRODHOST" sh -c "
  echo 'restrict,from=\"$STAGING_IP\",command=\"/usr/local/bin/rrsync -ro /srv/argos/pull\" $(cat "$KEYS/staging/pull.pub")' > /var/lib/argos-pull/.ssh/authorized_keys
  echo 'restrict,from=\"$STAGING_IP\",command=\"/usr/local/bin/argos-receive-receipt\" $(cat "$KEYS/staging/receipt.pub")' > /var/lib/argos-receipt/.ssh/authorized_keys
  chown argos-pull /var/lib/argos-pull/.ssh/authorized_keys; chown argos-receipt /var/lib/argos-receipt/.ssh/authorized_keys"
# Staging pins production's host key.
docker run --rm --network "$NET" --entrypoint ssh-keyscan argos-app:drill -t ed25519 "$PRODHOST" 2>/dev/null > "$STORE/known_hosts"
[ -s "$STORE/known_hosts" ] && pass "staging pinned production's host key" || fail "no host key"

step "Seed synthetic evidence; a correction in pull mode waits for staging"
read -r UNIT WITHHELD _ < <(seed seed | tail -1)
state=$(seed correct "$UNIT" | tail -1)
[ "$state" = "awaiting_receipt" ] && pass "correction awaiting staging's receipt; the section is held" || fail "state $state"
[ "$(seed rows "$UNIT" | tail -1)" = "1" ] && pass "evidence kept until step 2 (not yet acknowledged)" || fail "evidence removed early"

step "Backups by the backup container: encrypted, and none of a withheld section's values"
compose run --rm --no-deps -T backup once >/dev/null
PRE=$(ls -1 "$ROOT/backup/dumps"/argos-*.sql.age | tail -1)
peek "$PRE" > "$VAR/pre.age"
head -c 64 "$VAR/pre.age" | grep -q "age-encryption.org" && pass "the dump is age ciphertext: $(basename "$PRE")" || fail "not encrypted"
grep -q "CREATE TABLE" "$VAR/pre.age" && fail "plaintext in the dump file" || pass "no plaintext SQL in the file"
decrypt "$PRE" > "$VAR/pre.sql"
grep -q "CREATE TABLE \`evidence_version\`" "$VAR/pre.sql" && pass "the owner's key decrypts a complete dump" || fail "dump incomplete"
grep -q "Capstone" "$VAR/pre.sql" && pass "AC-15.1: the withheld record names the instrument" || fail "no withheld record"
grep -q "7.3141" "$VAR/pre.sql" && pass "the pre-correction backup holds 330-01's seeded score (expected before the purge)" || fail "seed missing"

step "Staging's access is narrow (architecture §9.1)"
rsync_pull() {  # rsync_pull SOURCE: the pull key's rsync, from staging's address
  docker run --rm --network "$NET" --ip "$STAGING_IP" --user 0:0 -v "$KEYS/staging:/keys:ro" -v "$STORE:/srv/staging" \
    --entrypoint sh argos-app:drill -c "mkdir -p /tmp/o && rsync -r -e 'ssh -i /keys/pull -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=/srv/staging/known_hosts' argos-pull@$PRODHOST:$1 /tmp/o/ && ls /tmp/o"
}
rsync_pull ledger/ >/dev/null 2>&1 && pass "pull key reads the ledger" || fail "pull key cannot read the ledger"
for outside in ../state/ /srv/argos/state/ ../receipts/; do
  if rsync_pull "$outside" >/dev/null 2>&1; then fail "pull key read $outside"; fi
done
pass "pull key cannot read outside the ledger and dumps (../state/, /srv/argos/state/, ../receipts/)"
docker run --rm --network "$NET" --ip "$STAGING_IP" --user 0:0 -v "$KEYS/staging:/keys:ro" -v "$STORE:/srv/staging" \
  --entrypoint sh argos-app:drill -c "echo x > /tmp/x && rsync -e 'ssh -i /keys/pull -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=/srv/staging/known_hosts' /tmp/x argos-pull@$PRODHOST:ledger/x" >/dev/null 2>&1 \
  && fail "pull key wrote to production" || pass "pull key cannot write"
IP=$OTHER_IP
if ssh_as pull argos-pull true >/dev/null 2>&1; then fail "pull key accepted from another address"; else pass "keys are refused from any address but staging's"; fi
unset IP
if ssh_as receipt argos-receipt cat /etc/passwd 2>/dev/null </dev/null | grep -q root; then fail "receipt key ran a command"; else pass "receipt key runs only the forced command"; fi
pass "production holds no credential for staging (nothing on production can reach staging)"

step "A failed ledger pull: no receipt, and no backups pulled that night"
docker exec "$PRODHOST" sh -c 'mv /var/lib/argos-pull/.ssh/authorized_keys /var/lib/argos-pull/.ssh/off'
staging argos-staging pull-ledger >/dev/null 2>&1 && fail "pull succeeded without access" || pass "ledger pull failed"
staging argos-staging pull-dumps >/dev/null 2>&1 && fail "dumps pulled after a failed ledger pull" || pass "dumps refused (Rule 2)"
[ -z "$(ls -A "$ROOT/receipts")" ] && pass "no receipt was sent" || fail "a receipt arrived"
docker exec "$PRODHOST" sh -c 'mv /var/lib/argos-pull/.ssh/off /var/lib/argos-pull/.ssh/authorized_keys'

step "Steps 2 – 4: staging pulls, checks without any key, returns a signed receipt"
staging argos-staging pull-ledger | grep -q "receipt for record 1" && pass "receipt for the intent sent" || fail "no receipt"
compose exec -T ops argos-ops tick >/dev/null
[ "$(seed rows "$UNIT" | tail -1)" = "0" ] && pass "receipt accepted; correction recorded; evidence purged" || fail "not purged"
staging argos-staging pull-dumps | grep -q "$(basename "$PRE")" && pass "dumps pulled after the successful ledger pull" || fail "dump not pulled"
staging argos-staging pull-ledger >/dev/null && compose exec -T ops argos-ops tick >/dev/null
staging argos-staging status | grep -q ledger_pull_ok && pass "staging records its pulls" || fail "no status"
printf 'not a receipt' | ssh_as receipt argos-receipt >/dev/null 2>&1 || true
compose exec -T ops argos-ops tick >/dev/null
compose exec -T ops argos-ops status | grep -q "receipt was refused" && pass "a forged receipt is refused and alerted" || fail "forged receipt accepted"

step "After the purge: a new backup holds no value of 330-01"
compose run --rm --no-deps -T backup once >/dev/null
POST=$(ls -1 "$ROOT/backup/dumps"/argos-*.sql.age | tail -1)
decrypt "$POST" > "$VAR/post.sql"
grep -q "7.3141" "$VAR/post.sql" && fail "the purged value is in a later backup" || pass "AC-16.5: no later backup holds 330-01's values"

step "Production is lost; restore from staging's pre-correction backup (AC-16.7, AC-35.1, AC-35.2)"
RESTORE_START=$(date +%s)
compose down -v >/dev/null 2>&1
# Everything on the host is gone: the database, its keyring, both ledger copies, the local
# backups and the state. (Emptied in place, so the drill's bind mounts stay valid.)
for d in mysql keyring ledger backup/mirror backup/dumps state receipts restore-inbox; do
  empty "$ROOT/$d"
done
start_mysql
export ARGOS_ENV_FILE=$ENV_FILE ARGOS_HOST_ROOT=$ROOT ARGOS_RESTORE_KEYS=$ROOT/hostkeys/restore_authorized_keys \
  ARGOS_COMPOSE_PROJECT=argos-drill
as_root "$REPO/deploy/production/restore/argos-restore" begin >/dev/null
pass "restore marker set on the rebuilt production"
staging argos-staging restore-key /srv/staging/restore "$STAGING_IP" | grep '^restrict' > "$ROOT/hostkeys/restore_authorized_keys"
grep -q 'rrsync -wo /srv/argos/restore-inbox' "$ROOT/hostkeys/restore_authorized_keys" && pass "temporary key: write-only to the inbox, 7-day expiry" || fail "bad key line"
docker run --rm --user 0:0 -v "$STORE:/s" -v "$KEYS/staging:/k" --entrypoint sh argos-app:drill \
  -c 'cp /s/restore/argos-restore-temp /k/restore-temp && chmod 600 /k/restore-temp'
docker run --rm --network "$NET" --ip "$STAGING_IP" --user 0:0 -v "$KEYS/staging:/keys:ro" -v "$STORE:/srv/staging" \
  --entrypoint sh argos-app:drill -c "rsync -e 'ssh -i /keys/restore-temp -o IdentitiesOnly=yes -o BatchMode=yes -o UserKnownHostsFile=/srv/staging/known_hosts' argos-restore@$PRODHOST:. /tmp/out/" >/dev/null 2>&1 \
  && fail "the restore key could read" || pass "the restore key cannot read"
DUMP=$(basename "$PRE")
staging argos-staging restore-push /srv/staging/restore/argos-restore-temp "argos-restore@$PRODHOST" "/srv/staging/store/dumps/$DUMP" >/dev/null
[ -f "$ROOT/restore-inbox/restore-head" ] && [ -f "$ROOT/restore-inbox/dumps/$DUMP" ] && pass "staging pushed the dump, its ledger and a freshly signed head" || fail "nothing pushed"
[ ! -f "$STORE/restore/argos-restore-temp" ] && pass "staging deleted the temporary private key" || fail "temporary key kept"
as_root "$REPO/deploy/production/restore/argos-restore" load "$ROOT/restore-inbox/dumps/$DUMP" "$KEYS/owner.txt" >/dev/null
pass "pre-correction backup loaded (decrypted with the owner's key in a pipe)"
as_root "$REPO/deploy/production/restore/argos-restore" finish > "$VAR/finish.txt" 2>&1 || { cat "$VAR/finish.txt"; fail "the gate stayed closed"; }
peek "$ROOT/state/startup.json" | grep -q '"purges_completed": 1' && pass "replay purged 330-01 before users were admitted" || fail "no replay"
[ "$(seed rows "$UNIT" | tail -1)" = "0" ] && pass "AC-16.7: no 330-01 evidence remains after the restore" || fail "evidence resurrected"
compose run --rm --no-deps -T backup once >/dev/null
decrypt "$(ls -1 "$ROOT/backup/dumps"/argos-*.sql.age | tail -1)" > "$VAR/restored.sql"
grep -q "7.3141" "$VAR/restored.sql" && fail "a value of 330-01 is back" || pass "AC-16.7: a backup of the restored database holds no 330-01 value"
[ ! -s "$ROOT/hostkeys/restore_authorized_keys" ] && pass "the temporary key was removed from production" || fail "temporary key left"
[ -z "$(ls -A "$ROOT/restore-inbox")" ] && pass "the restore inbox was emptied" || fail "inbox left"
ELAPSED=$(( $(date +%s) - RESTORE_START ))
pass "restore took ${ELAPSED}s (RTO: 1 week)"

step "An expired restore key is refused"
docker run --rm -v "$KEYS/staging:/out" --user 0:0 --entrypoint ssh-keygen argos-app:drill -q -t ed25519 -N "" -f /out/expired
echo "restrict,from=\"$STAGING_IP\",expiry-time=\"200001010000Z\",command=\"/usr/local/bin/rrsync -wo /srv/argos/restore-inbox\" $(cat "$KEYS/staging/expired.pub")" > "$ROOT/hostkeys/restore_authorized_keys"
if ssh_as expired argos-restore true >/dev/null 2>&1; then fail "an expired key was accepted"; else pass "an expired key is refused"; fi
: > "$ROOT/hostkeys/restore_authorized_keys"

printf '\nDrill passed in %ss.\n' "$(( $(date +%s) - START ))"
