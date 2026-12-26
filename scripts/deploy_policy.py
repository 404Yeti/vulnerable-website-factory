#!/usr/bin/env python3
"""Fail-closed checks for public lab exposure.

A public tunnel is an internet_lab deployment. It requires a known vulnerability
class that is not local-only, plus owner authorization, a TTL, and the short
ungated waiver that a Cloudflare quick tunnel can actually provide. Missing or
invalid authorization does not fall back to a public tunnel.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from validate_artifacts import validate_deployment_record
except ImportError:  # imported as scripts.deploy_policy
    from .validate_artifacts import validate_deployment_record

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_TAXONOMY = ROOT / "coverage" / "taxonomy.json"

# A quick tunnel has no edge gate. Stronger gates must be enforced by a provider
# that can apply them; this entry point fails closed instead of recording a gate
# it does not enforce.
QUICK_TUNNEL_GATE = "none_short_ttl"
MAX_NONE_SHORT_TTL = 21600
MIN_TTL = 60


def load_taxonomy(path: Path | None = None) -> dict[str, Any]:
    target = path or DEFAULT_TAXONOMY
    return json.loads(target.read_text(encoding="utf-8"))


def class_record(taxonomy: dict[str, Any], vuln_class: str | None) -> dict[str, Any] | None:
    if not vuln_class:
        return None
    for item in taxonomy.get("classes", []):
        if item.get("id") == vuln_class:
            return item
    return None


def lab_class(lab_dir: Path | None) -> str | None:
    if lab_dir is None:
        return None
    meta = lab_dir / "artifacts" / "lab.json"
    if not meta.is_file():
        return None
    try:
        data = json.loads(meta.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    value = data.get("class") if isinstance(data, dict) else None
    return value if isinstance(value, str) and value else None


def resolve_class(explicit: str | None, lab_dir: Path | None = None) -> str | None:
    recorded = lab_class(lab_dir)
    if explicit and recorded and explicit != recorded:
        return None
    return explicit or recorded


def public_tunnel_errors(
    taxonomy: dict[str, Any],
    vuln_class: str | None,
    *,
    owner: str | None = None,
    authorization_ref: str | None = None,
    ttl_seconds: int | None = None,
    access_gate: str | None = None,
    allow_public_local_only: bool = False,
) -> list[str]:
    errors: list[str] = []
    record = class_record(taxonomy, vuln_class)
    if not vuln_class:
        errors.append("public tunnel requires a known vulnerability classification")
    elif record is None:
        errors.append(f"unknown vulnerability classification: {vuln_class}")
    elif record.get("local_only"):
        errors.append(
            f"{record['id']} ({record['family']}) is local-only and cannot open a public tunnel"
        )
    if allow_public_local_only:
        errors.append("local-only classifications cannot be published")

    if not isinstance(owner, str) or not owner.strip():
        errors.append("internet_lab requires an owner")
    if not isinstance(authorization_ref, str) or not authorization_ref.strip():
        errors.append("internet_lab requires an authorization reference")
    if not isinstance(ttl_seconds, int):
        errors.append("internet_lab requires a TTL of at least 60 seconds")
    elif ttl_seconds < MIN_TTL:
        errors.append("internet_lab TTL must be at least 60 seconds")
    if access_gate != QUICK_TUNNEL_GATE:
        errors.append(
            "a Cloudflare quick tunnel requires the explicit none_short_ttl access-gate waiver"
        )
    elif isinstance(ttl_seconds, int) and ttl_seconds > MAX_NONE_SHORT_TTL:
        errors.append("none_short_ttl deployments may live for at most 6 hours")
    return errors


_SEMVER = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+(?:[-+][0-9A-Za-z.-]+)?$")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(when: datetime) -> str:
    return when.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def lab_identity(lab_dir: Path) -> tuple[str, str]:
    challenge_id = lab_dir.name or "lab"
    version = "1.0.0"
    meta = lab_dir / "artifacts" / "lab.json"
    if meta.is_file():
        try:
            data = json.loads(meta.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            data = {}
        if isinstance(data, dict):
            for key in ("id", "slug", "challenge_id"):
                value = data.get(key)
                if isinstance(value, str) and value.strip():
                    challenge_id = value.strip()
                    break
            raw_version = data.get("version") or data.get("challenge_version")
            if isinstance(raw_version, str) and _SEMVER.fullmatch(raw_version):
                version = raw_version
    return challenge_id, version


def write_active_record(
    lab_dir: Path,
    *,
    public_url: str,
    local_url: str,
    owner: str,
    authorization_ref: str,
    ttl_seconds: int,
    access_gate: str,
) -> Path:
    start = _utcnow()
    challenge_id, version = lab_identity(lab_dir)
    record_path = lab_dir / "artifacts" / "deployment-record.json"
    evidence_path = lab_dir / "artifacts" / "deployment-proof.txt"
    record_path.parent.mkdir(parents=True, exist_ok=True)
    public = public_url.rstrip("/")
    local = local_url.rstrip("/")
    record = {
        "schema_version": "1.0",
        "deployment_id": f"DEP-{start.strftime('%Y%m%dT%H%M%SZ')}-{os.urandom(2).hex()}",
        "challenge_id": challenge_id,
        "challenge_version": version,
        "run_id": f"RUN-{start.strftime('%Y%m%dT%H%M%SZ')}",
        "mode": "internet_lab",
        "provider": "cloudflared_quick_tunnel",
        "target_url": public + "/",
        "local_url": local + "/",
        "health_url": public + "/healthz",
        "public_ingress": True,
        "started_at": _iso(start),
        "expires_at": _iso(start + timedelta(seconds=ttl_seconds)),
        "ttl_seconds": ttl_seconds,
        "access_gate": {"type": access_gate},
        "authorization_ref": authorization_ref,
        "owner": owner,
        "status": "active",
        "evidence_ref": str(evidence_path),
        "teardown_verified": False,
        "notes": "Opened by run-lab.sh after deployment policy checks.",
    }
    errors = validate_deployment_record(record)
    if errors:
        raise RuntimeError("deployment record failed validation: " + "; ".join(errors))
    record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    evidence_path.write_text(
        "\n".join(
            [
                f"deployment_id={record['deployment_id']}",
                f"mode={record['mode']}",
                f"target_url={record['target_url']}",
                f"ttl_seconds={ttl_seconds}",
                f"access_gate={access_gate}",
                f"authorization_ref={authorization_ref}",
                f"owner={owner}",
            ]
        )
        + "\n",
        encoding="utf-8",
    )
    return record_path


def finalize_record(lab_dir: Path, status: str) -> None:
    record_path = lab_dir / "artifacts" / "deployment-record.json"
    if not record_path.is_file():
        return
    record = json.loads(record_path.read_text(encoding="utf-8"))
    if not isinstance(record, dict) or record.get("status") != "active":
        return
    record["status"] = status if status in {"stopped", "expired", "failed"} else "stopped"
    record["stopped_at"] = _iso(_utcnow())
    record["teardown_verified"] = True
    errors = validate_deployment_record(record)
    if errors:
        raise RuntimeError("deployment record failed validation: " + "; ".join(errors))
    record_path.write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--taxonomy", type=Path, default=DEFAULT_TAXONOMY)
    parser.add_argument("--class", dest="vuln_class")
    parser.add_argument("--lab", type=Path)
    parser.add_argument("--owner")
    parser.add_argument("--authorization-ref")
    parser.add_argument("--ttl-seconds", type=int)
    parser.add_argument("--access-gate")
    parser.add_argument("--allow-public-local-only", action="store_true")
    parser.add_argument("--write-record", action="store_true")
    parser.add_argument("--finalize-record", choices=("stopped", "expired", "failed"))
    parser.add_argument("--public-url")
    parser.add_argument("--local-url")
    args = parser.parse_args(argv)
    if args.finalize_record:
        if args.lab is None:
            print("error: --finalize-record requires --lab", file=sys.stderr)
            return 2
        try:
            finalize_record(args.lab, args.finalize_record)
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        return 0
    vuln_class = resolve_class(args.vuln_class, args.lab)
    if args.vuln_class and args.lab and lab_class(args.lab) not in (None, args.vuln_class):
        print("error: vulnerability classification does not match the lab", file=sys.stderr)
        return 2
    errors = public_tunnel_errors(
        load_taxonomy(args.taxonomy),
        vuln_class,
        owner=args.owner,
        authorization_ref=args.authorization_ref,
        ttl_seconds=args.ttl_seconds,
        access_gate=args.access_gate,
        allow_public_local_only=args.allow_public_local_only,
    )
    if errors:
        for error in errors:
            print(f"error: {error}", file=sys.stderr)
        return 2
    if args.write_record:
        if args.lab is None or not args.public_url or not args.local_url:
            print("error: --write-record requires --lab, --public-url, and --local-url", file=sys.stderr)
            return 2
        try:
            write_active_record(
                args.lab,
                public_url=args.public_url,
                local_url=args.local_url,
                owner=args.owner or "",
                authorization_ref=args.authorization_ref or "",
                ttl_seconds=args.ttl_seconds or 0,
                access_gate=args.access_gate or "",
            )
        except (OSError, ValueError, RuntimeError) as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
