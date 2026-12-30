#!/bin/sh
# Encrypted backup of state, artifacts and evidence to the public certificate in config/backup-cert.pem.
# The private key is never on this host. Plaintext exists only in the worker's memory-backed /tmp.
set -eu
(set -o pipefail) 2>/dev/null && set -o pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
. deploy/env.sh
[ -f deploy/.env ] && { set -a; . deploy/.env; set +a; }
cert="$ORCH_HOME/config/backup-cert.pem"
[ -f "$cert" ] || { echo "no $cert; refusing to write an unencrypted backup" >&2; exit 1; }
out="$ORCH_HOME/backups"
free=$(df -Pm "$out" | awk 'NR==2{print $4}')
[ "$free" -ge "${ORCH_BACKUP_MIN_FREE_MB:-1024}" ] || { echo "only ${free} MB free; no backup written" >&2; exit 1; }
dc="docker compose -f deploy/compose.yaml -p ${COMPOSE_PROJECT:-factory-orchestrator}"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
umask 077
trap '$dc exec -T worker rm -rf "/tmp/$stamp" >/dev/null 2>&1 || true; rm -f "$out/$stamp.part"' EXIT
$dc exec -T worker python -m orch backup "/tmp/$stamp" >/dev/null
$dc exec -T worker tar -C /tmp -cf - "$stamp" \
  | openssl cms -encrypt -binary -stream -aes-256-gcm -outform DER -out "$out/$stamp.part" "$cert"
[ -s "$out/$stamp.part" ]
mv "$out/$stamp.part" "$out/$stamp.tar.cms"
ls -1t "$out"/*.tar.cms | tail -n +$((${ORCH_BACKUP_KEEP:-7} + 1)) | xargs -r rm -f --
echo "$out/$stamp.tar.cms"
