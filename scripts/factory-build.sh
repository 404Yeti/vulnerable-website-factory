#!/usr/bin/env bash
# One command: build and deploy the next vulnerable lab, hands-off.
#
# This is the "one button" of the factory. With no arguments it:
#   1. picks the least-covered coverage cell (class x industry x difficulty) deterministically,
#   2. generates the build prompt for it,
#   3. runs your configured headless coding agent to build the lab from that prompt,
#   4. verifies it with check_lab.py,
#   5. appends the registry row, and
#   6. stands it up on a Cloudflare quick tunnel and prints the public URL.
#
# There is no typing about WHAT to build: the matrix decides. The only thing you configure once
# is WHICH coding agent does the build.
#
# Required: FACTORY_AGENT_CMD -- a command template your headless coding agent runs to build a
#   lab from a prompt file. {prompt_file}, {workdir} and {slug} are substituted. Examples:
#     export FACTORY_AGENT_CMD='cursor-agent --headless --prompt-file {prompt_file} --cwd {workdir}'
#     export FACTORY_AGENT_CMD='claude --dangerously-skip-permissions -p "$(cat {prompt_file})"'
#   (The agent must leave the finished lab in {workdir}/{slug} or {workdir}.)
#
# Options (all optional):
#   --industry X     Bias the pick to an industry (banking, education, healthcare, ...)
#   --class Vxx      Bias the pick to a vuln class (V01..V10)
#   --difficulty D   Bias the pick to a difficulty (easy|medium|hard|expert)
#   --workdir DIR    Where the lab is built (default: ./runs)
#   --protocol P     cloudflared transport (quic|http2|auto; default: auto). Use http2 where UDP is blocked.
#   --no-deploy      Build + verify + register, but do not open a tunnel
#   --no-register    Do not append the registry row
#   --dry-run        Plan only: pick the cell and write the prompt, then stop (no agent, no build)
#   -h, --help       Show this help
#
# Examples:
#   export FACTORY_AGENT_CMD='cursor-agent --headless --prompt-file {prompt_file} --cwd {workdir}'
#   scripts/factory-build.sh                       # build + deploy the next lab, hands-off
#   scripts/factory-build.sh --industry banking    # same, but bias to banking
#   scripts/factory-build.sh --dry-run             # just show what it would build
set -euo pipefail

HERE="$(cd "$(dirname "$0")" && pwd)"
die() { echo "error: $*" >&2; exit 1; }
usage() { sed -n '2,37p' "$0" | sed 's/^# \{0,1\}//'; exit "${1:-0}"; }

WORKDIR="$HERE/../runs"
PROTOCOL="auto"
DRY_RUN=0
DO_DEPLOY=1
DO_REGISTER=1
PASS=()  # selection filters forwarded to the orchestrator

while [ $# -gt 0 ]; do
  case "$1" in
    --industry) PASS+=(--industry "${2:?}"); shift 2 ;;
    --class) PASS+=(--class "${2:?}"); shift 2 ;;
    --difficulty) PASS+=(--difficulty "${2:?}"); shift 2 ;;
    --workdir) WORKDIR="${2:?}"; shift 2 ;;
    --protocol) PROTOCOL="${2:?}"; shift 2 ;;
    --no-deploy) DO_DEPLOY=0; shift ;;
    --no-register) DO_REGISTER=0; shift ;;
    --dry-run) DRY_RUN=1; shift ;;
    -h|--help) usage 0 ;;
    *) die "unknown option: $1 (try --help)" ;;
  esac
done

ARGS=(--workdir "$WORKDIR" "${PASS[@]+"${PASS[@]}"}")

# Plan-only: no agent needed. Shows the chosen cell and writes the prompt.
if [ "$DRY_RUN" -eq 1 ]; then
  exec python3 "$HERE/build_challenge.py" "${ARGS[@]}"
fi

[ -n "${FACTORY_AGENT_CMD:-}" ] || die "FACTORY_AGENT_CMD is not set. Point it at your headless coding agent, e.g.:
  export FACTORY_AGENT_CMD='cursor-agent --headless --prompt-file {prompt_file} --cwd {workdir}'
Or run with --dry-run to see what would be built without an agent."

ARGS+=(--agent-cmd "$FACTORY_AGENT_CMD" --protocol "$PROTOCOL")
[ "$DO_REGISTER" -eq 1 ] && ARGS+=(--register)
[ "$DO_DEPLOY" -eq 1 ] && ARGS+=(--deploy)

exec python3 "$HERE/build_challenge.py" "${ARGS[@]}"
