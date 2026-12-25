#!/usr/bin/env bash
# Start here. One script that gets the factory ready and opens it — so you never touch the
# individual scripts by hand. It:
#
#   1. checks the tools it needs (python3 required; docker/cloudflared/node checked and explained),
#   2. builds the bundled skill doc so everything is generated and in place,
#   3. runs the connect-your-AI wizard (pick Claude/Codex/Cursor/Gemini, install it, sign in), and
#   4. opens the web console in your browser — the button that builds & deploys labs.
#
# Just run:
#   ./start.sh
#
# Options:
#   --no-console     Set everything up, but don't launch the console at the end
#   --skip-setup     Don't run the AI wizard (assume your AI is already connected)
#   --reconfigure    Re-run the AI wizard even if an AI is already connected
#   --no-build       Skip rebuilding the bundled skill doc
#   --host HOST      Console bind host (default 127.0.0.1)
#   --port PORT      Console port (default 8099)
#   -y, --yes        Non-interactive: don't prompt; skip the wizard if no AI is connected yet
#   -h, --help       Show this help
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
cd "$HERE"

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
ok()   { printf '  \033[32m\xe2\x9c\x93\033[0m %s\n' "$*"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$*"; }
die()  { printf '\033[31merror:\033[0m %s\n' "$*" >&2; exit 1; }
usage() { sed -n '2,21p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

NO_CONSOLE=0; SKIP_SETUP=0; RECONFIGURE=0; NO_BUILD=0; YES=0
HOST="127.0.0.1"; PORT="8099"
while [ $# -gt 0 ]; do
  case "$1" in
    --no-console) NO_CONSOLE=1; shift ;;
    --skip-setup) SKIP_SETUP=1; shift ;;
    --reconfigure) RECONFIGURE=1; shift ;;
    --no-build) NO_BUILD=1; shift ;;
    --host) HOST="${2:?}"; shift 2 ;;
    --port) PORT="${2:?}"; shift 2 ;;
    -y|--yes) YES=1; shift ;;
    -h|--help) usage 0 ;;
    *) die "unknown option: $1 (try --help)" ;;
  esac
done

PY="${PYTHON:-python3}"

bold "Vulnerable Website Factory — setup"

# 1. Preflight. python3 is required; the rest are explained, not fatal, so setup still completes.
echo "Checking tools:"
command -v "$PY" >/dev/null 2>&1 || die "python3 is required but not found. Install Python 3.10+ and re-run."
ok "python3 ($("$PY" -c 'import platform;print(platform.python_version())'))"
if command -v docker >/dev/null 2>&1; then ok "docker"; else warn "docker not found — needed to build & run labs. Install Docker to deploy."; fi
if command -v cloudflared >/dev/null 2>&1; then ok "cloudflared"; else warn "cloudflared not found — needed only for a public URL. The console still runs labs locally without it."; fi
if command -v npm >/dev/null 2>&1 || command -v node >/dev/null 2>&1; then ok "node/npm"; else warn "node/npm not found — needed only to install npm-based AI CLIs (Claude Code, Codex, Gemini)."; fi

# 2. Generate artifacts so everything is in place.
if [ "$NO_BUILD" -eq 0 ]; then
  echo; echo "Building the bundled skill doc:"
  "$PY" scripts/build_bundle.py >/dev/null && ok "dist/vulnerable-website-factory.full.md"
fi

# 3. Connect the AI. Skip if already connected unless --reconfigure.
connected=0
if [ -n "${FACTORY_AGENT_CMD:-}" ]; then connected=1; fi
if "$PY" scripts/factory_setup.py --status 2>/dev/null | grep -q "command  : [^(]"; then connected=1; fi

if [ "$SKIP_SETUP" -eq 1 ]; then
  echo; echo "Skipping AI setup (--skip-setup)."
elif [ "$connected" -eq 1 ] && [ "$RECONFIGURE" -eq 0 ]; then
  echo; bold "Your AI is already connected:"
  "$PY" scripts/factory_setup.py --status || true
  echo "  (re-run with --reconfigure to change it)"
elif [ "$YES" -eq 1 ]; then
  echo; warn "No AI connected and --yes given: skipping the wizard. Run ./start.sh without --yes,"
  warn "or 'scripts/factory_setup.py', to connect one. Preview and dry run work without it."
else
  echo; bold "Let's connect your AI (the agent that builds the labs):"
  "$PY" scripts/factory_setup.py || warn "AI setup did not complete — you can re-run it with 'scripts/factory_setup.py'."
fi

# 4. Open the console.
if [ "$NO_CONSOLE" -eq 1 ]; then
  echo; ok "Setup complete. Start the console any time with: scripts/factory_web.py"
  exit 0
fi
echo; bold "Opening the console at http://${HOST}:${PORT}  (Ctrl-C to stop)"
exec "$PY" scripts/factory_web.py --host "$HOST" --port "$PORT"
