#!/usr/bin/env python3
"""Orchestrate one end-to-end challenge build: select -> prompt -> (agent build) -> verify ->
register -> deploy. This is the glue that turns the deterministic selector into a hands-off
pipeline; the only non-deterministic stage is the agent build, which is pluggable via
``--agent-cmd`` so any coding-agent CLI can fill it.

Stages:
  1. select      scripts/select_challenge.py picks the least-covered cell and a build prompt
  2. prompt      the prompt is written to <workdir>/BUILD_PROMPT.txt
  3. build       run --agent-cmd to build the lab (or stop here for a manual/worker build)
  4. verify      scripts/check_lab.py on the built lab (gate)
  5. register    append a row to coverage/registry.json (so the next selection accounts for it)
  6. deploy      scripts/run-lab.sh --tunnel (optional)

Examples:
  # plan only: choose the cell and write the prompt, do nothing else
  scripts/build_challenge.py --workdir runs

  # full hands-off loop with a coding-agent CLI ({prompt_file} and {workdir} are substituted)
  scripts/build_challenge.py --workdir runs --industry education \
    --agent-cmd 'my-agent --file {prompt_file} --cwd {workdir}' --register --deploy

  # resume after a manual/worker build: verify an existing lab, then register + deploy
  scripts/build_challenge.py --verify-only runs/education-v05 \
    --class V05 --industry education --difficulty easy --register --deploy
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import select_challenge as sc  # noqa: E402

DEFAULT_REGISTRY = ROOT / "coverage" / "registry.json"
DEFAULT_TAXONOMY = ROOT / "coverage" / "taxonomy.json"


def _find_lab_dir(workdir: Path, slug: str) -> Path:
    """Locate the built lab: <workdir>/<slug> if present, else <workdir> if it looks like a lab."""
    candidate = workdir / slug
    if candidate.is_dir():
        return candidate
    if (workdir / "Dockerfile").is_file() or any(workdir.glob("compose.y*ml")):
        return workdir
    return candidate


def verify(lab_dir: Path) -> tuple[bool, str]:
    proc = subprocess.run(
        [sys.executable, str(SCRIPTS / "check_lab.py"), str(lab_dir)],
        capture_output=True,
        text=True,
    )
    return proc.returncode == 0, (proc.stdout + proc.stderr)


def register(registry_path: Path, lab_id: str, cls: str, industry: str, difficulty: str,
             shape: str = "single", status: str = "built") -> bool:
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    labs = data.setdefault("labs", [])
    if any(lab.get("id") == lab_id for lab in labs):
        return False
    labs.append({
        "id": lab_id, "class": cls, "also_classes": [],
        "industry": industry, "difficulty": difficulty, "shape": shape, "status": status,
    })
    registry_path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return True


def deploy(lab_dir: Path, tunnel: bool, protocol: str = "auto") -> int:
    cmd = ["bash", str(SCRIPTS / "run-lab.sh"), str(lab_dir)]
    if tunnel:
        cmd.append("--tunnel")
        if protocol != "auto":
            cmd += ["--protocol", protocol]
    return subprocess.run(cmd).returncode


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workdir", type=Path, default=ROOT / "runs", help="where the lab is built")
    ap.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    ap.add_argument("--registry", type=Path, default=DEFAULT_REGISTRY)
    ap.add_argument("--industry")
    ap.add_argument("--class", dest="vuln_class")
    ap.add_argument("--difficulty")
    ap.add_argument("--seed", default="0")
    ap.add_argument("--agent-cmd", help="command template to build the lab; {prompt_file} {workdir} {slug} substituted")
    ap.add_argument("--verify-only", type=Path, help="skip selection; verify this existing lab dir")
    ap.add_argument("--register", action="store_true", help="append a registry row when verify passes")
    ap.add_argument("--deploy", action="store_true", help="run run-lab.sh after a passing verify")
    ap.add_argument("--no-tunnel", action="store_true", help="with --deploy, do not open a tunnel")
    ap.add_argument("--protocol", default="auto", help="cloudflared transport for --deploy (quic|http2|auto)")
    args = ap.parse_args(argv)

    # Resume path: verify (and optionally register/deploy) an already-built lab.
    if args.verify_only:
        lab_dir = args.verify_only
        if not lab_dir.is_dir():
            print(f"error: not a directory: {lab_dir}", file=sys.stderr)
            return 2
        ok, out = verify(lab_dir)
        print(out.rstrip())
        print(f"verify: {'PASS' if ok else 'FAIL'} ({lab_dir})")
        if not ok:
            return 1
        if args.register:
            if not all((args.vuln_class, args.industry, args.difficulty)):
                print("error: --register needs --class --industry --difficulty in verify-only mode", file=sys.stderr)
                return 2
            added = register(args.registry, lab_dir.name, args.vuln_class, args.industry, args.difficulty)
            print(f"registry: {'added' if added else 'already present'} {lab_dir.name}")
        if args.deploy:
            return deploy(lab_dir, tunnel=not args.no_tunnel, protocol=args.protocol)
        return 0

    # Stage 1-2: select a cell and emit the prompt.
    taxonomy = sc._load(args.taxonomy)
    registry = sc._load(args.registry)
    try:
        selection = sc.select(taxonomy, registry, industry=args.industry,
                              vuln_class=args.vuln_class, difficulty=args.difficulty, seed=args.seed)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    prompt = sc.build_prompt(selection, taxonomy)

    slug = f"{selection['industry']}-{selection['class'].lower()}"
    args.workdir.mkdir(parents=True, exist_ok=True)
    prompt_file = args.workdir / "BUILD_PROMPT.txt"
    prompt_file.write_text(prompt + "\n", encoding="utf-8")

    print(f"selected: {selection['class']} / {selection['industry']} / {selection['difficulty']}")
    print(f"prompt  : {prompt_file}")
    print(f"slug    : {slug}")

    # Stage 3: build. Without --agent-cmd this is a plan/manual stop.
    if not args.agent_cmd:
        print("\nno --agent-cmd: plan/manual mode. Build the lab from the prompt, then resume with:")
        print(f"  scripts/build_challenge.py --verify-only {args.workdir / slug} "
              f"--class {selection['class']} --industry {selection['industry']} "
              f"--difficulty {selection['difficulty']} --register --deploy")
        return 0

    cmd = args.agent_cmd.format(prompt_file=str(prompt_file), workdir=str(args.workdir), slug=slug)
    print(f"\nbuild   : {cmd}", flush=True)
    # Stream the agent's output line-by-line (flushed) so the console/panel shows progress while
    # the build runs, instead of nothing until the agent exits.
    proc = subprocess.Popen(cmd, shell=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            text=True, bufsize=1)
    assert proc.stdout is not None
    for line in proc.stdout:
        print(line.rstrip("\n"), flush=True)
    rc = proc.wait()
    if rc != 0:
        print(f"error: agent build command exited {rc}", file=sys.stderr)
        return 1

    # Stage 4: verify.
    lab_dir = _find_lab_dir(args.workdir, slug)
    ok, out = verify(lab_dir)
    print(out.rstrip())
    print(f"verify: {'PASS' if ok else 'FAIL'} ({lab_dir})")
    if not ok:
        return 1

    # Stage 5: register.
    if args.register:
        added = register(args.registry, lab_dir.name, selection["class"],
                         selection["industry"], selection["difficulty"])
        print(f"registry: {'added' if added else 'already present'} {lab_dir.name}")

    # Stage 6: deploy.
    if args.deploy:
        return deploy(lab_dir, tunnel=not args.no_tunnel, protocol=args.protocol)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
