#!/usr/bin/env python3
"""Plan the milestone requirements and record planning, composition and validation times.

The planner calls the configured agent command. Composition and the functional
check run only after a specification passes validation.

  scripts/evaluate_planning.py --agent-cmd 'python3 /path/to/agent.py {workdir}' --out runs/planning-eval
"""

from __future__ import annotations

import argparse
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import compose_app  # noqa: E402
import plan_app  # noqa: E402

REQUIREMENTS = ROOT / "assets" / "planning" / "requirements.json"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--agent-cmd")
    parser.add_argument("--out", type=Path, default=ROOT / "runs" / "planning-eval")
    parser.add_argument("--timeout", type=int, default=600)
    parser.add_argument("--corrections", type=int, default=2)
    parser.add_argument("--skip-runtime", action="store_true")
    parser.add_argument("--port", type=int, default=3221)
    args = parser.parse_args(argv)
    cases = json.loads(REQUIREMENTS.read_text(encoding="utf-8"))
    args.out.mkdir(parents=True, exist_ok=True)
    results = []
    port = args.port
    for case in cases:
        results.append(_evaluate_case(case, args, port))
        if results[-1].get("status") == "planned" and not args.skip_runtime:
            port += 1
    report = {"cases": results}
    (args.out / "results.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    failed = [item for item in results if item.get("status") not in {"planned", "unsupported"} or item.get("functional_passed") is False]
    return 1 if failed else 0


def _evaluate_case(case: dict, args: argparse.Namespace, port: int) -> dict:
    out = args.out / case["id"]
    started = time.monotonic()
    planned = plan_app.plan(
        case["requirement"],
        out,
        agent_cmd=args.agent_cmd,
        corrections=args.corrections,
        timeout=args.timeout,
    )
    record = {
        "id": case["id"],
        "requirement": case["requirement"],
        "status": planned["status"],
        "attempts": planned.get("attempts"),
        "ai_seconds": planned.get("ai_seconds"),
        "validation_seconds": planned.get("validation_seconds"),
        "usage": planned.get("usage") or {},
        "limitations": planned.get("limitations") or [],
        "errors": planned.get("errors") or [],
        "composition_seconds": None,
        "image_build_seconds": None,
        "functional_seconds": None,
        "functional_passed": None,
        "modules": [],
    }
    if planned["status"] != "planned" or args.skip_runtime:
        record["wall_seconds"] = round(time.monotonic() - started, 2)
        return record
    spec_path = Path(planned["spec"])
    spec = json.loads(spec_path.read_text(encoding="utf-8"))
    record["modules"] = spec.get("modules") or []
    lab = out / "lab"
    compose_started = time.monotonic()
    compose_app.compose(spec_path, lab, force=True)
    record["composition_seconds"] = round(time.monotonic() - compose_started, 4)
    image = f"planned-{case['id']}"
    build_started = time.monotonic()
    subprocess.run(["docker", "build", "-t", image, str(lab)], check=True, capture_output=True, text=True)
    record["image_build_seconds"] = round(time.monotonic() - build_started, 2)
    name = f"planned-{case['id']}"
    subprocess.run(["docker", "rm", "-f", name], check=False, capture_output=True)
    subprocess.run(
        ["docker", "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:3000", image],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        _wait(port)
        check_started = time.monotonic()
        completed = subprocess.run(
            [
                _playwright_python(), str(SCRIPTS / "check_planned.py"),
                "--url", f"http://127.0.0.1:{port}",
                "--spec", str(spec_path),
                "--out", str(out / "functional"),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        record["functional_seconds"] = round(time.monotonic() - check_started, 2)
        record["functional_passed"] = completed.returncode == 0
        if completed.returncode != 0:
            record["functional_output"] = completed.stdout[-2000:]
    finally:
        subprocess.run(["docker", "rm", "-f", name], check=False, capture_output=True)
    record["wall_seconds"] = round(time.monotonic() - started, 2)
    return record


def _playwright_python() -> str:
    candidates = [sys.executable, "/tmp/pw/bin/python", shutil.which("python3") or ""]
    for python in candidates:
        if not python:
            continue
        probe = subprocess.run(
            [python, "-c", "import playwright"],
            capture_output=True,
            text=True,
        )
        if probe.returncode == 0:
            return python
    return sys.executable


def _wait(port: int) -> None:
    import urllib.request

    deadline = time.monotonic() + 30
    url = f"http://127.0.0.1:{port}/healthz"
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as response:
                if response.status == 200:
                    return
        except OSError:
            time.sleep(0.4)
    raise RuntimeError(f"lab on port {port} did not become healthy")


if __name__ == "__main__":
    raise SystemExit(main())
