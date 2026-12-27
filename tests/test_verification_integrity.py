"""Static checks alone never mark a build verified, registered or deployed."""

from __future__ import annotations

import contextlib
import io
import json
import os
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import build_challenge as bc  # noqa: E402
import deploy_policy  # noqa: E402
import factory_web as fw  # noqa: E402

COMPOSE_AGENT = (
    "mkdir -p {lab_dir} && printf 'services: {}\\n' > {lab_dir}/compose.yaml && : > {lab_dir}/Dockerfile"
)
STANDALONE_AGENT = (
    "mkdir -p {lab_dir} && cp -r "
    + shlex.quote(str(ROOT / "examples" / "ledgerly-idor"))
    + "/. {lab_dir}"
)


class _Base(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.workdir = self.tmp / "runs"
        self.registry = self.tmp / "registry.json"
        self.registry.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
        env = mock.patch.dict(os.environ, {"FACTORY_VERIFIED_DIR": str(self.tmp / "verified")})
        env.start()
        self.addCleanup(env.stop)

    def run_bc(self, *args: str) -> tuple[int, str]:
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            rc = bc.main(["--workdir", str(self.workdir), "--registry", str(self.registry), *args])
        return rc, out.getvalue()

    def labs(self) -> list[dict]:
        return json.loads(self.registry.read_text(encoding="utf-8"))["labs"]

    def assert_unverified(self, rc: int, out: str, lab: Path, deploy: mock.Mock) -> None:
        self.assertEqual(rc, 3, out)
        self.assertIn("UNVERIFIED", out)
        self.assertNotIn("verify: PASS", out)
        self.assertEqual(self.labs(), [])
        deploy.assert_not_called()
        record = json.loads((lab / "artifacts" / "verification.json").read_text(encoding="utf-8"))
        self.assertEqual(record["status"], "unverified")
        self.assertIsNone(deploy_policy.verified_class(lab))


class UnverifiedBuildTests(_Base):
    def test_expert_compose_build_is_not_registered_or_deployed(self) -> None:
        with mock.patch.object(bc, "deploy") as deploy:
            rc, out = self.run_bc(
                "--class", "V04", "--industry", "insurance", "--difficulty", "expert",
                "--agent-cmd", COMPOSE_AGENT, "--register", "--deploy",
            )
        self.assert_unverified(rc, out, self.workdir / "insurance-v04-expert", deploy)

    def test_non_chassis_build_is_not_registered_or_deployed(self) -> None:
        with mock.patch.object(bc, "deploy") as deploy:
            rc, out = self.run_bc(
                "--class", "V04", "--industry", "insurance", "--difficulty", "easy", "--no-chassis",
                "--agent-cmd", STANDALONE_AGENT, "--register", "--deploy",
            )
        self.assert_unverified(rc, out, self.workdir / "insurance-v04-easy", deploy)

    def test_verify_only_compose_lab_is_not_registered_or_deployed(self) -> None:
        lab = self.tmp / "composelab"
        lab.mkdir()
        (lab / "compose.yaml").write_text("services: {}\n", encoding="utf-8")
        (lab / "Dockerfile").write_text("", encoding="utf-8")
        with mock.patch.object(bc, "deploy") as deploy:
            rc, out = self.run_bc(
                "--verify-only", str(lab), "--class", "V04", "--industry", "insurance",
                "--difficulty", "expert", "--register", "--deploy",
            )
        self.assert_unverified(rc, out, lab, deploy)

    def test_unverifiable_build_never_asks_the_agent_to_register(self) -> None:
        with mock.patch.object(bc, "deploy"):
            self.run_bc(
                "--class", "V04", "--industry", "insurance", "--difficulty", "expert",
                "--agent-cmd", COMPOSE_AGENT,
            )
        prompt = (self.workdir / "BUILD_PROMPT.txt").read_text(encoding="utf-8")
        self.assertNotIn("add a row", prompt)


class VerifiedFastPathTests(_Base):
    def test_verified_chassis_build_registers_deploys_and_records_the_factory_class(self) -> None:
        with (
            mock.patch.object(bc, "docker_available", return_value=True),
            mock.patch.object(bc, "_environment_setup", return_value={
                "setup_seconds": 0.0, "validation_python": sys.executable,
                "playwright_ready": True, "cache": {"chassis_hit": True},
            }),
            mock.patch.object(bc, "verify", return_value=(True, "PASS")),
            mock.patch.object(bc, "deploy", return_value=0) as deploy,
        ):
            rc, out = self.run_bc(
                "--class", "V04", "--industry", "insurance", "--difficulty", "easy",
                "--agent-cmd", "true", "--register", "--deploy",
            )
        self.assertEqual(rc, 0, out)
        self.assertEqual([lab["status"] for lab in self.labs()], ["built"])
        deploy.assert_called_once()
        self.assertEqual(deploy_policy.verified_class(self.workdir / "insurance-v04-easy"), "V04")


class AutoSelectionTests(_Base):
    def _two_labs(self) -> None:
        # After these two builds the unfiltered selector picks an expert cell.
        labs = [
            {"id": "a", "class": "V05", "also_classes": [], "industry": "education",
             "difficulty": "hard", "shape": "single", "status": "built"},
            {"id": "b", "class": "V06", "also_classes": [], "industry": "insurance",
             "difficulty": "medium", "shape": "single", "status": "built"},
        ]
        taxonomy = bc.sc._load(bc.DEFAULT_TAXONOMY)
        self.assertEqual(bc.sc.select(taxonomy, {"labs": labs})["difficulty"], "expert")
        self.registry.write_text(json.dumps({"labs": labs}) + "\n", encoding="utf-8")

    def test_auto_build_skips_unverifiable_expert_cells(self) -> None:
        self._two_labs()
        rc, out = self.run_bc("--dry-run")
        self.assertEqual(rc, 0, out)
        self.assertNotIn("/ expert", out)

    def test_console_preview_matches_the_auto_build(self) -> None:
        self._two_labs()
        with mock.patch.object(fw, "REGISTRY", self.registry):
            selection = fw.plan_payload()["selection"]
        self.assertNotEqual(selection["difficulty"], "expert")

    def test_explicit_expert_is_still_available(self) -> None:
        rc, out = self.run_bc("--difficulty", "expert", "--dry-run")
        self.assertEqual(rc, 0, out)
        self.assertIn("/ expert", out)


class ConsoleStatusTests(unittest.TestCase):
    def test_exit_code_three_is_reported_as_unverified(self) -> None:
        job = fw.Job([sys.executable, "-c", "raise SystemExit(3)"])
        job._run()
        self.assertEqual(job.snapshot(0)["status"], "unverified")


if __name__ == "__main__":
    unittest.main()
