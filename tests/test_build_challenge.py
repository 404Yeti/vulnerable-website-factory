"""Tests for the end-to-end build orchestrator (select -> prompt -> verify -> register -> deploy)."""

from __future__ import annotations

import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import build_challenge as bc  # noqa: E402

REGISTRY = json.loads((ROOT / "coverage" / "registry.json").read_text(encoding="utf-8"))


class RegisterTest(unittest.TestCase):
    def _tmp_registry(self, tmp: Path) -> Path:
        path = tmp / "registry.json"
        path.write_text(json.dumps({"labs": list(REGISTRY["labs"])}, indent=2) + "\n", encoding="utf-8")
        return path

    def test_register_appends_row(self) -> None:
        with TemporaryDirectory() as d:
            reg = self._tmp_registry(Path(d))
            before = len(json.loads(reg.read_text())["labs"])
            added = bc.register(reg, "education-v05", "V05", "education", "easy")
            self.assertTrue(added)
            labs = json.loads(reg.read_text())["labs"]
            self.assertEqual(len(labs), before + 1)
            row = labs[-1]
            self.assertEqual(row["id"], "education-v05")
            self.assertEqual(row["class"], "V05")
            self.assertEqual(row["industry"], "education")
            self.assertEqual(row["difficulty"], "easy")

    def test_register_is_idempotent(self) -> None:
        with TemporaryDirectory() as d:
            reg = self._tmp_registry(Path(d))
            self.assertTrue(bc.register(reg, "education-v05", "V05", "education", "easy"))
            self.assertFalse(bc.register(reg, "education-v05", "V05", "education", "easy"))


class FindLabDirTest(unittest.TestCase):
    def test_prefers_named_subfolder(self) -> None:
        with TemporaryDirectory() as d:
            wd = Path(d)
            (wd / "education-v05").mkdir()
            self.assertEqual(bc._find_lab_dir(wd, "education-v05"), wd / "education-v05")

    def test_falls_back_to_workdir_with_dockerfile(self) -> None:
        with TemporaryDirectory() as d:
            wd = Path(d)
            (wd / "Dockerfile").write_text("FROM scratch\n")
            self.assertEqual(bc._find_lab_dir(wd, "education-v05"), wd)


class PlanModeTest(unittest.TestCase):
    def test_plan_mode_writes_prompt_and_exits_zero(self) -> None:
        with TemporaryDirectory() as d:
            wd = Path(d) / "runs"
            buf = io.StringIO()
            with redirect_stdout(buf):
                rc = bc.main(["--workdir", str(wd), "--difficulty", "easy"])
            self.assertEqual(rc, 0)
            self.assertTrue((wd / "BUILD_PROMPT.txt").is_file())
            self.assertIn("selected:", buf.getvalue())
            self.assertIn("--verify-only", buf.getvalue())

    def test_unknown_filter_exits_two(self) -> None:
        with TemporaryDirectory() as d:
            rc = bc.main(["--workdir", str(Path(d) / "runs"), "--class", "V99"])
            self.assertEqual(rc, 2)


class VerifyOnlyTest(unittest.TestCase):
    def test_missing_dir_exits_two(self) -> None:
        rc = bc.main(["--verify-only", "/tmp/does-not-exist-xyz"])
        self.assertEqual(rc, 2)

    def test_register_requires_cell_fields(self) -> None:
        original = bc.verify
        bc.verify = lambda lab_dir: (True, "ok")
        try:
            with TemporaryDirectory() as d:
                rc = bc.main(["--verify-only", d, "--register"])
                self.assertEqual(rc, 2)  # missing --class/--industry/--difficulty
        finally:
            bc.verify = original

    def test_verify_pass_then_register(self) -> None:
        original = bc.verify
        bc.verify = lambda lab_dir: (True, "ok")
        try:
            with TemporaryDirectory() as d:
                lab = Path(d) / "education-v05"
                lab.mkdir()
                reg = Path(d) / "registry.json"
                reg.write_text(json.dumps({"labs": []}, indent=2) + "\n", encoding="utf-8")
                rc = bc.main(["--verify-only", str(lab), "--registry", str(reg),
                              "--class", "V05", "--industry", "education", "--difficulty", "easy",
                              "--register"])
                self.assertEqual(rc, 0)
                labs = json.loads(reg.read_text())["labs"]
                self.assertEqual(labs[-1]["id"], "education-v05")
        finally:
            bc.verify = original


if __name__ == "__main__":
    unittest.main()
