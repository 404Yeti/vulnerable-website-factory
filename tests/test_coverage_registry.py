"""Runtime coverage starts empty on a new install and stays on the local machine."""

from __future__ import annotations

import json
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

import build_challenge as bc  # noqa: E402
import factory_web as fw  # noqa: E402
import select_challenge as sc  # noqa: E402


def _write_registry(path: Path, labs: list[dict]) -> None:
    path.write_text(
        json.dumps({"$comment": "test", "version": "1.0.0", "labs": labs}, indent=2) + "\n",
        encoding="utf-8",
    )


class RuntimeRegistryTests(unittest.TestCase):
    def test_missing_registry_is_initialized_empty(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            data = sc.ensure_registry(path)
            self.assertEqual(data["version"], "1.0.0")
            self.assertEqual(data["labs"], [])
            self.assertTrue(path.is_file())
            again = json.loads(path.read_text(encoding="utf-8"))
            self.assertEqual(again["labs"], [])

    def test_existing_registry_is_not_overwritten(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            _write_registry(path, [{
                "id": "education-v05-easy",
                "class": "V05",
                "also_classes": [],
                "industry": "education",
                "difficulty": "easy",
                "shape": "single",
                "status": "built",
            }])
            before = path.read_text(encoding="utf-8")
            data = sc.ensure_registry(path)
            self.assertEqual(path.read_text(encoding="utf-8"), before)
            self.assertEqual(data["labs"][0]["id"], "education-v05-easy")

    def test_fresh_coverage_counts_are_zero(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            with mock.patch.object(fw, "REGISTRY", path):
                coverage = fw.coverage_payload()
            self.assertEqual(coverage["total_labs"], 0)
            self.assertEqual(coverage["total_cells"], 400)
            self.assertEqual(coverage["multi_class_labs"], 0)
            self.assertEqual(set(coverage["per_class"]), {f"V{i:02d}" for i in range(1, 11)})
            self.assertTrue(all(count == 0 for count in coverage["per_class"].values()))

    def test_multi_class_lab_counts_once_in_the_total_and_in_each_class(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            _write_registry(path, [{
                "id": "procurement-v04-hard",
                "class": "V04",
                "also_classes": ["V08"],
                "industry": "procurement",
                "difficulty": "hard",
                "shape": "chain",
                "status": "built",
            }])
            with mock.patch.object(fw, "REGISTRY", path):
                coverage = fw.coverage_payload()
            self.assertEqual(coverage["total_labs"], 1)
            self.assertEqual(coverage["multi_class_labs"], 1)
            self.assertEqual(coverage["per_class"]["V04"], 1)
            self.assertEqual(coverage["per_class"]["V08"], 1)
            self.assertEqual(coverage["per_class"]["V01"], 0)

    def test_successful_register_updates_coverage_and_duplicate_does_not(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            sc.ensure_registry(path)
            self.assertTrue(bc.register(path, "education-v05-easy", "V05", "education", "easy"))
            self.assertFalse(bc.register(path, "education-v05-easy", "V05", "education", "easy"))
            with mock.patch.object(fw, "REGISTRY", path):
                coverage = fw.coverage_payload()
            self.assertEqual(coverage["total_labs"], 1)
            self.assertEqual(coverage["per_class"]["V05"], 1)
            self.assertEqual(len(json.loads(path.read_text(encoding="utf-8"))["labs"]), 1)

    def test_failed_verify_only_build_leaves_registry_unchanged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            lab = root / "education-v05-easy"
            lab.mkdir()
            registry = root / "registry.json"
            sc.ensure_registry(registry)
            before = registry.read_text(encoding="utf-8")
            with mock.patch.object(bc, "verify", return_value=(False, "FAIL")):
                rc = bc.main([
                    "--verify-only", str(lab),
                    "--registry", str(registry),
                    "--class", "V05",
                    "--industry", "education",
                    "--difficulty", "easy",
                    "--register",
                ])
            self.assertNotEqual(rc, 0)
            self.assertEqual(registry.read_text(encoding="utf-8"), before)

    def test_restart_reads_the_same_local_registry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "registry.json"
            sc.ensure_registry(path)
            bc.register(path, "banking-v01-easy", "V01", "banking", "easy")
            with mock.patch.object(fw, "REGISTRY", path):
                first = fw.coverage_payload()
                second = fw.coverage_payload()
            self.assertEqual(first["total_labs"], 1)
            self.assertEqual(second, first)

    def test_reference_metadata_is_separate_from_runtime_coverage(self) -> None:
        reference = json.loads((ROOT / "coverage" / "reference-labs.json").read_text(encoding="utf-8"))
        self.assertEqual(reference["version"], "1.0.0")
        ids = {item["id"] for item in reference["labs"]}
        self.assertIn("ledgerly-idor", ids)
        self.assertIn("keystone-larkspur-chain", ids)
        self.assertIn("keystone-larkspur-file-chain", ids)
        for item in reference["labs"]:
            self.assertTrue((ROOT / item["path"]).exists(), item["path"])
        ignored = subprocess.run(
            ["git", "check-ignore", "-q", "coverage/registry.json"],
            cwd=ROOT,
            check=False,
        )
        self.assertEqual(ignored.returncode, 0)
        tracked = subprocess.run(
            ["git", "ls-files", "--error-unmatch", "coverage/registry.json"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
        )
        self.assertNotEqual(tracked.returncode, 0)

    def test_reset_clears_coverage_and_keeps_generated_files(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            registry = root / "registry.json"
            runs = root / "runs"
            runs.mkdir()
            lab = runs / "education-v05-easy"
            lab.mkdir()
            (lab / "README.md").write_text("keep\n", encoding="utf-8")
            _write_registry(registry, [{
                "id": "education-v05-easy",
                "class": "V05",
                "industry": "education",
                "difficulty": "easy",
                "status": "built",
            }])
            refused = subprocess.run(
                [sys.executable, str(SCRIPTS / "reset_coverage.py"), "--registry", str(registry)],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertNotEqual(refused.returncode, 0)
            self.assertEqual(len(json.loads(registry.read_text(encoding="utf-8"))["labs"]), 1)
            reset = subprocess.run(
                [
                    sys.executable, str(SCRIPTS / "reset_coverage.py"),
                    "--registry", str(registry), "--yes",
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(reset.returncode, 0, reset.stderr)
            self.assertEqual(json.loads(registry.read_text(encoding="utf-8"))["labs"], [])
            self.assertTrue((lab / "README.md").is_file())

    def test_coverage_summary_distinguishes_multi_class_labs(self) -> None:
        html = fw.render_page()
        self.assertIn("registered labs", html)
        self.assertIn("multi-class", html)
        self.assertNotIn("innerHTML", html)


if __name__ == "__main__":
    unittest.main()
