"""Fidelity slice: application spec, design-family registry, and the banking reference lab."""

from __future__ import annotations

import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_lab  # noqa: E402
import new_lab  # noqa: E402

FAMILIES = json.loads((ROOT / "assets" / "chassis" / "families.json").read_text(encoding="utf-8"))
BANKING_PAGES = (
    "/overview", "/accounts", "/payees", "/transfers", "/statements",
    "/activity", "/settings", "/notifications", "/reports",
)


class FamilyRegistryTests(unittest.TestCase):
    def test_six_families_are_declared_and_three_are_implemented(self) -> None:
        ids = [item["id"] for item in FAMILIES["families"]]
        self.assertEqual(ids, ["saas", "banking", "healthcare", "logistics", "ecommerce", "legacy"])
        implemented = [item["id"] for item in FAMILIES["families"] if item["implemented"]]
        self.assertEqual(implemented, ["banking", "healthcare", "ecommerce"])
        banking = next(item for item in FAMILIES["families"] if item["id"] == "banking")
        for key in ("layouts", "nav", "typography", "density", "personality"):
            self.assertGreaterEqual(len(banking[key]), 1, key)
        self.assertTrue((ROOT / "assets" / "chassis" / "kit" / "families" / "banking.css").is_file())

    def test_industry_map_covers_the_taxonomy(self) -> None:
        taxonomy = json.loads((ROOT / "coverage" / "taxonomy.json").read_text(encoding="utf-8"))
        self.assertEqual(set(FAMILIES["industries"]), {item["id"] for item in taxonomy["industries"]})
        self.assertEqual(FAMILIES["industries"]["banking"], "banking")


class BankingSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_banking_lab_writes_a_spec_separate_from_difficulty(self) -> None:
        lab = self.tmp / "northgate-v04-easy"
        new_lab.generate(lab, "V04", "banking", "easy")
        spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
        self.assertEqual(spec["family"], "banking")
        self.assertEqual(spec["industry"], "banking")
        self.assertEqual(spec["challenge"]["class"], "V04")
        self.assertEqual(spec["challenge"]["difficulty"], "easy")
        self.assertNotIn("difficulty", spec["fidelity"])
        self.assertGreaterEqual(len(spec["fidelity"]["pages"]), 8)
        self.assertGreaterEqual(len(spec["fidelity"]["workflows"]), 3)
        self.assertGreaterEqual(spec["fidelity"]["min_records"], 100)
        app = (lab / "src" / "app.js").read_text(encoding="utf-8")
        self.assertIn("family: 'banking'", app)
        for route in BANKING_PAGES:
            self.assertIn(f"'{route}'", app)
        self.assertIn("/dashboard", app)
        report = check_lab.run(lab, "src/slots")
        self.assertEqual(len(report.errors), 2, report.errors)

    def test_other_industries_keep_the_existing_scaffold(self) -> None:
        lab = self.tmp / "routehaul-v04-easy"
        new_lab.generate(lab, "V04", "logistics", "easy")
        self.assertFalse((lab / "artifacts" / "app-spec.json").exists())
        app = (lab / "src" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("family: 'banking'", app)
        self.assertNotIn("family: 'ecommerce'", app)
        self.assertNotIn("family: 'healthcare'", app)
        spec = json.loads((lab / "artifacts" / "lab.json").read_text(encoding="utf-8"))
        self.assertEqual(spec["route"], "/shipments")

    def test_three_banking_variants_differ_in_layout_and_home(self) -> None:
        seen = []
        for variant in ("northgate", "harbourline", "marrow"):
            lab = self.tmp / f"{variant}-v04-easy"
            new_lab.generate(lab, "V04", "banking", "easy", variant=variant)
            spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
            app = (lab / "src" / "app.js").read_text(encoding="utf-8")
            seen.append((spec["branding"]["layout"], spec["branding"]["nav"], spec["fidelity"]["home"]))
            self.assertIn("/reports", spec["fidelity"]["pages"])
            self.assertIn("barChart", app)
            reports = (lab / "src" / "views" / "reports.ejs").read_text(encoding="utf-8")
            self.assertIn("bar-chart", reports)
            self.assertEqual(spec["challenge"]["difficulty"], "easy")
        self.assertEqual(len(set(seen)), 3)
        chart = (ROOT / "assets" / "chassis" / "views" / "partials" / "bar-chart.ejs").read_text(encoding="utf-8")
        self.assertNotIn("style=", chart)
        self.assertNotIn("<script", chart)
        self.assertIn("chart.bars", chart)

    def test_banking_prompt_keeps_the_agent_off_infrastructure(self) -> None:
        lab = self.tmp / "northgate-v04-medium"
        new_lab.generate(lab, "V04", "banking", "medium")
        prompt = new_lab.agent_prompt(lab)
        self.assertIn("already a complete banking product", prompt)
        self.assertIn("Do not edit Dockerfile", prompt)
        self.assertIn("check_fidelity.py", prompt)
        self.assertIn("Do not rerun those gates", prompt)
        self.assertNotIn("Rewrite the landing copy", prompt)


if __name__ == "__main__":
    unittest.main()
