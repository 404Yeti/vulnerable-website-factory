#!/usr/bin/env python3
"""Replace the machine-local coverage registry with an empty registry.

This does not delete generated labs, reference applications, or running
containers. Pass --yes to confirm. Without --yes the registry is left unchanged.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import select_challenge as sc  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--registry", type=Path, default=sc.DEFAULT_REGISTRY)
    parser.add_argument("--yes", action="store_true", help="confirm the coverage reset")
    args = parser.parse_args(argv)
    if not args.yes:
        print("error: pass --yes to reset local coverage counts", file=sys.stderr)
        return 2
    args.registry.parent.mkdir(parents=True, exist_ok=True)
    args.registry.write_text(json.dumps(sc.EMPTY_REGISTRY, indent=2) + "\n", encoding="utf-8")
    print(f"coverage reset: {args.registry}")
    print("generated labs, reference applications, and running containers were left in place")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
