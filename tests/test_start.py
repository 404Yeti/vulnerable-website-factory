"""Tests for the one-script bootstrap (start.sh)."""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "start.sh"


def run(args):
    env = dict(os.environ)
    env.pop("FACTORY_AGENT_CMD", None)
    return subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env)


class StartScriptTest(unittest.TestCase):
    def test_help_exits_zero(self) -> None:
        res = run(["--help"])
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("One script", res.stdout)

    def test_unknown_option_errors(self) -> None:
        res = run(["--bogus"])
        self.assertNotEqual(res.returncode, 0)
        self.assertIn("unknown option", res.stderr)

    def test_preflight_only_completes(self) -> None:
        # No build, no wizard, no console: just the tool preflight, which must succeed with python3.
        res = run(["--no-build", "--skip-setup", "--no-console"])
        self.assertEqual(res.returncode, 0, res.stderr)
        self.assertIn("python3", res.stdout)
        self.assertIn("Setup complete", res.stdout)


if __name__ == "__main__":
    unittest.main()
