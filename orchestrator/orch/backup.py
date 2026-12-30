"""Consistent copy of the state database, artifacts and evidence, with a hash manifest."""
from __future__ import annotations

import contextlib
import hashlib
import json
import shutil
import sqlite3
from pathlib import Path

FOLDERS = ("artifacts", "evidence")


def _files(root: Path) -> dict:
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file() and p.name != "manifest.json"}


def create(store, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=False)
    destination.chmod(0o700)
    with contextlib.closing(sqlite3.connect(store.path)) as src, \
            contextlib.closing(sqlite3.connect(destination / "state.db")) as dst:
        src.backup(dst)
    for name in FOLDERS:
        shutil.copytree(store.root / name, destination / name)
    (destination / "manifest.json").write_text(json.dumps(_files(destination)) + "\n", encoding="utf-8")


def restore(source: Path, destination: Path) -> Path:
    """Restore into a new folder only. Artifact paths keep pointing where they were registered."""
    if _files(source) != json.loads((source / "manifest.json").read_text(encoding="utf-8")):
        raise ValueError("the backup does not match its manifest")
    shutil.copytree(source, destination, ignore=shutil.ignore_patterns("manifest.json"))
    return destination
