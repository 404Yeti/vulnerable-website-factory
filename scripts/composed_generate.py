#!/usr/bin/env python3
"""Generate a composed application from an explicit business requirement.

Planning, specification validation, composition, the image build and the
functional check run in that order. A failed stage stops the run. With
--deploy, a passing lab is stood up locally through the same run-lab path as a
standard build. A public tunnel opens only for an authorized internet lab with
a known class that is not local-only.
"""

from __future__ import annotations

import argparse
import json
import secrets
import shutil
import socket
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import compose_app  # noqa: E402
import plan_app  # noqa: E402

COMPOSED_DEPLOY_ENABLED = True


def run(args: argparse.Namespace) -> int:
    requirement = _requirement(args)
    if not requirement:
        print("error: composed mode requires --requirement or --requirement-file", file=sys.stderr)
        return 2
    workdir = args.workdir
    workdir.mkdir(parents=True, exist_ok=True)
    record = _blank_record(requirement)
    # One id per build names its directory, image, container and state record.
    build_id = f"custom-{time.strftime('%Y%m%d-%H%M%S')}-{secrets.token_hex(4)}"
    if args.dry_run:
        print("mode    : composed")
        print("stage   : planning")
        print("stage   : specification validation")
        print("stage   : composition")
        print("stage   : image building")
        print("stage   : functional testing")
        print("deploy  : after functional testing" if args.deploy else "deploy  : skipped")
        record["status"] = "dry-run"
        _write_record(workdir, record)
        return 0

    agent_cmd = args.agent_cmd
    started = time.monotonic()
    print("mode    : composed", flush=True)
    print("stage   : planning", flush=True)
    try:
        planned = plan_app.plan(
            requirement,
            workdir / "planned" / build_id,
            agent_cmd=agent_cmd,
            corrections=args.corrections,
            timeout=args.plan_timeout,
        )
    except subprocess.TimeoutExpired:
        return _fail(workdir, record, "planner timed out")
    except (OSError, ValueError, RuntimeError) as error:
        return _fail(workdir, record, str(error))

    record["attempts"] = planned.get("attempts")
    record["ai_seconds"] = planned.get("ai_seconds")
    record["validation_seconds"] = planned.get("validation_seconds")
    record["usage"] = planned.get("usage") or {}
    record["limitations"] = planned.get("limitations") or []
    record["errors"] = planned.get("errors") or []

    print("stage   : specification validation", flush=True)
    if planned.get("status") == "unsupported":
        record["status"] = "unsupported"
        _write_record(workdir, record)
        for item in record["limitations"]:
            print(f"unsupported: {item}")
        print("error: requirement is unsupported; no application was composed", file=sys.stderr)
        return 1
    if planned.get("status") != "planned":
        errors = planned.get("errors") or []
        record["status"] = "unsupported" if any("unsupported" in str(item) for item in errors) else "rejected"
        _write_record(workdir, record)
        for item in record["errors"]:
            print(f"rejected: {item}")
        print("error: specification failed validation; no application was composed", file=sys.stderr)
        return 1

    spec_path = Path(planned["spec"])
    spec = plan_app.apply_reference(json.loads(spec_path.read_text(encoding="utf-8")))
    errors = plan_app.validate_plan(spec, compose_app.load_registry())
    errors.extend(compose_app.validate_spec(spec, compose_app.load_registry()))
    errors.extend(plan_app.diversity_errors(spec))
    errors.extend(plan_app.presentation_errors(spec))
    errors.extend(plan_app.family_presentation_errors(spec))
    if errors:
        record["status"] = "rejected"
        record["errors"] = errors
        _write_record(workdir, record)
        print("error: specification failed validation; no application was composed", file=sys.stderr)
        return 1
    presentation = spec.get("presentation")
    if isinstance(presentation, str) and presentation:
        destination = Path(presentation)
        if not destination.is_absolute():
            destination = plan_app.ROOT / destination
        plan_app.write_presentation(spec, destination)
        art_errors = plan_app.illustration_errors(spec, destination)
        if art_errors:
            record["status"] = "rejected"
            record["errors"] = art_errors
            _write_record(workdir, record)
            print("error: specification failed validation; no application was composed", file=sys.stderr)
            return 1
    spec_path.write_text(json.dumps(spec, indent=2) + "\n", encoding="utf-8")

    print("stage   : composition", flush=True)
    started = time.monotonic()
    try:
        lab = compose_lab(spec_path, workdir / build_id)
    except (OSError, ValueError) as error:
        return _fail(workdir, record, f"composition failed: {error}")
    record["composition_seconds"] = round(time.monotonic() - started, 4)
    record["lab"] = str(lab)
    record["modules"] = spec.get("modules") or []
    record["signature"] = plan_app.structural_signature(spec)

    print("stage   : image building", flush=True)
    image = f"vwf-composed-{build_id}"
    try:
        record["image_build_seconds"] = build_image(lab, image)
    except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
        return _fail(workdir, record, f"image build failed: {error}")

    print("stage   : functional testing", flush=True)
    functional_started = time.monotonic()
    try:
        ok, output = functional_check(lab, spec_path, image, workdir / "functional" / build_id)
    except (OSError, RuntimeError, subprocess.CalledProcessError) as error:
        return _fail(workdir, record, f"functional gate failed: {error}")
    record["functional_seconds"] = round(time.monotonic() - functional_started, 3)
    record["functional_output"] = output[-2000:]
    if not ok:
        return _fail(workdir, record, "functional gate failed")

    record["status"] = "accepted"
    record["registered"] = False
    record["deployed"] = False
    record["deployment_disabled"] = not COMPOSED_DEPLOY_ENABLED
    record["total_seconds"] = round(time.monotonic() - started, 3)
    print(
        "timing  : "
        f"planner {record.get('ai_seconds') or 0:.1f}s, "
        f"compose {record.get('composition_seconds') or 0:.1f}s, "
        f"image {record.get('image_build_seconds') or 0:.1f}s, "
        f"functional {record.get('functional_seconds') or 0:.1f}s, "
        f"total {record['total_seconds']:.1f}s",
        flush=True,
    )
    _write_record(workdir, record)
    if args.register:
        print("registry: composed applications stay out of the challenge coverage registry")
    print(f"accepted: {lab}")
    if not args.deploy and not getattr(args, "internet_lab", False):
        _write_record(workdir, record)
        return 0

    print("stage   : deployment", flush=True)
    tunnel = False
    if getattr(args, "internet_lab", False) and not getattr(args, "no_tunnel", False):
        import build_challenge
        import select_challenge as sc

        taxonomy = sc._load(args.taxonomy)
        if not build_challenge._authorize_public_tunnel(
            args, taxonomy, getattr(args, "vuln_class", None), lab
        ):
            record["status"] = "failed"
            record["deployed"] = False
            record["error"] = "public deployment authorization failed"
            _write_record(workdir, record)
            return 2
        tunnel = True
    code = deploy_lab(
        lab,
        tunnel=tunnel,
        protocol=getattr(args, "protocol", "auto") or "auto",
        vuln_class=getattr(args, "resolved_class", None) or getattr(args, "vuln_class", None),
        owner=getattr(args, "owner", None),
        authorization_ref=getattr(args, "authorization_ref", None),
        ttl_seconds=getattr(args, "ttl_seconds", None),
        access_gate=getattr(args, "access_gate", None),
    )
    if code != 0:
        record["status"] = "failed"
        record["deployed"] = False
        record["error"] = "deployment failed"
        _write_record(workdir, record)
        print("error: deployment failed", file=sys.stderr)
        return code
    record["deployed"] = True
    _write_record(workdir, record)
    return 0


def compose_lab(spec_path: Path, lab: Path) -> Path:
    return compose_app.compose(spec_path, lab, force=True)


def deploy_lab(lab: Path, tunnel: bool, protocol: str = "auto", **auth) -> int:
    import build_challenge

    return build_challenge.deploy(lab, tunnel=tunnel, protocol=protocol, **auth)


def build_image(lab: Path, image: str) -> float:
    if shutil.which("docker") is None:
        raise RuntimeError("docker was not found")
    started = time.monotonic()
    subprocess.run(
        ["docker", "build", "-t", image, str(lab)],
        check=True,
        capture_output=True,
        text=True,
    )
    return round(time.monotonic() - started, 2)


def functional_check(lab: Path, spec_path: Path, image: str, out: Path) -> tuple[bool, str]:
    python = _playwright_python()
    port = _free_port()
    name = image.replace(":", "-")
    subprocess.run(
        ["docker", "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:3000", image],
        check=True,
        capture_output=True,
        text=True,
    )
    try:
        _wait(port)
        completed = subprocess.run(
            [
                python, str(SCRIPTS / "check_planned.py"),
                "--url", f"http://127.0.0.1:{port}",
                "--spec", str(spec_path),
                "--out", str(out),
            ],
            check=False,
            capture_output=True,
            text=True,
        )
        output = (completed.stdout or "") + (completed.stderr or "")
        return completed.returncode == 0, output
    finally:
        subprocess.run(["docker", "rm", "-f", name], check=False, capture_output=True)
        subprocess.run(["docker", "rmi", "-f", image], check=False, capture_output=True)


def _requirement(args: argparse.Namespace) -> str:
    if getattr(args, "requirement_file", None):
        return Path(args.requirement_file).read_text(encoding="utf-8").strip()
    return str(getattr(args, "requirement", "") or "").strip()


def _blank_record(requirement: str) -> dict:
    return {
        "mode": "composed",
        "requirement": requirement,
        "status": "failed",
        "registered": False,
        "deployed": False,
        "deployment_disabled": not COMPOSED_DEPLOY_ENABLED,
        "error": "",
    }


def _fail(workdir: Path, record: dict, error: str) -> int:
    record["status"] = "failed"
    record["error"] = error
    record["registered"] = False
    record["deployed"] = False
    _write_record(workdir, record)
    print(f"error: {error}", file=sys.stderr)
    return 1


def _write_record(workdir: Path, record: dict) -> None:
    """Latest result in the workdir, plus a copy that stays with the application it describes."""
    workdir.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(record, indent=2) + "\n"
    (workdir / "generation.json").write_text(payload, encoding="utf-8")
    lab = Path(record.get("lab") or "")
    if record.get("lab") and (lab / "artifacts").is_dir():
        (lab / "artifacts" / "generation.json").write_text(payload, encoding="utf-8")


def _playwright_python() -> str:
    import build_challenge

    python = build_challenge.fidelity_python()
    if build_challenge._interpreter_has_playwright(python):
        return python
    raise RuntimeError("playwright is required for functional validation")


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _wait(port: int) -> None:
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
