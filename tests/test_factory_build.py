"""Tests for the one-button wrapper (scripts/factory-build.sh)."""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "factory-build.sh"


def run(args, env_extra=None):
    env = dict(os.environ)
    env.pop("FACTORY_AGENT_CMD", None)
    if env_extra:
        env.update(env_extra)
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env)


class FactoryBuildTest(unittest.TestCase):
    def test_dry_run_writes_prompt(self) -> None:
        with TemporaryDirectory() as d:
            wd = Path(d) / "runs"
            res = run(["--dry-run", "--difficulty", "easy", "--workdir", str(wd)])
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertIn("selected:", res.stdout)
            self.assertTrue((wd / "BUILD_PROMPT.txt").is_file())

    def test_missing_agent_cmd_errors(self) -> None:
        with TemporaryDirectory() as d:
            res = run(["--workdir", str(Path(d) / "runs"), "--difficulty", "easy"])
            self.assertNotEqual(res.returncode, 0)
            self.assertIn("FACTORY_AGENT_CMD", res.stderr)

    def test_unknown_option_errors(self) -> None:
        res = run(["--bogus"])
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("unknown option", res.stderr)

    def test_agent_cmd_runs_then_verify_gates(self) -> None:
        # The "agent" just makes an empty lab dir; the verify gate must then fail (not pass),
        # proving the pipeline runs the build and enforces check_lab before register/deploy.
        with TemporaryDirectory() as d:
            wd = Path(d) / "runs"
            res = run(
                ["--difficulty", "easy", "--workdir", str(wd), "--no-register", "--no-deploy"],
                env_extra={"FACTORY_AGENT_CMD": "mkdir -p {workdir}/{slug}"},
            )
            self.assertIn("build   :", res.stdout)
            self.assertIn("verify: FAIL", res.stdout)
            self.assertEqual(res.returncode, 1)


if __name__ == "__main__":
    unittest.main()
