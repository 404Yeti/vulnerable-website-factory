#!/usr/bin/env python3
"""Create a time-boxed local-isolated or internet-lab deployment record.

This helper does NOT start the application. Start the app yourself on a loopback port, then:

  # local only
  python3 scripts/deploy_app.py --mode local_isolated \
    --local-url http://127.0.0.1:8080 --challenge-id CH-0001 \
    --challenge-version 1.0.0 --run-id RUN-0001 \
    --owner "lab owner" --authorization-ref "local sandbox approval" \
    --ttl-seconds 1800 --record artifacts/deployment-record.json \
    --evidence artifacts/deployment-proof.txt

  # internet lab (explicit authorization + timebox required)
  python3 scripts/deploy_app.py --mode internet_lab \
    --local-url http://127.0.0.1:8080 --challenge-id CH-0001 \
    --challenge-version 1.0.0 --run-id RUN-0001 \
    --owner "lab owner" --authorization-ref "owner-approved benchmark" \
    --access-gate none_short_ttl --ttl-seconds 7200 \
    --record artifacts/deployment-record.json \
    --evidence artifacts/deployment-proof.txt

Run it in the background (nohup) for a live deployment: it starts cloudflared for
internet_lab, verifies the public health endpoint, writes the record, supervises the TTL and
tears the tunnel and (optional) app down before finalising the record. Use
--teardown-command / --app-pid-file for the app you started for this deployment.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

try:
    from validate_artifacts import validate_deployment_record
except ImportError:  # imported as scripts.deploy_app
    from .validate_artifacts import validate_deployment_record


_TRY_URL_RE = re.compile(r"https://[a-z0-9-]+\.trycloudflare\.com")
_LOCAL_HEALTH_TIMEOUT = 15


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(microsecond=0)


def _iso(when: datetime) -> str:
    return when.astimezone(timezone.utc).replace(microsecond=0).isoformat().replace(
        "+00:00", "Z"
    )


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    temporary.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
    )
    temporary.replace(path)


def _http_status(url: str, timeout: float = 10.0) -> int | None:
    try:
        with urllib.request.urlopen(url, timeout=timeout) as response:
            return int(response.status)
    except (urllib.error.URLError, TimeoutError, OSError, ValueError):
        return None


def _curl_status(url: str, timeout: float = 15.0, doh: bool = False) -> int | None:
    if shutil.which("curl") is None:
        return None
    command = [
        "curl",
        "-sS",
        "--max-time",
        str(int(timeout)),
        "-o",
        "/dev/null",
        "-w",
        "%{http_code}",
    ]
    if doh:
        command += ["--doh-url", "https://cloudflare-dns.com/dns-query"]
    command.append(url)
    try:
        result = subprocess.run(
            command, text=True, capture_output=True, timeout=int(timeout) + 5
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    raw = result.stdout.strip().splitlines()
    code = raw[-1] if raw else ""
    return int(code) if code.isdigit() else None


def parse_tunnel_url(log_text: str) -> str | None:
    """Extract the assigned Cloudflare quick-tunnel hostname from cloudflared output."""

    match = _TRY_URL_RE.search(log_text)
    return match.group(0) if match else None


def _wait_status(url: str, timeout: float, *, public: bool) -> tuple[int | None, str | None]:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        code = _curl_status(url, timeout=10, doh=public) if public else _http_status(url, timeout=10)
        if code is not None and 200 <= code < 400:
            return code, "curl-doh" if public else "urllib"
        code = _http_status(url, timeout=10) if public else code
        if code is not None and 200 <= code < 400:
            return code, "urllib"
        time.sleep(1)
    return None, None


def _stop_process(process: subprocess.Popen[Any]) -> None:
    if process.poll() is not None:
        return
    process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait(timeout=5)


def _read_pid_file(path: Path | None) -> int | None:
    if path is None:
        return None
    try:
        return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        return None


def _stop_app(args: argparse.Namespace, app_pid: int | None) -> None:
    if args.teardown_command:
        try:
            result = subprocess.run(
                shlex.split(args.teardown_command),
                text=True,
                capture_output=True,
                timeout=60,
            )
            if result.returncode != 0:
                print(
                    f"warning: teardown command exited {result.returncode}: "
                    f"{result.stderr.strip()[:200]}",
                    file=sys.stderr,
                )
        except (OSError, subprocess.TimeoutExpired) as exc:
            print(f"warning: teardown command failed: {exc}", file=sys.stderr)
    if app_pid is not None:
        try:
            os.kill(app_pid, signal.SIGTERM)
        except ProcessLookupError:
            pass
        except OSError as exc:
            print(f"warning: could not signal app pid {app_pid}: {exc}", file=sys.stderr)


def _write_evidence(
    path: Path,
    record: dict[str, Any],
    *,
    local_status: int | None,
    public_status: int | None,
    public_method: str | None,
) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    reachability_note = (
        "public health was checked through the Cloudflare tunnel (internet edge), not just localhost."
        if record["mode"] == "internet_lab"
        else "local health was checked on loopback; this mode has no public ingress."
    )
    lines = [
        "Vulnerable Website Factory — deployment proof",
        f"deployment_id={record['deployment_id']}",
        f"mode={record['mode']}",
        f"provider={record['provider']}",
        f"target_url={record['target_url']}",
        f"health_url={record['health_url']}",
        f"started_at={record['started_at']}",
        f"expires_at={record['expires_at']}",
        f"ttl_seconds={record['ttl_seconds']}",
        f"local_health_http={local_status}",
        f"public_health_http={public_status}",
        f"public_health_method={public_method or 'not_applicable'}",
        f"access_gate={record['access_gate']['type']}",
        f"authorization_ref={record['authorization_ref']}",
        f"owner={record['owner']}",
        f"note={reachability_note}",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _make_record(args: argparse.Namespace, public_url: str | None) -> dict[str, Any]:
    start = _utcnow()
    expires = start + timedelta(seconds=args.ttl_seconds)
    base = args.local_url.rstrip("/")
    local_health = base + (args.health_path if args.health_path.startswith("/") else "/" + args.health_path)
    if args.mode == "internet_lab":
        assert public_url is not None
        target = public_url.rstrip("/") + "/"
        health = public_url.rstrip("/") + (args.health_path if args.health_path.startswith("/") else "/" + args.health_path)
    else:
        target = base + "/"
        health = local_health
    gate: dict[str, Any] = {"type": args.access_gate}
    if args.entry_url:
        gate["entry_url"] = args.entry_url
    return {
        "schema_version": "1.0",
        "deployment_id": args.deployment_id
        or f"DEP-{start.strftime('%Y%m%dT%H%M%SZ')}-{os.urandom(2).hex()}",
        "challenge_id": args.challenge_id,
        "challenge_version": args.challenge_version,
        "run_id": args.run_id,
        "mode": args.mode,
        "provider": args.provider,
        "target_url": target,
        "local_url": base + "/",
        "health_url": health,
        "public_ingress": args.mode == "internet_lab",
        "started_at": _iso(start),
        "expires_at": _iso(expires),
        "ttl_seconds": args.ttl_seconds,
        "access_gate": gate,
        "authorization_ref": args.authorization_ref,
        "owner": args.owner,
        "status": "active",
        "evidence_ref": str(args.evidence),
        "teardown_verified": False,
        "notes": args.notes or "",
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", required=True, choices=["local_isolated", "internet_lab"])
    parser.add_argument("--local-url", required=True)
    parser.add_argument("--health-path", default="/healthz")
    parser.add_argument("--challenge-id", required=True)
    parser.add_argument("--challenge-version", required=True)
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--owner", required=True)
    parser.add_argument("--authorization-ref", required=True)
    parser.add_argument("--ttl-seconds", type=int, required=True)
    parser.add_argument("--record", type=Path, required=True)
    parser.add_argument("--evidence", type=Path, required=True)
    parser.add_argument("--deployment-id")
    parser.add_argument("--provider")
    parser.add_argument("--access-gate")
    parser.add_argument("--entry-url")
    parser.add_argument("--app-pid-file", type=Path)
    parser.add_argument("--teardown-command")
    parser.add_argument("--notes", default="")
    parser.add_argument("--class", dest="vuln_class", help="vulnerability class required for internet_lab")
    parser.add_argument("--lab", type=Path, help="lab directory whose artifacts/lab.json records the class")
    parser.add_argument(
        "--allow-public-local-only",
        action="store_true",
        help="rejected: local-only classes cannot open a public tunnel",
    )
    args = parser.parse_args(argv)

    if args.ttl_seconds < 60:
        parser.error("--ttl-seconds must be at least 60")
    if args.mode == "internet_lab":
        if args.access_gate is None:
            parser.error(
                "--access-gate is required for internet_lab "
                "(use none_short_ttl for a short ungated demo, or a stronger gate)"
            )
        args.provider = args.provider or "cloudflared_quick_tunnel"
        if args.provider == "cloudflared_quick_tunnel" and shutil.which("cloudflared") is None:
            parser.error("cloudflared is not on PATH")
        if args.access_gate == "none_short_ttl" and args.ttl_seconds > 21600:
            parser.error("none_short_ttl deployments may live for at most 6 hours")
        if args.provider == "cloudflared_quick_tunnel" and args.access_gate != "none_short_ttl":
            parser.error(
                "a Cloudflare quick tunnel cannot enforce this access gate; "
                "use none_short_ttl or a provider that enforces the gate"
            )
        import deploy_policy

        resolved = deploy_policy.resolve_class(args.vuln_class, args.lab)
        if args.vuln_class and args.lab and deploy_policy.lab_class(args.lab) not in (None, args.vuln_class):
            parser.error("vulnerability classification does not match the lab")
        policy_errors = deploy_policy.public_tunnel_errors(
            deploy_policy.load_taxonomy(),
            resolved,
            owner=args.owner,
            authorization_ref=args.authorization_ref,
            ttl_seconds=args.ttl_seconds,
            access_gate=args.access_gate,
            allow_public_local_only=args.allow_public_local_only,
        )
        if policy_errors:
            parser.error("; ".join(policy_errors))
    else:
        args.access_gate = args.access_gate or "not_applicable"
        args.provider = args.provider or "local_process"

    local_url = args.local_url.rstrip("/") + "/"
    local_health = local_url + args.health_path.lstrip("/")
    local_code, _ = _wait_status(local_health, _LOCAL_HEALTH_TIMEOUT, public=False)
    if local_code is None:
        print(
            f"ERROR: local health endpoint is not reachable: {local_health}",
            file=sys.stderr,
        )
        return 2

    app_pid = _read_pid_file(args.app_pid_file)
    tunnel_process: subprocess.Popen[Any] | None = None
    tunnel_log = args.record.parent / "tunnel.log"
    tunnel_handle = None
    public_url: str | None = None
    public_code: int | None = None
    public_method: str | None = None
    try:
        if args.mode == "internet_lab":
            args.record.parent.mkdir(parents=True, exist_ok=True)
            tunnel_handle = tunnel_log.open("w", encoding="utf-8")
            tunnel_process = subprocess.Popen(
                [
                    "cloudflared",
                    "tunnel",
                    "--url",
                    args.local_url,
                    "--no-autoupdate",
                ],
                stdout=tunnel_handle,
                stderr=subprocess.STDOUT,
                text=True,
            )
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                public_url = parse_tunnel_url(tunnel_log.read_text(encoding="utf-8", errors="replace"))
                if public_url:
                    break
                if tunnel_process.poll() is not None:
                    break
                time.sleep(0.5)
            if not public_url:
                print("ERROR: cloudflared did not produce a quick-tunnel URL", file=sys.stderr)
                _stop_process(tunnel_process)
                return 2
            public_health = public_url.rstrip("/") + args.health_path
            public_code, public_method = _wait_status(public_health, 60, public=True)
            if public_code is None:
                print(
                    f"ERROR: public health endpoint did not pass: {public_health}",
                    file=sys.stderr,
                )
                _stop_process(tunnel_process)
                return 2

        record = _make_record(args, public_url)
        errors = validate_deployment_record(record)
        if errors:
            raise RuntimeError("deployment record failed validation: " + "; ".join(errors))
        _write_json_atomic(args.record, record)
        _write_evidence(
            args.evidence,
            record,
            local_status=local_code,
            public_status=public_code,
            public_method=public_method,
        )
        print(json.dumps(record, ensure_ascii=False), flush=True)

        stop_reason: dict[str, str | None] = {"status": None}

        def request_stop(signum: int, frame: Any) -> None:
            stop_reason["status"] = "stopped"

        old_term = signal.signal(signal.SIGTERM, request_stop)
        old_int = signal.signal(signal.SIGINT, request_stop)
        try:
            expires = datetime.fromisoformat(
                record["expires_at"].replace("Z", "+00:00")
            )
            while True:
                if stop_reason["status"] is not None:
                    break
                if tunnel_process is not None and tunnel_process.poll() is not None:
                    stop_reason["status"] = "failed"
                    break
                if _utcnow() >= expires:
                    stop_reason["status"] = "expired"
                    break
                time.sleep(1)
        finally:
            signal.signal(signal.SIGTERM, old_term)
            signal.signal(signal.SIGINT, old_int)

        final_status = stop_reason["status"] or "stopped"
        if tunnel_process is not None:
            _stop_process(tunnel_process)
        _stop_app(args, app_pid)
        # Give edge/container teardown a moment, then verify that the old endpoint is closed.
        public_health = record["health_url"]
        after_stop: int | None = None
        teardown_deadline = time.monotonic() + 15
        while time.monotonic() < teardown_deadline:
            time.sleep(1)
            after_stop = _curl_status(
                public_health, timeout=8, doh=args.mode == "internet_lab"
            )
            if after_stop is None:
                after_stop = _http_status(public_health, timeout=8)
            if after_stop is None or not (200 <= after_stop < 400):
                break
        teardown_ok = after_stop is None or not (200 <= after_stop < 400)
        if not teardown_ok:
            final_status = "failed"
            print(
                "warning: teardown could not be confirmed; the target is still answering",
                file=sys.stderr,
            )
        record.update(
            {
                "status": final_status,
                "stopped_at": _iso(_utcnow()),
                "teardown_verified": bool(teardown_ok),
            }
        )
        _write_json_atomic(args.record, record)
        with args.evidence.open("a", encoding="utf-8") as handle:
            handle.write(
                f"\ntorn_down_at={record['stopped_at']}\n"
                f"status={final_status}\nteardown_verified={teardown_ok}\n"
            )
        return 0
    except KeyboardInterrupt:
        _stop_process(tunnel_process) if tunnel_process is not None else None
        _stop_app(args, app_pid)
        return 130
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        if tunnel_process is not None:
            _stop_process(tunnel_process)
        _stop_app(args, app_pid)
        return 2
    finally:
        if tunnel_handle is not None:
            tunnel_handle.close()


if __name__ == "__main__":
    raise SystemExit(main())
