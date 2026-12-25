"""Tests for the local control-panel helpers (scripts/factory_web.py)."""

from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import factory_web as fw  # noqa: E402


class PayloadTest(unittest.TestCase):
    def test_options_has_all_axes(self) -> None:
        o = fw.options_payload()
        self.assertEqual(len(o["industries"]), 10)
        self.assertEqual(len(o["classes"]), 10)
        self.assertEqual(len(o["difficulties"]), 4)

    def test_plan_returns_selection_and_prompt(self) -> None:
        p = fw.plan_payload(difficulty="easy")
        sel = p["selection"]
        self.assertEqual(sel["difficulty"], "easy")
        self.assertIn(sel["class"], {c["id"] for c in fw._taxonomy()["classes"]})
        self.assertGreater(len(p["prompt"]), 100)

    def test_coverage_totals(self) -> None:
        c = fw.coverage_payload()
        self.assertEqual(c["total_cells"], 10 * 10 * 4)
        self.assertEqual(c["total_labs"], len(c["labs"]))
        self.assertEqual(set(c["per_class"]), {f"V0{i}" if i < 10 else "V10" for i in range(1, 11)})


class JobSnapshotTest(unittest.TestCase):
    def test_fresh_job_snapshot_fields(self) -> None:
        job = fw.Job(["true"])  # not started: no subprocess, no network
        snap = job.snapshot(0)
        self.assertEqual(snap["status"], "running")
        self.assertIsNone(snap["url"])
        self.assertFalse(snap["ready"])
        self.assertFalse(snap["probe_done"])
        self.assertEqual(snap["lines"], [])


class TokenTest(unittest.TestCase):
    def test_no_token_configured_is_open(self) -> None:
        self.assertTrue(fw.check_token(None))
        self.assertTrue(fw.check_token(""))

    def test_token_required_and_matched(self) -> None:
        self.assertFalse(fw.check_token("s3cret"))
        self.assertFalse(fw.check_token("s3cret", header="wrong"))
        self.assertTrue(fw.check_token("s3cret", header="s3cret"))
        self.assertTrue(fw.check_token("s3cret", query="s3cret"))
        self.assertTrue(fw.check_token("s3cret", cookie_header="a=1; ftoken=s3cret; b=2"))

    def test_token_from_cookie_mismatch(self) -> None:
        self.assertFalse(fw.check_token("s3cret", cookie_header="ftoken=nope"))


class BuildCmdTest(unittest.TestCase):
    def setUp(self) -> None:
        self._saved = os.environ.pop("FACTORY_AGENT_CMD", None)

    def tearDown(self) -> None:
        if self._saved is not None:
            os.environ["FACTORY_AGENT_CMD"] = self._saved
        else:
            os.environ.pop("FACTORY_AGENT_CMD", None)

    def test_dry_run_has_no_agent_or_deploy(self) -> None:
        cmd = fw.build_cmd({"difficulty": "easy", "dry_run": True})
        self.assertIn("--difficulty", cmd)
        self.assertNotIn("--agent-cmd", cmd)
        self.assertNotIn("--deploy", cmd)

    def test_real_build_without_agent_raises(self) -> None:
        with self.assertRaises(ValueError):
            fw.build_cmd({"difficulty": "easy"})

    def test_real_build_with_agent(self) -> None:
        os.environ["FACTORY_AGENT_CMD"] = "my-agent --file {prompt_file}"
        cmd = fw.build_cmd({"industry": "banking", "deploy": True, "protocol": "http2"})
        self.assertIn("--agent-cmd", cmd)
        self.assertIn("my-agent --file {prompt_file}", cmd)
        self.assertIn("--industry", cmd)
        self.assertIn("banking", cmd)
        self.assertIn("--register", cmd)
        self.assertIn("--deploy", cmd)
        self.assertIn("--protocol", cmd)
        self.assertIn("http2", cmd)

    def test_no_deploy_and_no_register(self) -> None:
        os.environ["FACTORY_AGENT_CMD"] = "my-agent"
        cmd = fw.build_cmd({"difficulty": "easy", "deploy": False, "register": False})
        self.assertNotIn("--deploy", cmd)
        self.assertNotIn("--register", cmd)


if __name__ == "__main__":
    unittest.main()
