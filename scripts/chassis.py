#!/usr/bin/env python3
"""Build and check the pre-built base image that chassis labs start FROM.

The chassis (assets/chassis) is a ready-made Node web app runtime: compiled dependencies, server,
sign-up/sign-in, sessions, security headers, error pages, the design kit and the slot loader. A
chassis lab only adds its own src/ and public/, so its image builds in seconds instead of minutes.

  scripts/chassis.py ensure     # build vwf-chassis:<version> only if missing or out of date
  scripts/chassis.py build      # always rebuild
  scripts/chassis.py status     # print the image tag and whether it is current

The image is labelled with a hash of its build context, so `ensure` rebuilds automatically after
the chassis or the design kit changes. Honors FACTORY_DOCKER (e.g. "sudo docker").
"""

from __future__ import annotations

import argparse
import hashlib
import os
import shlex
import shutil
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CHASSIS_DIR = ROOT / "assets" / "chassis"
DESIGN_KIT = ROOT / "assets" / "design-kit"
IMAGE_NAME = "vwf-chassis"
HASH_LABEL = "vwf.chassis.hash"
_SKIP = {"node_modules", ".git", "__pycache__", "scaffold"}


def version() -> str:
    return (CHASSIS_DIR / "VERSION").read_text(encoding="utf-8").strip()


def image_tag() -> str:
    return f"{IMAGE_NAME}:{version()}"


def _docker() -> list[str]:
    return shlex.split(os.environ.get("FACTORY_DOCKER", "docker"))


def stage_context(dest: Path) -> None:
    """Assemble the build context: the chassis plus the design kit's CSS, themes and favicon."""
    for src in sorted(CHASSIS_DIR.rglob("*")):
        rel = src.relative_to(CHASSIS_DIR)
        if any(part in _SKIP for part in rel.parts) or not src.is_file():
            continue
        out = dest / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, out)
    kit = dest / "kit"
    kit.mkdir(parents=True, exist_ok=True)
    for name in ("tokens.css", "base.css", "layout.css", "components.css"):
        shutil.copy2(DESIGN_KIT / "css" / name, kit / name)
    shutil.copytree(DESIGN_KIT / "css" / "themes", kit / "themes", dirs_exist_ok=True)
    shutil.copy2(DESIGN_KIT / "icons" / "favicon.svg", kit / "favicon.svg")


def context_hash(context: Path) -> str:
    digest = hashlib.sha256()
    for path in sorted(p for p in context.rglob("*") if p.is_file()):
        digest.update(path.relative_to(context).as_posix().encode())
        digest.update(b"\0")
        digest.update(path.read_bytes())
        digest.update(b"\0")
    return digest.hexdigest()[:16]


def current_hash() -> str:
    with tempfile.TemporaryDirectory() as tmp:
        stage_context(Path(tmp))
        return context_hash(Path(tmp))


def installed_hash() -> str | None:
    fmt = "{{index .Config.Labels \"" + HASH_LABEL + "\"}}"
    try:
        res = subprocess.run([*_docker(), "image", "inspect", "-f", fmt, image_tag()],
                             capture_output=True, text=True, timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    if res.returncode != 0:
        return None
    return res.stdout.strip() or None


def build() -> int:
    with tempfile.TemporaryDirectory() as tmp:
        context = Path(tmp)
        stage_context(context)
        digest = context_hash(context)
        print(f"chassis: building {image_tag()} ({digest}); first build downloads Node dependencies", flush=True)
        cmd = [*_docker(), "build", "-t", image_tag(), "--label", f"{HASH_LABEL}={digest}", str(context)]
        return subprocess.run(cmd).returncode


def ensure() -> int:
    want = current_hash()
    have = installed_hash()
    if have == want:
        print(f"chassis: {image_tag()} is current ({want})")
        return 0
    if have:
        print(f"chassis: {image_tag()} is out of date ({have} != {want}); rebuilding", flush=True)
    return build()


def status() -> int:
    want = current_hash()
    have = installed_hash()
    state = "current" if have == want else ("out of date" if have else "not built")
    print(f"{image_tag()}: {state} (source {want}, image {have or '-'})")
    return 0 if have == want else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["ensure", "build", "status", "tag"])
    args = ap.parse_args(argv)
    if args.command == "tag":
        print(image_tag())
        return 0
    return {"ensure": ensure, "build": build, "status": status}[args.command]()


if __name__ == "__main__":
    raise SystemExit(main())
