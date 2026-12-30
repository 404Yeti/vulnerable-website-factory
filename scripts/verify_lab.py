#!/usr/bin/env python3
"""Dynamic gate for a single-container lab: build both variants and run the dual oracle.

  scripts/verify_lab.py runs/insurance-v04-easy

1. Builds the vulnerable and secure images (--build-arg LAB_VARIANT=...). Chassis labs build
   the chassis image first if it is missing or stale (scripts/chassis.py ensure).
2. Starts both on free 127.0.0.1 ports with one fresh random flag (passed via --env-file).
3. Runs oracle/oracle.py --expect vulnerable against the first and --expect blocked against the
   second, and checks neither container's log contains the flag.
4. Tears everything down and writes a redacted summary to artifacts/evidence/verify.json.

Exit status: 0 = both passes passed, 1 = a check failed, 2 = usage/build failure.
Honors FACTORY_DOCKER (e.g. "sudo docker").
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import secrets
import shlex
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import chassis  # noqa: E402

_NAME_RE = re.compile(r"[^a-z0-9_.-]")


def _docker() -> list[str]:
    return shlex.split(os.environ.get("FACTORY_DOCKER", "docker"))


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


_PORT_PUBLISH_MARKERS = (
    "ports are not available",
    "port is already allocated",
    "address already in use",
    "/forwards/expose",
)


def port_publish_failed(stderr: str) -> bool:
    """True when Docker refused to publish a host port (often Docker Desktop on WSL)."""
    text = (stderr or "").lower()
    return any(marker in text for marker in _PORT_PUBLISH_MARKERS)


def _wait_healthy(port: int, timeout: float = 60.0) -> bool:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=2) as r:
                if r.status == 200:
                    return True
        except Exception:
            pass
        time.sleep(0.5)
    return False


def uses_chassis(lab: Path) -> bool:
    dockerfile = lab / "Dockerfile"
    return dockerfile.is_file() and chassis.IMAGE_NAME in dockerfile.read_text(encoding="utf-8")


def _run(cmd: list[str], **kw) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, text=True, **kw)


def verify(lab: Path, *, keep: bool = False, quiet_build: bool = True) -> dict:
    lab = lab.resolve()
    slug = _NAME_RE.sub("-", lab.name.lower()).strip("-.") or "lab"
    docker = _docker()
    result: dict = {"lab": lab.name, "passes": {}, "passed": False}
    if not (lab / "Dockerfile").is_file() or not (lab / "oracle" / "oracle.py").is_file():
        result["error"] = "lab needs a Dockerfile and oracle/oracle.py"
        return result
    if uses_chassis(lab) and chassis.ensure() != 0:
        result["error"] = "could not build the chassis image"
        return result

    flag = "FLAG{" + secrets.token_urlsafe(24) + "}"
    result["flag_sha256"] = hashlib.sha256(flag.encode()).hexdigest()
    variants = (("vulnerable", "vulnerable"), ("secure", "blocked"))
    containers: list[str] = []
    images: list[str] = []
    with tempfile.TemporaryDirectory() as tmp:
        flag_file = Path(tmp) / "run.flag"
        flag_file.touch(mode=0o600)
        flag_file.write_text(f"LAB_FLAG={flag}\n", encoding="utf-8")
        try:
            started = time.monotonic()
            for variant, _ in variants:
                image = f"vwf-verify-{slug}:{variant}"
                print(f"verify: building {variant} image", flush=True)
                out = _run([*docker, "build", "-q" if quiet_build else "--progress=auto",
                            "--build-arg", f"LAB_VARIANT={variant}", "-t", image, str(lab)],
                           capture_output=quiet_build)
                if out.returncode != 0:
                    result["error"] = f"docker build ({variant}) failed"
                    if quiet_build:
                        print((out.stderr or out.stdout or "")[-4000:], file=sys.stderr)
                    return result
                images.append(image)
            result["build_seconds"] = round(time.monotonic() - started, 1)

            oracle_started = time.monotonic()
            for variant, expect in variants:
                name = f"vwf-verify-{slug}-{variant}"
                run = None
                port = 0
                for attempt in range(1, 6):
                    port = _free_port()
                    _run([*docker, "rm", "-f", "--", name], capture_output=True)
                    run = _run([*docker, "run", "-d", "--name", name, "--label", "vwf.verify=1",
                                "-p", f"127.0.0.1:{port}:3000", "--env-file", str(flag_file),
                                f"vwf-verify-{slug}:{variant}"], capture_output=True)
                    if run.returncode == 0:
                        break
                    if attempt < 5 and port_publish_failed(run.stderr or ""):
                        print(f"verify: docker could not publish port {port}; retrying ({attempt}/5)",
                              flush=True)
                        continue
                    result["error"] = f"docker run ({variant}) failed: {(run.stderr or '').strip()[:300]}"
                    return result
                containers.append(name)
                if not _wait_healthy(port):
                    logs = _run([*docker, "logs", "--tail", "40", name], capture_output=True)
                    result["error"] = f"{variant} build never became healthy"
                    print((logs.stdout + logs.stderr)[-3000:].replace(flag, "FLAG{redacted}"), file=sys.stderr)
                    return result
                print(f"verify: oracle --expect {expect} against the {variant} build", flush=True)
                oracle = _run([sys.executable, str(lab / "oracle" / "oracle.py"), "--base-url",
                               f"http://127.0.0.1:{port}", "--flag-file", str(flag_file), "--expect", expect],
                              capture_output=True, timeout=300)
                text = (oracle.stdout + oracle.stderr).replace(flag, "FLAG{redacted}")
                print(text, flush=True)
                logs = _run([*docker, "logs", name], capture_output=True)
                log_clean = flag not in (logs.stdout + logs.stderr)
                result["passes"][variant] = {
                    "expect": expect,
                    "oracle_passed": oracle.returncode == 0,
                    "logs_flag_free": log_clean,
                    "failed_checks": [ln[6:] for ln in text.splitlines() if ln.startswith("FAIL  ")],
                }
            result["oracle_seconds"] = round(time.monotonic() - oracle_started, 1)
            result["passed"] = all(p["oracle_passed"] and p["logs_flag_free"] for p in result["passes"].values())
            return result
        finally:
            for name in containers:
                _run([*docker, "rm", "-f", "--", name], capture_output=True)
            if not keep:
                for image in images:
                    _run([*docker, "rmi", "-f", image], capture_output=True)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lab_dir", type=Path)
    ap.add_argument("--keep-images", action="store_true", help="keep the vwf-verify-* images afterwards")
    ap.add_argument("--verbose-build", action="store_true", help="stream docker build output")
    ap.add_argument("--no-evidence", action="store_true", help="do not write artifacts/evidence/verify.json")
    args = ap.parse_args(argv)
    if not args.lab_dir.is_dir():
        print(f"not a directory: {args.lab_dir}", file=sys.stderr)
        return 2
    result = verify(args.lab_dir, keep=args.keep_images, quiet_build=not args.verbose_build)
    if not args.no_evidence:
        evidence = args.lab_dir / "artifacts" / "evidence" / "verify.json"
        evidence.parent.mkdir(parents=True, exist_ok=True)
        evidence.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))
    if "error" in result:
        print(f"verify: ERROR {result['error']}", file=sys.stderr)
        return 2
    print("verify: PASS" if result["passed"] else "verify: FAIL")
    return 0 if result["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
