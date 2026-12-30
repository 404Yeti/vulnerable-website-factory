#!/bin/sh
# Reads a DECRYPTED backup tar on stdin, so the private key never has to be on this host.
#   --check  restores into the container's memory only and verifies it; live data is untouched
#   --apply  replaces live data; the previous data is kept in the volume under pre-restore-*
set -eu
cd "$(dirname "$(readlink -f "$0")")/.."
. deploy/env.sh
dc="docker compose -f deploy/compose.yaml -p ${COMPOSE_PROJECT:-factory-orchestrator}"
mode="${1:-}"
[ "$mode" = --check ] || [ "$mode" = --apply ] || { echo "usage: restore.sh --check|--apply < backup.tar" >&2; exit 2; }
if [ "$mode" = --apply ]; then
  trap '$dc up -d --no-build' EXIT   # a failed restore must not leave the service stopped
  $dc stop worker console
fi
$dc run --rm --no-deps -T --entrypoint sh worker -c '
  set -eu
  mkdir /tmp/in; tar -C /tmp/in -xf -
  python -m orch --data /tmp/none restore /tmp/in/* /tmp/out >/dev/null   # refuses a damaged backup
  python -m orch --data /tmp/out audit verify
  python -c "from orch import db; s=db.Store(\"/tmp/out\"); print({t: s.one(f\"SELECT COUNT(*) n FROM {t}\")[\"n\"] for t in (\"users\",\"apps\",\"workflows\",\"jobs\",\"audit\")})"
  if [ "$1" = --apply ]; then
    old=/data/pre-restore-$(date -u +%Y%m%dT%H%M%SZ); mkdir "$old"
    for f in /data/state.db* /data/artifacts /data/evidence; do [ -e "$f" ] && mv "$f" "$old/"; done
    cp -r /tmp/out/. /data/
    echo "restored; previous data is in $old"
  else
    echo "restore check passed; live data untouched"
  fi
' sh "$mode"
