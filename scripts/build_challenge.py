#!/usr/bin/env python3
"""Orchestrate one end-to-end challenge build: select -> prompt -> (agent build) -> verify ->
register -> deploy. This is the glue that turns the deterministic selector into a hands-off
pipeline; the only non-deterministic stage is the agent build, which is pluggable via
``--agent-cmd`` (or FACTORY_AGENT_CMD / .factory/agent.env) so any coding-agent CLI can fill it.

Stages:
  1. select      scripts/select_challenge.py picks the least-covered cell
  2. generate    non-expert cells: scripts/new_lab.py writes a runnable chassis lab with everything
                 except the vulnerability (references/15-chassis-lab.md); --no-chassis skips this
  3. prompt      the prompt is written to <workdir>/BUILD_PROMPT.txt (chassis labs get a short one
                 that covers only the work left)
  4. build       run --agent-cmd to build the lab (or stop here for a manual/worker build)
  5. verify      scripts/check_lab.py, plus scripts/verify_lab.py (both builds + dual oracle in
                 Docker) for chassis labs, then scripts/check_fidelity.py for banking labs.
                 Functional validation is mandatory: a missing Playwright install or a failed
                 check fails the build, and deploy does not run. Compose labs use artifact checks.
                 On failure the agent gets the gate output and up to --fix-rounds more attempts.
  6. register    append/promote a row in coverage/registry.json (so the next selection accounts for it)
  7. deploy      scripts/run-lab.sh [--tunnel] (optional)

Chassis builds write <workdir>/timing.json with setup, cache, agent, retry,
verification and total seconds. The factory keeps the mandatory gates; the
agent prompt uses the configured validation Python and does not ask the agent
to reinstall that environment.

Examples:
  # plan only: choose the cell and write the prompt, do nothing else
  scripts/build_challenge.py --workdir runs --dry-run

  # full hands-off loop with a coding-agent CLI ({prompt_file}, {workdir}, {slug}, {lab_dir})
  scripts/build_challenge.py --workdir runs --industry education \
    --agent-cmd 'my-agent --file {prompt_file} --cwd {workdir}' --register --deploy

  # resume after a manual/worker build: verify an existing lab, then register + deploy
  scripts/build_challenge.py --verify-only runs/education-v05-easy \
    --class V05 --industry education --difficulty easy --register --deploy
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import secrets
import shlex
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import factory_setup as fs  # noqa: E402
import new_lab  # noqa: E402
import select_challenge as sc  # noqa: E402
import verify_lab  # noqa: E402

DEFAULT_REGISTRY = ROOT / "coverage" / "registry.json"
DEFAULT_TAXONOMY = ROOT / "coverage" / "taxonomy.json"
COMPOSE_FILES = ("compose.yaml", "compose.yml", "docker-compose.yaml", "docker-compose.yml")
VALID_PROTOCOLS = ("auto", "quic", "http2")
_SKIP_DIRS = {"node_modules", ".git", "__pycache__", ".venv", "venv"}
GATE_TAIL_LINES = 80


def _has_compose(directory: Path) -> bool:
    return any((directory / name).is_file() for name in COMPOSE_FILES)


def _find_lab_dir(workdir: Path, slug: str) -> Path:
    """Locate the built lab: <workdir>/<slug> if present, else <workdir> if it looks like a lab."""
    candidate = workdir / slug
    if candidate.is_dir():
        return candidate
    if (workdir / "Dockerfile").is_file() or _has_compose(workdir):
        return workdir
    return candidate


def _unique_slug(registry: dict, industry: str, vuln_class: str, difficulty: str,
                 workdir: Path | None = None) -> str:
    """A slug not in the registry and, when workdir is given, not already a folder there."""
    base = f"{industry}-{vuln_class.lower()}-{difficulty}"
    existing = {lab.get("id") for lab in registry.get("labs", [])}

    def taken(slug: str) -> bool:
        return slug in existing or (workdir is not None and (workdir / slug).exists())

    if not taken(base):
        return base
    n = 2
    while taken(f"{base}-{n}"):
        n += 1
    return f"{base}-{n}"


def render_agent_cmd(
    template: str,
    *,
    prompt_file: str | Path,
    workdir: str | Path,
    slug: str,
    lab_dir: str | Path,
) -> str:
    """Safely substitute ONLY {prompt_file}, {workdir}, {slug}, {lab_dir} with shell quoting.

    Preserves arbitrary literal braces (e.g. JSON or jq expressions) and safely handles
    placeholders inside double quotes, single quotes, or ``$(...)`` command substitutions so
    spaces and shell metacharacters in paths cannot inject commands.
    """
    tokens = {
        "{prompt_file}": str(prompt_file),
        "{workdir}": str(workdir),
        "{slug}": str(slug),
        "{lab_dir}": str(lab_dir),
    }
    quoted = {k: shlex.quote(v) for k, v in tokens.items()}

    out: list[str] = []
    stack: list[str] = ["NORMAL"]
    i = 0
    n = len(template)

    while i < n:
        state = stack[-1]
        if state == "NORMAL":
            matched = False
            for tok, qval in quoted.items():
                for wrap in (f'"{tok}"', f"'{tok}'", tok):
                    if template.startswith(wrap, i):
                        out.append(qval)
                        i += len(wrap)
                        matched = True
                        break
                if matched:
                    break
            if matched:
                continue
            ch = template[i]
            if ch == "\\" and i + 1 < n:
                out.append(template[i : i + 2])
                i += 2
            elif ch == "'":
                stack.append("SQUOTE")
                out.append(ch)
                i += 1
            elif ch == '"':
                stack.append("DQUOTE")
                out.append(ch)
                i += 1
            elif ch == "$" and i + 1 < n and template[i + 1] == "(":
                stack.append("NORMAL")
                out.append("$(")
                i += 2
            elif ch == ")" and len(stack) > 1:
                stack.pop()
                out.append(ch)
                i += 1
            else:
                out.append(ch)
                i += 1
        elif state == "DQUOTE":
            matched = False
            for tok, qval in quoted.items():
                if template.startswith(tok, i):
                    out.append(f'"{qval}"')
                    i += len(tok)
                    matched = True
                    break
            if matched:
                continue
            ch = template[i]
            if ch == "\\" and i + 1 < n:
                out.append(template[i : i + 2])
                i += 2
            elif ch == '"':
                stack.pop()
                out.append(ch)
                i += 1
            elif ch == "$" and i + 1 < n and template[i + 1] == "(":
                stack.append("NORMAL")
                out.append("$(")
                i += 2
            else:
                out.append(ch)
                i += 1
        else:  # SQUOTE
            matched = False
            for tok, qval in quoted.items():
                if template.startswith(tok, i):
                    out.append(f"'{qval}'")
                    i += len(tok)
                    matched = True
                    break
            if matched:
                continue
            ch = template[i]
            if ch == "'":
                stack.pop()
            out.append(ch)
            i += 1

    return "".join(out)


def _has_dockerfile(lab_dir: Path) -> bool:
    if (lab_dir / "Dockerfile").is_file():
        return True
    for path in lab_dir.rglob("Dockerfile"):
        if any(part in _SKIP_DIRS for part in path.relative_to(lab_dir).parts):
            continue
        if path.is_file():
            return True
    return False


def format_agent_line(line: str) -> list[str]:
    """Turn one line of agent output into readable progress lines. Claude Code's stream-json
    events are summarised; anything else passes through unchanged."""
    try:
        event = json.loads(line)
        kind = event["type"]
    except (ValueError, TypeError, KeyError):
        return [line]
    if kind == "result":
        return [f"agent failed: {event.get('result') or event.get('subtype')}"
                if event.get("is_error") else "agent finished"]
    if kind != "assistant":
        return []
    out = []
    for block in event.get("message", {}).get("content", []):
        if block.get("type") == "text":
            out += [t for t in block.get("text", "").splitlines() if t.strip()]
        elif block.get("type") == "tool_use":
            args = block.get("input", {})
            detail = next((str(args[k]) for k in ("description", "file_path", "command", "pattern")
                           if args.get(k)), "")
            out.append(f"> {block.get('name')}: {' '.join(detail.split())[:120]}")
    return out


def banking_lab(lab_dir: Path) -> bool:
    spec = lab_dir / "artifacts" / "app-spec.json"
    if not spec.is_file():
        return False
    try:
        data = json.loads(spec.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return data.get("family") == "banking"


def fidelity_lab(lab_dir: Path) -> bool:
    spec = lab_dir / "artifacts" / "app-spec.json"
    if not spec.is_file():
        return False
    try:
        data = json.loads(spec.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return False
    return data.get("family") in {"banking", "ecommerce", "healthcare"}


def _interpreter_has_playwright(python: str) -> bool:
    if not python:
        return False
    path = Path(python)
    if path.is_absolute() and not path.is_file():
        return False
    try:
        probe = subprocess.run(
            [python, "-c", "import playwright"],
            capture_output=True,
            text=True,
        )
    except OSError:
        return False
    return probe.returncode == 0


def fidelity_python() -> str:
    candidates = [
        sys.executable,
        str(ROOT / ".venv" / "bin" / "python"),
        shutil.which("python3") or "",
        "/tmp/pw/bin/python",
    ]
    for python in candidates:
        if python and _interpreter_has_playwright(python):
            return python
    return sys.executable


def _lab_snapshot(lab_dir: Path) -> dict[str, str]:
    snapshot: dict[str, str] = {}
    if not lab_dir.is_dir():
        return snapshot
    for path in sorted(lab_dir.rglob("*")):
        if not path.is_file() or any(part in _SKIP_DIRS for part in path.parts):
            continue
        if "artifacts" in path.parts and path.suffix in {".png", ".json"}:
            continue
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        snapshot[path.relative_to(lab_dir).as_posix()] = digest
    return snapshot


def _changed_files(before: dict[str, str], after: dict[str, str]) -> dict[str, list[str]]:
    added = sorted(path for path in after if path not in before)
    removed = sorted(path for path in before if path not in after)
    modified = sorted(path for path in after if path in before and before[path] != after[path])
    return {"added": added, "modified": modified, "removed": removed}


def _write_timing(workdir: Path, record: dict) -> None:
    workdir.mkdir(parents=True, exist_ok=True)
    (workdir / "timing.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    cache = record.get("cache") or {}
    print(
        "timing  : "
        f"setup {record.get('setup_seconds', 0):.1f}s, "
        f"agent {record.get('agent_seconds', 0):.1f}s, "
        f"retries {record.get('retries', 0)}, "
        f"verify {record.get('verify_seconds', 0):.1f}s, "
        f"total {record.get('total_seconds', 0):.1f}s, "
        f"chassis cache {'hit' if cache.get('chassis_hit') else 'miss'}",
        flush=True,
    )


def _environment_setup(use_chassis: bool) -> dict:
    """Time the configured validation environment and the chassis cache check."""
    started = time.monotonic()
    python = fidelity_python()
    playwright_ready = _interpreter_has_playwright(python)
    chassis_hit = False
    chassis_tag = ""
    if use_chassis and shutil.which(verify_lab._docker()[0]):
        chassis_tag = new_lab.chassis.image_tag()
        want = new_lab.chassis.current_hash()
        have = new_lab.chassis.installed_hash()
        chassis_hit = have == want
        if not chassis_hit and new_lab.chassis.ensure() != 0:
            raise RuntimeError(f"chassis image {chassis_tag} could not be prepared")
    return {
        "setup_seconds": round(time.monotonic() - started, 3),
        "validation_python": python,
        "playwright_ready": playwright_ready,
        "cache": {
            "chassis_hit": chassis_hit,
            "chassis_tag": chassis_tag,
            "validation_environment": str(ROOT / ".venv"),
        },
    }


def run_fidelity(lab_dir: Path) -> tuple[bool, str]:
    """Start the vulnerable build and run the Playwright gate. Missing tools fail closed."""
    python = fidelity_python()
    probe = subprocess.run([python, "-c", "import playwright"], capture_output=True, text=True)
    if probe.returncode != 0:
        return False, "ERROR  playwright is required for functional validation"

    docker = verify_lab._docker()
    slug = verify_lab._NAME_RE.sub("-", lab_dir.name.lower()).strip("-.") or "lab"
    image = f"vwf-fidelity-{slug}:vulnerable"
    name = f"vwf-fidelity-{slug}"
    flag = "FLAG{fidelityGateCheckValue0001}"
    notes: list[str] = []
    try:
        built = subprocess.run(
            [*docker, "build", "-q", "--build-arg", "LAB_VARIANT=vulnerable", "-t", image, str(lab_dir)],
            capture_output=True,
            text=True,
        )
        if built.returncode != 0:
            return False, "ERROR  fidelity image build failed\n" + (built.stderr or built.stdout or "")[-2000:]
        port = 0
        started = None
        for _attempt in range(5):
            port = verify_lab._free_port()
            subprocess.run([*docker, "rm", "-f", "--", name], capture_output=True)
            started = subprocess.run(
                [*docker, "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:3000",
                 "-e", f"LAB_FLAG={flag}", image],
                capture_output=True,
                text=True,
            )
            if started.returncode == 0:
                break
            if not verify_lab.port_publish_failed(started.stderr or ""):
                return False, "ERROR  fidelity container failed to start\n" + (started.stderr or "")[:300]
        if started is None or started.returncode != 0:
            return False, "ERROR  fidelity container could not publish a port"
        if not verify_lab._wait_healthy(port):
            return False, "ERROR  fidelity container never became healthy"
        out_dir = lab_dir / "artifacts" / "fidelity"
        checked = subprocess.run(
            [python, str(SCRIPTS / "check_fidelity.py"), "--url", f"http://127.0.0.1:{port}",
             "--out", str(out_dir), "--lab", str(lab_dir)],
            capture_output=True,
            text=True,
        )
        text = (checked.stdout + checked.stderr).replace(flag, "FLAG{redacted}")
        notes.append(text.strip() or "fidelity check produced no output")
        if checked.returncode != 0:
            return False, "ERROR  functional validation failed\n" + "\n".join(notes)
        notes.append("OK     functional validation")
        return True, "\n".join(notes)
    finally:
        subprocess.run([*docker, "rm", "-f", "--", name], capture_output=True)
        subprocess.run([*docker, "rmi", "-f", image], capture_output=True)


FIXTURE_MARKER = "artifacts/TEST_FIXTURE"
STAGE_SECONDS: dict[str, float] = {}  # filled by verify(), recorded in timing.json


def standard_tier(lab_dir: Path) -> bool:
    return (lab_dir / "src" / "portal").is_dir()


def run_portal(lab_dir: Path, *, variant: str = "vulnerable", baseline: Path | None = None) -> tuple[bool, str]:
    """Start one build and run check_portal.py with browser checks. Missing tools fail closed."""
    python = fidelity_python()
    if subprocess.run([python, "-c", "import playwright"], capture_output=True).returncode != 0:
        return False, "ERROR  playwright is required for portal verification"
    if not (ROOT / "tests" / "ui" / "node_modules" / "axe-core").is_dir():
        return False, "ERROR  axe-core is required for portal verification: npm ci --prefix tests/ui"
    docker = verify_lab._docker()
    slug = verify_lab._NAME_RE.sub("-", lab_dir.name.lower()).strip("-.") or "lab"
    image, name = f"vwf-portal-{slug}:{variant}", f"vwf-portal-{slug}"
    flag, password = "FLAG{" + secrets.token_urlsafe(24) + "}", secrets.token_urlsafe(18)
    totp_key = "".join(secrets.choice("ABCDEFGHIJKLMNOPQRSTUVWXYZ234567") for _ in range(32))
    out_dir = lab_dir / "artifacts" / "evidence" / "portal" / variant
    try:
        built = subprocess.run([*docker, "build", "-q", "--build-arg", f"LAB_VARIANT={variant}", "-t", image,
                                str(lab_dir)], capture_output=True, text=True)
        if built.returncode != 0:
            return False, "ERROR  portal image build failed\n" + (built.stderr or built.stdout or "")[-2000:]
        with tempfile.TemporaryDirectory() as tmp:
            flag_file, password_file = Path(tmp) / "run.flag", Path(tmp) / "staff"
            staff_lines = f"LAB_STAFF_PASSWORD={password}\nLAB_STAFF_TOTP_SECRET={totp_key}"
            for path, line in ((flag_file, f"LAB_FLAG={flag}"), (password_file, staff_lines)):
                path.touch(mode=0o600)
                path.write_text(line + "\n", encoding="utf-8")
            started = None
            for _attempt in range(5):
                port = verify_lab._free_port()
                subprocess.run([*docker, "rm", "-f", "--", name], capture_output=True)
                started = subprocess.run(
                    [*docker, "run", "-d", "--name", name, "-p", f"127.0.0.1:{port}:3000",
                     "--env-file", str(flag_file), "--env-file", str(password_file), image],
                    capture_output=True, text=True)
                if started.returncode == 0 or not verify_lab.port_publish_failed(started.stderr or ""):
                    break
            if started is None or started.returncode != 0 or not verify_lab._wait_healthy(port):
                return False, "ERROR  portal container did not become healthy"
            command = [python, str(SCRIPTS / "check_portal.py"), f"http://127.0.0.1:{port}", str(out_dir),
                       "--flag-file", str(flag_file), "--staff-file", str(password_file), "--ui"]
            if baseline:
                command += ["--baseline", str(baseline)]
            checked = subprocess.run(command, capture_output=True, text=True, timeout=900)
        text = (checked.stdout + checked.stderr).replace(flag, "FLAG{redacted}").replace(password, "[redacted]").replace(totp_key, "[redacted]")
        if checked.returncode != 0:
            return False, "ERROR  portal verification failed\n" + text[-4000:]
        report = json.loads((out_dir / "portal.json").read_text(encoding="utf-8"))
        return True, f"OK     portal verification: {report['checks']} checks"
    finally:
        subprocess.run([*docker, "rm", "-f", "--", name], capture_output=True)
        subprocess.run([*docker, "rmi", "-f", image], capture_output=True)


def _timed(stage: str, call):
    started = time.monotonic()
    try:
        return call()
    finally:
        STAGE_SECONDS[stage] = round(time.monotonic() - started, 1)


def verify(lab_dir: Path) -> tuple[bool, str]:
    STAGE_SECONDS.clear()
    ok, out = _verify_gates(lab_dir)
    if ok and standard_tier(lab_dir):
        for variant in ("vulnerable", "secure"):  # evidence is kept for both builds
            ok, portal_out = _timed(f"portal_{variant}", lambda v=variant: run_portal(lab_dir, variant=v))
            out += "\n" + portal_out.replace("portal verification", f"portal verification ({variant})")
            if not ok:
                break
    if (lab_dir / FIXTURE_MARKER).is_file():
        out += "\nNOTE   test fixture: this result checks the gates, not a supported challenge"
    return ok, out


def _verify_gates(lab_dir: Path) -> tuple[bool, str]:
    if _has_compose(lab_dir):
        errors: list[str] = []
        notes: list[str] = []
        compose_name = next(name for name in COMPOSE_FILES if (lab_dir / name).is_file())
        compose_path = lab_dir / compose_name
        if not compose_path.read_text(encoding="utf-8", errors="replace").strip():
            errors.append(f"ERROR  {compose_name}: compose file is empty")
        else:
            notes.append(f"OK     compose file: {compose_name}")
        if not _has_dockerfile(lab_dir):
            errors.append("ERROR  compose lab missing Dockerfile")
        else:
            notes.append("OK     Dockerfile present")
        truth = lab_dir / "artifacts" / "ground-truth.json"
        if truth.is_file():
            proc = subprocess.run(
                [sys.executable, str(SCRIPTS / "validate_artifacts.py"), "--truth", str(truth)],
                capture_output=True,
                text=True,
            )
            val_out = (proc.stdout + proc.stderr).strip()
            if proc.returncode != 0:
                errors.append(val_out or "ERROR  validate_artifacts.py failed on artifacts/ground-truth.json")
            else:
                notes.append(val_out or "OK     artifacts/ground-truth.json valid")
        summary = f"{'PASS' if not errors else 'FAIL'}: {len(errors)} error(s) (compose lab)"
        return len(errors) == 0, "\n".join([*notes, *errors, summary])

    proc = _timed("static", lambda: subprocess.run(
        [sys.executable, str(SCRIPTS / "check_lab.py"), str(lab_dir)],
        capture_output=True,
        text=True,
    ))
    static_out = proc.stdout + proc.stderr
    if proc.returncode != 0 or not verify_lab.uses_chassis(lab_dir):
        return proc.returncode == 0, static_out
    dyn = _timed("oracle_including_builds", lambda: subprocess.run(
        [sys.executable, str(SCRIPTS / "verify_lab.py"), str(lab_dir)],
        capture_output=True,
        text=True,
    ))
    combined = static_out + (dyn.stdout + dyn.stderr)
    if dyn.returncode != 0 or not fidelity_lab(lab_dir):
        return dyn.returncode == 0, combined
    fidelity_ok, fidelity_out = _timed("fidelity", lambda: run_fidelity(lab_dir))
    return fidelity_ok, combined + "\n" + fidelity_out


def docker_available() -> bool:
    return shutil.which(verify_lab._docker()[0]) is not None


def fix_prompt(prompt: str, gate_output: str, attempt: int) -> str:
    tail = "\n".join(gate_output.rstrip().splitlines()[-GATE_TAIL_LINES:])
    return (
        f"{prompt}\n\nFIX ROUND {attempt}: the lab already exists and the factory gate below failed. Fix the "
        "causes in place (do not start over). Do not create a temporary Python environment. "
        "The factory reruns the mandatory gates.\n\n"
        f"GATE OUTPUT (last {GATE_TAIL_LINES} lines):\n{tail}\n"
    )


AGENT_RUNS: list[dict] = []  # model and usage of each agent run, from stream-json result events


def note_agent_result(line: str) -> None:
    try:
        event = json.loads(line)
    except ValueError:
        return
    if isinstance(event, dict) and event.get("type") == "result":
        usage = event.get("modelUsage") or {}
        AGENT_RUNS.append({"models": sorted(usage), "usage": usage, "turns": event.get("num_turns"),
                           "cost_usd": event.get("total_cost_usd"), "outcome": event.get("subtype")})


def stamp_manifest(lab_dir: Path) -> None:
    """Record the source that was actually verified, and the agent runs that produced it."""
    path = lab_dir / "artifacts" / "app-manifest.json"
    if not path.is_file():
        return
    manifest = json.loads(path.read_text(encoding="utf-8"))
    digest = new_lab.source_hash(lab_dir)
    scaffold = manifest.get("build", {}).get("scaffold_sha256") or manifest["application"]["source_sha256"]
    manifest["application"].update(version=digest[:12], source_sha256=digest)
    manifest["build"] = {"scaffold_sha256": scaffold, "agent_runs": AGENT_RUNS}
    _atomic_write_json(path, manifest)


def run_agent(rendered: str, workdir: Path, env: dict) -> int:
    # Stream the agent's output line-by-line (flushed) so the console/panel shows progress while
    # the build runs, instead of nothing until the agent exits.
    proc = subprocess.Popen(
        rendered,
        shell=True,
        cwd=str(workdir),
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            note_agent_result(line)
            for shown in format_agent_line(line.rstrip("\n")):
                print(shown, flush=True)
    finally:
        proc.stdout.close()
    return proc.wait()


def _variant_industry(variant: str | None) -> str | None:
    if variant in new_lab.BANKING_VARIANTS:
        return "banking"
    if variant in new_lab.ECOMMERCE_VARIANTS:
        return "ecommerce"
    if variant in new_lab.HEALTHCARE_VARIANTS:
        return "healthcare"
    return None


def chassis_prompt_preview(selection: dict, target: Path, variant: str | None = None) -> str:
    """Render the chassis prompt without touching the workdir (dry run)."""
    with tempfile.TemporaryDirectory() as tmp:
        lab = Path(tmp) / target.name
        new_lab.generate(
            lab, selection["class"], selection["industry"], selection["difficulty"], variant=variant,
        )
        return new_lab.agent_prompt(lab).replace(str(lab.resolve()), str(target.resolve()))


def _atomic_write_json(path: Path, data: dict) -> None:
    payload = json.dumps(data, indent=2) + "\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(dir=str(path.parent), prefix=".registry-", suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp_name, path)
    except Exception:
        try:
            os.unlink(tmp_name)
        except OSError:
            pass
        raise


def register(registry_path: Path, lab_id: str, cls: str, industry: str, difficulty: str,
             shape: str = "single", status: str = "built") -> bool:
    sc.ensure_registry(registry_path)
    data = json.loads(registry_path.read_text(encoding="utf-8"))
    labs = data.setdefault("labs", [])
    for lab in labs:
        if lab.get("id") == lab_id:
            if lab.get("status") == "in_progress" and status == "built":
                lab["status"] = "built"
                lab["class"] = cls
                lab["industry"] = industry
                lab["difficulty"] = difficulty
                lab["shape"] = shape
                _atomic_write_json(registry_path, data)
                return True
            return False
    labs.append({
        "id": lab_id, "class": cls, "also_classes": [],
        "industry": industry, "difficulty": difficulty, "shape": shape, "status": status,
    })
    _atomic_write_json(registry_path, data)
    return True


def _validate_cell(taxonomy: dict, *, vuln_class: str, industry: str, difficulty: str) -> None:
    class_ids = [c["id"] for c in taxonomy["classes"]]
    industry_ids = [i["id"] for i in taxonomy["industries"]]
    difficulty_ids = [d["id"] for d in taxonomy["difficulties"]]
    for name, value, allowed in (
        ("class", vuln_class, class_ids),
        ("industry", industry, industry_ids),
        ("difficulty", difficulty, difficulty_ids),
    ):
        if value not in allowed:
            raise ValueError(f"unknown {name}: {value!r} (choices: {', '.join(allowed)})")


def _resolve_tunnel_allowed(
    taxonomy: dict,
    vuln_class: str | None,
    *,
    no_tunnel: bool,
    allow_public_local_only: bool,
) -> bool:
    if no_tunnel:
        return False
    if vuln_class:
        cls = sc._lookup(taxonomy["classes"], vuln_class)
        if cls.get("local_only") and not allow_public_local_only:
            print(
                f"warning: {cls['id']} ({cls['family']}) is marked local_only; disabling public "
                "tunnel (pass --allow-public-local-only to override).",
                file=sys.stderr,
            )
            return False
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
    ap.add_argument("--agent-cmd", help="command template to build the lab; {prompt_file} {workdir} {slug} {lab_dir} substituted")
    ap.add_argument("--dry-run", action="store_true", help="plan only: select and write prompt without running an agent")
    ap.add_argument("--no-chassis", action="store_true",
                    help="build single-container labs from scratch instead of generating them on the chassis")
    ap.add_argument("--fix-rounds", type=int, default=2,
                    help="extra agent attempts with the gate output when verify fails (default 2, 0 disables)")
    ap.add_argument("--verify-only", type=Path, help="skip selection; verify this existing lab dir")
    ap.add_argument("--register", action="store_true", help="append a registry row when verify passes")
    ap.add_argument("--deploy", action="store_true", help="run run-lab.sh after a passing verify")
    ap.add_argument("--no-tunnel", action="store_true", help="with --deploy, do not open a tunnel")
    ap.add_argument(
        "--allow-public-local-only",
        action="store_true",
        help="allow opening a public tunnel even for local_only classes (SSRF/CMDi/Upload)",
    )
    ap.add_argument(
        "--protocol",
        default="auto",
        choices=VALID_PROTOCOLS,
        help="cloudflared transport for --deploy (quic|http2|auto)",
    )
    ap.add_argument(
        "--mode",
        choices=("standard", "variant", "composed", "custom"),
        default="standard",
        help="standard keeps the current generator; variant and composed must be selected explicitly; custom is an alias for composed",
    )
    ap.add_argument("--tier", choices=new_lab.TIERS, default="classic",
                    help="standard adds accounts and staff workflows (Northgate banking only)")
    ap.add_argument("--variant", help="reference application variant for --mode variant")
    ap.add_argument("--requirement", help="business requirement for --mode composed")
    ap.add_argument("--requirement-file", type=Path, help="business requirement file for --mode composed")
    ap.add_argument("--corrections", type=int, default=2, help="bounded planner corrections for composed mode")
    ap.add_argument("--plan-timeout", type=int, default=300, help="planner timeout in seconds for composed mode")
    args = ap.parse_args(argv)

    if args.mode in {"composed", "custom"}:
        import composed_generate
        return composed_generate.run(args)
    if args.mode == "standard" and (args.variant or args.requirement or args.requirement_file):
        print("error: standard mode does not take --variant or a business requirement", file=sys.stderr)
        return 2
    if args.mode == "variant" and not args.variant:
        print("error: variant mode requires --variant", file=sys.stderr)
        return 2
    if args.mode == "variant" and (args.requirement or args.requirement_file):
        print("error: variant mode does not take a business requirement", file=sys.stderr)
        return 2

    taxonomy = sc._load(args.taxonomy)

    # Resume path: verify (and optionally register/deploy) an already-built lab.
    if args.verify_only:
        lab_dir = args.verify_only
        if not lab_dir.is_dir():
            print(f"error: not a directory: {lab_dir}", file=sys.stderr)
            return 2
        if args.register:
            if not all((args.vuln_class, args.industry, args.difficulty)):
                print("error: --register needs --class --industry --difficulty in verify-only mode", file=sys.stderr)
                return 2
            try:
                _validate_cell(
                    taxonomy,
                    vuln_class=args.vuln_class,
                    industry=args.industry,
                    difficulty=args.difficulty,
                )
            except ValueError as exc:
                print(f"error: {exc}", file=sys.stderr)
                return 2
        ok, out = verify(lab_dir)
        print(out.rstrip())
        print(f"verify: {'PASS' if ok else 'FAIL'} ({lab_dir})")
        if not ok:
            return 1
        if args.register and (lab_dir / FIXTURE_MARKER).is_file():
            print("error: a test fixture cannot be registered as a challenge", file=sys.stderr)
            return 2
        if args.register:
            shape = "chain" if (args.difficulty == "expert" or _has_compose(lab_dir)) else "single"
            added = register(
                args.registry,
                lab_dir.name,
                args.vuln_class,
                args.industry,
                args.difficulty,
                shape=shape,
            )
            print(f"registry: {'added' if added else 'already present'} {lab_dir.name}")
        if args.deploy:
            use_tunnel = _resolve_tunnel_allowed(
                taxonomy,
                args.vuln_class,
                no_tunnel=args.no_tunnel,
                allow_public_local_only=args.allow_public_local_only,
            )
            return deploy(lab_dir, tunnel=use_tunnel, protocol=args.protocol)
        return 0

    # Stages 1-3: select a cell, generate the chassis lab, emit the prompt.
    registry = sc.ensure_registry(args.registry)
    industry = args.industry
    if args.mode == "variant":
        family = _variant_industry(args.variant)
        if family is None:
            print(f"error: unknown reference variant {args.variant!r}", file=sys.stderr)
            return 2
        if industry and industry != family:
            print(f"error: variant {args.variant} belongs to {family}, not {industry}", file=sys.stderr)
            return 2
        industry = family
    try:
        selection = sc.select(taxonomy, registry, industry=industry,
                              vuln_class=args.vuln_class, difficulty=args.difficulty, seed=args.seed)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    started = time.monotonic()
    slug = _unique_slug(registry, selection["industry"], selection["class"], selection["difficulty"],
                        workdir=args.workdir)
    target_lab_dir = args.workdir / slug
    use_chassis = not args.no_chassis and selection["difficulty"] != "expert"
    variant = None
    if args.mode == "variant":
        variant = args.variant
        family = _variant_industry(variant)
        if family is None:
            print(f"error: unknown reference variant {variant!r}", file=sys.stderr)
            return 2
        if selection["industry"] != family:
            print(
                f"error: variant {variant} belongs to {family}, not {selection['industry']}",
                file=sys.stderr,
            )
            return 2
        if not use_chassis:
            print("error: reference variants require the chassis path", file=sys.stderr)
            return 2
        print(f"mode    : variant ({variant})")
    print(f"selected: {selection['class']} / {selection['industry']} / {selection['difficulty']}")
    print(f"slug    : {slug}")

    args.workdir.mkdir(parents=True, exist_ok=True)
    timing = {
        "mode": args.mode,
        "slug": slug,
        "setup_seconds": 0.0,
        "generate_seconds": 0.0,
        "agent_seconds": 0.0,
        "retries": 0,
        "verify_seconds": 0.0,
        "deploy_seconds": 0.0,
        "total_seconds": 0.0,
        "attempts": [],
        "changed_files": {"added": [], "modified": [], "removed": []},
        "validation_python": fidelity_python(),
        "playwright_ready": False,
        "cache": {"chassis_hit": False, "chassis_tag": "", "validation_environment": str(ROOT / ".venv")},
        "chassis": "",
    }
    if use_chassis and not args.dry_run:
        try:
            setup = _environment_setup(True)
        except RuntimeError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 1
        timing.update({
            "setup_seconds": setup["setup_seconds"],
            "validation_python": setup["validation_python"],
            "playwright_ready": setup["playwright_ready"],
            "cache": setup["cache"],
        })
        print(
            f"setup   : validation python {timing['validation_python']}; "
            f"chassis cache {'hit' if timing['cache']['chassis_hit'] else 'miss'} "
            f"in {timing['setup_seconds']:.1f}s",
            flush=True,
        )
    if use_chassis and args.dry_run:
        prompt = chassis_prompt_preview(selection, target_lab_dir, variant)
        print("path    : chassis (fast) — the lab would be generated, then finished by the agent")
    elif use_chassis:
        generated_at = time.monotonic()
        files = new_lab.generate(
            target_lab_dir, selection["class"], selection["industry"], selection["difficulty"], variant=variant,
            tier=args.tier, seed=int(args.seed) if str(args.seed).isdigit() else 1,
        )
        prompt = new_lab.agent_prompt(target_lab_dir)
        timing["generate_seconds"] = round(time.monotonic() - generated_at, 3)
        timing["chassis"] = new_lab.chassis.image_tag()
        print(f"generate: {target_lab_dir} ({len(files)} files on {new_lab.chassis.image_tag()}) "
              f"in {timing['generate_seconds']:.1f}s", flush=True)
    else:
        prompt = sc.build_prompt(
            selection,
            taxonomy,
            repo_root=ROOT,
            output_dir=target_lab_dir,
            managed_registry=args.register,
        )
    prompt_file = args.workdir / "BUILD_PROMPT.txt"
    prompt_file.write_text(prompt + "\n", encoding="utf-8")
    print(f"prompt  : {prompt_file}")

    # Stage 4: build. Without an agent command (or with --dry-run) this is a plan/manual stop.
    agent_cmd = None
    if not args.dry_run:
        agent_cmd = (
            args.agent_cmd
            or os.environ.get("FACTORY_AGENT_CMD")
            or fs.read_agent_env().get("FACTORY_AGENT_CMD")
        )

    if not agent_cmd:
        if not args.dry_run:
            timing["total_seconds"] = round(time.monotonic() - started, 3)
            _write_timing(args.workdir, timing)
        print("\nno --agent-cmd: plan/manual mode. Build the lab from the prompt, then resume with:")
        print(f"  scripts/build_challenge.py --verify-only {target_lab_dir} "
              f"--class {selection['class']} --industry {selection['industry']} "
              f"--difficulty {selection['difficulty']} --register --deploy")
        return 0

    if use_chassis and not docker_available():
        print("error: the chassis fast path verifies labs in Docker, and docker was not found "
              "(install Docker, or pass --no-chassis)", file=sys.stderr)
        return 2

    attempt = 0
    current_prompt = prompt_file
    before = _lab_snapshot(target_lab_dir)
    while True:
        rendered = render_agent_cmd(
            agent_cmd,
            prompt_file=current_prompt,
            workdir=args.workdir,
            slug=slug,
            lab_dir=target_lab_dir,
        )
        label = "build" if attempt == 0 else f"fix {attempt}"
        print(f"\n{label:<8}: running configured agent command in {args.workdir}", flush=True)
        sub_env = {
            **os.environ,
            "FACTORY_PROMPT_FILE": str(current_prompt),
            "FACTORY_WORKDIR": str(args.workdir),
            "FACTORY_SLUG": slug,
            "FACTORY_LAB_DIR": str(target_lab_dir),
        }
        agent_started = time.monotonic()
        rc = run_agent(rendered, args.workdir, sub_env)
        agent_seconds = round(time.monotonic() - agent_started, 3)
        timing["agent_seconds"] = round(float(timing["agent_seconds"]) + agent_seconds, 3)
        if rc != 0:
            timing["total_seconds"] = round(time.monotonic() - started, 3)
            timing["changed_files"] = _changed_files(before, _lab_snapshot(target_lab_dir))
            _write_timing(args.workdir, timing)
            print(f"error: agent build command exited {rc}", file=sys.stderr)
            return 1

        # Stage 5: verify (the gate).
        lab_dir = _find_lab_dir(args.workdir, slug)
        gate_started = time.monotonic()
        stamp_manifest(lab_dir)
        ok, out = verify(lab_dir)
        verify_seconds = round(time.monotonic() - gate_started, 3)
        timing["stage_seconds"] = dict(STAGE_SECONDS)
        timing["agent_runs"] = list(AGENT_RUNS)
        timing["verify_seconds"] = round(float(timing["verify_seconds"]) + verify_seconds, 3)
        timing["attempts"].append({
            "attempt": attempt + 1,
            "agent_seconds": agent_seconds,
            "verify_seconds": verify_seconds,
            "passed": ok,
        })
        print(out.rstrip())
        print(f"verify: {'PASS' if ok else 'FAIL'} ({lab_dir}) in {verify_seconds:.1f}s", flush=True)
        if ok:
            break
        if attempt >= args.fix_rounds:
            timing["retries"] = attempt
            timing["total_seconds"] = round(time.monotonic() - started, 3)
            timing["changed_files"] = _changed_files(before, _lab_snapshot(lab_dir))
            _write_timing(args.workdir, timing)
            return 1
        attempt += 1
        timing["retries"] = attempt
        current_prompt = args.workdir / "FIX_PROMPT.txt"
        current_prompt.write_text(fix_prompt(prompt, out, attempt) + "\n", encoding="utf-8")
        print(f"verify: sending the failures back to the agent (fix round {attempt} of {args.fix_rounds})", flush=True)
    timing["retries"] = attempt
    timing["changed_files"] = _changed_files(before, _lab_snapshot(target_lab_dir))
    timing["total_seconds"] = round(time.monotonic() - started, 3)
    _write_timing(args.workdir, timing)
    changed = timing["changed_files"]
    print(
        "changed : "
        f"{len(changed['added'])} added, {len(changed['modified'])} modified, {len(changed['removed'])} removed",
        flush=True,
    )
    print(f"built   : {slug} in {timing['total_seconds']:.0f}s", flush=True)

    # Stage 6: register.
    if args.register:
        shape = "chain" if (selection["difficulty"] == "expert" or _has_compose(lab_dir)) else "single"
        added = register(
            args.registry,
            slug,
            selection["class"],
            selection["industry"],
            selection["difficulty"],
            shape=shape,
        )
        print(f"registry: {'added' if added else 'already present'} {slug}")

    # Stage 7: deploy.
    if args.deploy:
        use_tunnel = _resolve_tunnel_allowed(
            taxonomy,
            selection["class"],
            no_tunnel=args.no_tunnel,
            allow_public_local_only=args.allow_public_local_only,
        )
        deploy_started = time.monotonic()
        code = deploy(lab_dir, tunnel=use_tunnel, protocol=args.protocol)
        timing["deploy_seconds"] = round(time.monotonic() - deploy_started, 3)
        timing["total_seconds"] = round(time.monotonic() - started, 3)
        _write_timing(args.workdir, timing)
        return code
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
