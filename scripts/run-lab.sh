#!/usr/bin/env bash
# Build and run one vulnerable lab locally, then optionally expose it over a Cloudflare quick
# tunnel. Handles both lab shapes: a Docker Compose lab (e.g. assets/enterprise-base, the
# "ledgerly" base) and a single-container lab with a bare Dockerfile (e.g. northline-xss,
# tideport-sqli). The flag is generated per run and passed only at runtime via LAB_FLAG; it is
# never written to the image.
#
# Usage:
#   scripts/run-lab.sh <lab-dir> [options]
#
# Options:
#   --port N            Host port to publish (default: a free port chosen automatically)
#   --tunnel            After the app is healthy, open a Cloudflare quick tunnel and print the URL
#   --protocol P        cloudflared tunnel transport (quic|http2|auto; default: auto). Use http2
#                       on networks that block UDP/7844, where the default QUIC dial times out.
#   --slots "a=b,c=d"   LAB_SLOTS for a compose lab (selects vulnerable slot variants)
#   --flag FLAG{...}    Use this flag instead of generating one (must match FLAG{[A-Za-z0-9_-]{24,}})
#   --name NAME         Container/image name (default: the lab directory's basename)
#   --container-port N  Port the app listens on inside the container (default: 3000)
#   --no-build          Reuse the existing image instead of rebuilding
#   -h, --help          Show this help
#
# Examples:
#   scripts/run-lab.sh assets/enterprise-base --slots "invite.accept=unbound_email,attachment.fetch=any_member" --tunnel
#   scripts/run-lab.sh ../northline-xss --tunnel
set -euo pipefail

die() { echo "error: $*" >&2; exit 1; }

usage() { sed -n '2,25p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

LAB_DIR=""
HOST_PORT=""
CONTAINER_PORT="3000"
WANT_TUNNEL=0
PROTOCOL="auto"
SLOTS=""
FLAG=""
NAME=""
DO_BUILD=1

while [ $# -gt 0 ]; do
  case "$1" in
    --port) HOST_PORT="${2:?}"; shift 2 ;;
    --tunnel) WANT_TUNNEL=1; shift ;;
    --protocol) PROTOCOL="${2:?}"; shift 2 ;;
    --slots) SLOTS="${2:?}"; shift 2 ;;
    --flag) FLAG="${2:?}"; shift 2 ;;
    --name) NAME="${2:?}"; shift 2 ;;
    --container-port) CONTAINER_PORT="${2:?}"; shift 2 ;;
    --no-build) DO_BUILD=0; shift ;;
    -h|--help) usage 0 ;;
    -*) die "unknown option: $1 (try --help)" ;;
    *) [ -z "$LAB_DIR" ] || die "only one lab dir allowed"; LAB_DIR="$1"; shift ;;
  esac
done

[ -n "$LAB_DIR" ] || usage 1
[ -d "$LAB_DIR" ] || die "lab dir not found: $LAB_DIR"
command -v docker >/dev/null 2>&1 || die "docker is not on PATH"

[ -n "$NAME" ] || NAME="$(basename "$(cd "$LAB_DIR" && pwd)")"

# A free host port, if none was requested.
free_port() {
  if command -v python3 >/dev/null 2>&1; then
    python3 -c 'import socket;s=socket.socket();s.bind(("127.0.0.1",0));print(s.getsockname()[1]);s.close()'
  else
    echo $(( (RANDOM % 20000) + 20000 ))
  fi
}
[ -n "$HOST_PORT" ] || HOST_PORT="$(free_port)"

# A runtime flag, if none was supplied. Random, 32 chars of the flag alphabet. Read a bounded
# chunk and slice in the shell so no pipe closes early (which would trip pipefail via SIGPIPE).
if [ -z "$FLAG" ]; then
  rand="$(head -c 512 /dev/urandom | LC_ALL=C tr -dc 'A-Za-z0-9_-')"
  [ "${#rand}" -ge 32 ] || die "could not generate a random flag"
  FLAG="FLAG{${rand:0:32}}"
fi
case "$FLAG" in
  FLAG{*}) : ;;
  *) die "flag must be wrapped as FLAG{...}" ;;
esac
FLAG_SHA="$(printf '%s' "$FLAG" | sha256sum | cut -c1-12)"

COMPOSE_FILE=""
for f in compose.yaml compose.yml docker-compose.yaml docker-compose.yml; do
  [ -f "$LAB_DIR/$f" ] && { COMPOSE_FILE="$f"; break; }
done

LOCAL_URL="http://localhost:${HOST_PORT}"

echo "== run-lab =="
echo "  lab dir   : $LAB_DIR"
echo "  mode      : $([ -n "$COMPOSE_FILE" ] && echo "compose ($COMPOSE_FILE)" || echo "single container")"
echo "  name      : $NAME"
echo "  host port : $HOST_PORT -> container $CONTAINER_PORT"
echo "  flag      : generated (sha256 ${FLAG_SHA}...)  [not baked into the image]"
[ -n "$SLOTS" ] && echo "  slots     : $SLOTS"
echo

if [ -n "$COMPOSE_FILE" ]; then
  ( cd "$LAB_DIR"
    export APP_HOST_PORT="$HOST_PORT" APP_BIND="127.0.0.1" \
           LAB_SLOTS="$SLOTS" LAB_FLAG="$FLAG" LAB_PLAYER_PASSWORD="${LAB_PLAYER_PASSWORD:-Player-Pass-2026}"
    if [ "$DO_BUILD" -eq 1 ]; then docker compose up --build -d; else docker compose up -d; fi )
else
  [ -f "$LAB_DIR/Dockerfile" ] || die "no compose file and no Dockerfile in $LAB_DIR"
  if [ "$DO_BUILD" -eq 1 ]; then ( cd "$LAB_DIR" && docker build -t "$NAME" . ); fi
  docker rm -f "$NAME" >/dev/null 2>&1 || true
  docker run -d --name "$NAME" -p "127.0.0.1:${HOST_PORT}:${CONTAINER_PORT}" -e LAB_FLAG="$FLAG" "$NAME" >/dev/null
fi

printf 'waiting for %s/healthz ' "$LOCAL_URL"
healthy=0
for _ in $(seq 1 60); do
  if curl -fsS "${LOCAL_URL}/healthz" >/dev/null 2>&1; then healthy=1; break; fi
  printf '.'; sleep 2
done
echo
[ "$healthy" -eq 1 ] || die "app did not become healthy on ${LOCAL_URL} (check: docker ps / logs)"
echo "app is up: ${LOCAL_URL}"

if [ "$WANT_TUNNEL" -eq 0 ]; then
  echo
  echo "Run it on Cloudflare with:  cloudflared tunnel --url ${LOCAL_URL}"
  echo "Stop it with:               $([ -n "$COMPOSE_FILE" ] && echo "(cd $LAB_DIR && docker compose down)" || echo "docker rm -f $NAME")"
  exit 0
fi

command -v cloudflared >/dev/null 2>&1 || die "cloudflared is not on PATH (see docs/RUNBOOK.md for install)"

echo
echo "opening Cloudflare quick tunnel..."
TLOG="$(mktemp)"
CF_ARGS=(tunnel --url "$LOCAL_URL")
[ "$PROTOCOL" != "auto" ] && CF_ARGS+=(--protocol "$PROTOCOL")
cloudflared "${CF_ARGS[@]}" >"$TLOG" 2>&1 &
TPID=$!
trap 'kill "$TPID" 2>/dev/null || true; rm -f "$TLOG"' INT TERM EXIT

PUBLIC_URL=""
for _ in $(seq 1 30); do
  PUBLIC_URL="$(grep -oE 'https://[a-z0-9-]+\.trycloudflare\.com' "$TLOG" | head -n1 || true)"
  [ -n "$PUBLIC_URL" ] && break
  kill -0 "$TPID" 2>/dev/null || die "cloudflared exited early:\n$(cat "$TLOG")"
  sleep 1
done
[ -n "$PUBLIC_URL" ] || die "could not determine tunnel URL:\n$(cat "$TLOG")"

echo
echo "================================================================"
echo "  $NAME is live"
echo "  local  : $LOCAL_URL"
echo "  public : $PUBLIC_URL"
echo "  (tunnel is foreground; press Ctrl-C to close it, app keeps running)"
echo "================================================================"
wait "$TPID"
