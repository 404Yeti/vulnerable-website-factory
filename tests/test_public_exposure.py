"""Public tunnels need factory verification evidence; documentation must not bypass that."""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import deploy_app  # noqa: E402
import deploy_policy  # noqa: E402

AUTH_ARGS = [
    "--owner", "lab owner", "--authorization-ref", "approved", "--ttl-seconds", "7200",
    "--access-gate", "none_short_ttl",
]


class _Lab(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        env = mock.patch.dict(os.environ, {"FACTORY_VERIFIED_DIR": str(self.tmp / "verified")})
        env.start()
        self.addCleanup(env.stop)
        self.lab = self.tmp / "lab"
        (self.lab / "artifacts").mkdir(parents=True)
        (self.lab / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")

    def policy(self, *args: str) -> tuple[int, str]:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = deploy_policy.main(["--lab", str(self.lab), *args, *AUTH_ARGS])
        return rc, err.getvalue()


class EvidenceTests(_Lab):
    def test_self_declared_class_cannot_authorize_a_tunnel(self) -> None:
        rc, err = self.policy("--class", "V04")
        self.assertEqual(rc, 2)
        self.assertIn("verification", err)

    def test_lab_json_alone_cannot_authorize_a_tunnel(self) -> None:
        (self.lab / "artifacts" / "lab.json").write_text('{"class": "V04"}', encoding="utf-8")
        self.assertEqual(self.policy()[0], 2)

    def test_factory_verified_lab_may_open_a_tunnel(self) -> None:
        deploy_policy.record_verification(self.lab, "V04")
        self.assertEqual(self.policy(), (0, ""))
        self.assertEqual(self.policy("--class", "V04"), (0, ""))

    def test_declared_class_must_match_the_verified_class(self) -> None:
        deploy_policy.record_verification(self.lab, "V04")
        self.assertEqual(self.policy("--class", "V01")[0], 2)

    def test_verified_local_only_class_still_cannot_open_a_tunnel(self) -> None:
        deploy_policy.record_verification(self.lab, "V07")
        rc, err = self.policy()
        self.assertEqual(rc, 2)
        self.assertIn("local-only", err)

    def test_changing_the_lab_after_verification_revokes_the_evidence(self) -> None:
        deploy_policy.record_verification(self.lab, "V04")
        (self.lab / "Dockerfile").write_text("FROM other\n", encoding="utf-8")
        self.assertEqual(self.policy()[0], 2)

    def test_dependencies_added_under_src_revoke_the_evidence(self) -> None:
        (self.lab / "src").mkdir()
        deploy_policy.record_verification(self.lab, "V04")
        (self.lab / "src" / "node_modules").mkdir()
        (self.lab / "src" / "node_modules" / "extra.js").write_text("x", encoding="utf-8")
        self.assertEqual(self.policy()[0], 2)

    def test_evidence_written_after_verification_does_not_revoke_it(self) -> None:
        deploy_policy.record_verification(self.lab, "V04")
        for rel in ("artifacts/evidence/verify.json", "artifacts/deployment-record.json",
                    "artifacts/deployment-proof.txt", "oracle/__pycache__/oracle.pyc"):
            path = self.lab / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("x", encoding="utf-8")
        self.assertEqual(self.policy()[0], 0)

    def test_run_lab_tunnel_refuses_unverified_reuse_of_images_and_slots(self) -> None:
        deploy_policy.record_verification(self.lab, "V04")
        for extra in (["--no-build"], ["--slots", "a=b"]):
            res = subprocess.run(
                ["bash", str(SCRIPTS / "run-lab.sh"), str(self.lab), "--tunnel", *AUTH_ARGS, *extra],
                capture_output=True, text=True,
            )
            self.assertNotEqual(res.returncode, 0)
            self.assertIn(extra[0], res.stderr)


class DeployAppTests(_Lab):
    def test_internet_mode_is_disabled(self) -> None:
        deploy_policy.record_verification(self.lab, "V04")
        err = io.StringIO()
        with mock.patch.object(deploy_app.subprocess, "Popen") as popen, \
                contextlib.redirect_stderr(err), self.assertRaises(SystemExit) as raised:
            deploy_app.main([
                "--mode", "internet_lab", "--local-url", "http://127.0.0.1:9",
                "--challenge-id", "CH-1", "--challenge-version", "1.0.0", "--run-id", "R1",
                "--record", str(self.tmp / "r.json"), "--evidence", str(self.tmp / "e.txt"),
                "--class", "V04", "--lab", str(self.lab), *AUTH_ARGS,
            ])
        self.assertEqual(raised.exception.code, 2)
        self.assertIn("run-lab.sh", err.getvalue())
        popen.assert_not_called()


class TeardownTests(_Lab):
    def _active(self) -> Path:
        deploy_policy.write_active_record(
            self.lab, public_url="https://x.trycloudflare.com", local_url="http://127.0.0.1:1",
            owner="o", authorization_ref="r", ttl_seconds=600, access_gate="none_short_ttl",
        )
        return self.lab / "artifacts" / "deployment-record.json"

    def _finalize(self, *, stopped: bool, curl: tuple[int, str]) -> dict:
        record = self._active()
        result = subprocess.CompletedProcess([], curl[0], curl[1], "")
        with mock.patch.object(deploy_policy.subprocess, "run", return_value=result), \
                mock.patch.object(deploy_policy.time, "sleep"):
            deploy_policy.finalize_record(self.lab, "stopped", tunnel_stopped=stopped)
        return json.loads(record.read_text(encoding="utf-8"))

    def test_teardown_is_verified_when_the_url_stops_serving(self) -> None:
        for curl in ((0, "530"), (6, "000")):
            record = self._finalize(stopped=True, curl=curl)
            self.assertEqual((record["status"], record["teardown_verified"]), ("stopped", True), curl)

    def test_teardown_is_not_claimed_without_proof(self) -> None:
        for stopped, curl in ((True, (0, "200")), (False, (0, "530")), (True, (28, "000"))):
            record = self._finalize(stopped=stopped, curl=curl)
            self.assertEqual((record["status"], record["teardown_verified"]), ("failed", False), (stopped, curl))


def _user_facing() -> list[Path]:
    paths = []
    for pattern in ("*.md", "*.sh", "scripts/*.py", "scripts/*.sh", "scripts/*.md",
                    "references/*.md", "templates/*", "assets/**/*.md", "examples/**/*.md",
                    "dist/*.md"):
        paths.extend(p for p in ROOT.glob(pattern) if p.is_file() and "node_modules" not in p.parts)
    return sorted(set(paths) - {ROOT / "CHANGELOG.md"})


def _commands(text: str) -> list[str]:
    return re.sub(r"\\\n\s*", " ", text).splitlines()


def _documented_commands(path: Path) -> list[str]:
    """Lines an operator would copy: fenced blocks in Markdown, any line elsewhere."""
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".md":
        text = "\n".join(re.findall(r"^[ \t]*```[^\n]*\n(.*?)^[ \t]*```", text, re.M | re.S))
    return _commands(text)


class DocumentationTests(unittest.TestCase):
    def test_no_raw_cloudflared_tunnel_command(self) -> None:
        hits = [str(p.relative_to(ROOT)) for p in _user_facing()
                if "cloudflared tunnel --" in p.read_text(encoding="utf-8")
                and p.name not in {"run-lab.sh", "deploy_app.py"}]
        self.assertEqual(hits, [])
        run_lab = (SCRIPTS / "run-lab.sh").read_text(encoding="utf-8")
        self.assertNotRegex(run_lab, r"echo .*cloudflared tunnel")

    def test_documented_tunnel_commands_carry_every_required_flag(self) -> None:
        required = ("--owner", "--authorization-ref", "--ttl-seconds", "--access-gate none_short_ttl")
        bad = []
        for path in _user_facing():
            if path.suffix == ".py":  # error messages that name the flag, not commands
                continue
            for line in _documented_commands(path):
                if re.search(r"run-lab\.sh\S*\s+.*--tunnel", line) and not all(f in line for f in required):
                    bad.append(f"{path.relative_to(ROOT)}: {line.strip()}")
        self.assertEqual(bad, [])

    def test_no_document_runs_deploy_app_in_internet_mode(self) -> None:
        hits = [str(p.relative_to(ROOT)) for p in _user_facing()
                if any("--mode internet_lab" in line for line in _commands(p.read_text(encoding="utf-8")))]
        self.assertEqual(hits, [])

    def test_disposable_vm_is_stated_in_quick_starts_and_the_wizard(self) -> None:
        for name, marker in (("README.md", "disposable VM"), ("README.vi.md", "máy ảo dùng một lần")):
            head = (ROOT / name).read_text(encoding="utf-8")[:2000]
            self.assertIn(marker, head, name)
        res = subprocess.run(
            [sys.executable, str(SCRIPTS / "factory_setup.py"), "--provider", "custom",
             "--command", "true", "--help"], capture_output=True, text=True)
        self.assertIn("disposable VM", res.stdout)
        import factory_setup

        out = io.StringIO()
        with mock.patch.object(factory_setup, "write_agent_env"), contextlib.redirect_stdout(out):
            factory_setup.main(["--provider", "custom", "--command", "true", "--no-login"])
        self.assertIn("disposable VM", out.getvalue())


if __name__ == "__main__":
    unittest.main()
