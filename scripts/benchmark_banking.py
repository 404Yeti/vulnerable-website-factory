#!/usr/bin/env python3
"""Time the banking generation pipeline: chassis, generate, finish, gates, deploy.

Warm cache keeps the current chassis image and Docker layer cache.
Cold cache removes the chassis image and rebuilds it. A separate --no-cache chassis
build measures a rebuild that cannot reuse those layers.

No coding-agent CLI is required. When FACTORY_AGENT_CMD is unset, the agent stage is
recorded as unavailable and the V04 finish is timed as a scripted stand-in.

  python3 scripts/benchmark_banking.py --out /tmp/banking-bench
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))

import build_challenge as bc  # noqa: E402
import chassis  # noqa: E402
import new_lab  # noqa: E402


def finish_v04(lab: Path) -> None:
    """Scripted stand-in for the agent stage: V04 slot, exploit and lab card."""
    table = json.loads((lab / "artifacts" / "lab.json").read_text(encoding="utf-8"))["route"].strip("/").replace("-", "_")
    (lab / "src" / "slots" / "record-read.vulnerable.js").write_text(
        "'use strict';\n\nmodule.exports = (db, id) =>\n"
        f"  db.prepare('SELECT * FROM {table} WHERE id = ?').get(id);\n",
        encoding="utf-8",
    )
    oracle = lab / "oracle" / "oracle.py"
    oracle.write_text(oracle.read_text(encoding="utf-8").replace(
        '    raise NotImplementedError("write the exploit and control checks for this lab")',
        "    player = Client(base_url)\n"
        "    player.register()\n"
        '    status, _, body = player.request("GET", f"{ROUTE}/{RESERVED_ID}")\n'
        '    if expect == "vulnerable":\n'
        '        check("player reads the reserved record", status == 200 and flag in body)\n'
        "    else:\n"
        '        check("reserved record is hidden", status == 404 and not leaks(flag, body))'), encoding="utf-8")
    card = lab / "docs" / "lab-card.md"
    card.write_text(card.read_text(encoding="utf-8").replace("<FILL_INTENDED_SOLUTION>", "Open record 1000 by number.")
                    .replace("<FILL_WHY_THIS_DIFFICULTY>", "One request."), encoding="utf-8")


def timed(label: str, fn):
    started = time.monotonic()
    result = fn()
    return {"stage": label, "seconds": round(time.monotonic() - started, 2), "result": result}


def run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, text=True, capture_output=True, **kw)


def pipeline(workdir: Path, variant: str) -> dict:
    lab = workdir / f"{variant}-v04-easy"
    if lab.exists():
        shutil.rmtree(lab)
    stages = []
    stages.append(timed("chassis", lambda: chassis.ensure() == 0))
    stages.append(timed("generate", lambda: bool(new_lab.generate(lab, "V04", "banking", "easy", variant=variant))))
    agent = os.environ.get("FACTORY_AGENT_CMD")
    if agent:
        prompt = workdir / "BUILD_PROMPT.txt"
        prompt.write_text(new_lab.agent_prompt(lab) + "\n", encoding="utf-8")
        rendered = bc.render_agent_cmd(agent, prompt_file=prompt, workdir=workdir, slug=lab.name, lab_dir=lab)
        stages.append(timed("agent", lambda: run(["bash", "-lc", rendered], cwd=workdir).returncode == 0))
    else:
        stages.append({"stage": "agent", "seconds": None, "result": "unavailable"})
        stages.append(timed("scripted_finish", lambda: finish_v04(lab) or True))
    stages.append(timed("check_lab", lambda: run([sys.executable, str(SCRIPTS / "check_lab.py"), str(lab)]).returncode == 0))
    stages.append(timed("verify_lab", lambda: run([sys.executable, str(SCRIPTS / "verify_lab.py"), str(lab)]).returncode == 0))
    stages.append(timed("fidelity", lambda: bc.run_fidelity(lab)[0]))
    name = f"bench-{variant}"
    deploy = timed("deploy", lambda: run(["bash", str(SCRIPTS / "run-lab.sh"), str(lab), "--name", name]).returncode == 0)
    stages.append(deploy)
    run([*chassis._docker(), "rm", "-f", "--", name])
    ok = all(stage["result"] is True or stage["result"] == "unavailable" for stage in stages)
    return {"variant": variant, "passed": ok, "stages": stages, "total_seconds": round(sum(s["seconds"] or 0 for s in stages), 2)}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--variant", default="northgate", choices=sorted(new_lab.BANKING_VARIANTS))
    parser.add_argument("--mode", choices=["warm", "cold", "cold-nocache", "both"], default="both")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    report: dict = {"agent_cli": bool(os.environ.get("FACTORY_AGENT_CMD")), "runs": {}}

    if args.mode in ("warm", "both"):
        report["runs"]["warm"] = pipeline(args.out / "warm", args.variant)

    if args.mode in ("cold", "both"):
        run([*chassis._docker(), "rmi", "-f", chassis.image_tag()])
        report["runs"]["cold"] = pipeline(args.out / "cold", args.variant)

    if args.mode in ("cold-nocache", "both"):
        started = time.monotonic()
        with __import__("tempfile").TemporaryDirectory() as tmp:
            context = Path(tmp)
            chassis.stage_context(context)
            built = run([*chassis._docker(), "build", "--no-cache", "-t", chassis.image_tag(), str(context)])
        report["runs"]["cold_nocache_chassis"] = {
            "seconds": round(time.monotonic() - started, 2),
            "passed": built.returncode == 0,
        }
        chassis.ensure()

    path = args.out / "benchmark.json"
    path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    failed = [name for name, run_result in report["runs"].items() if not run_result.get("passed", False)]
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
