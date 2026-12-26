"""Two specifications compose through the same engine, and optional modules can be omitted."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import compose_app  # noqa: E402

ATLAS = ROOT / "assets" / "applications" / "atlas-equipment" / "spec.json"
HAVEN = ROOT / "assets" / "applications" / "haven-studios" / "spec.json"
REED = ROOT / "assets" / "applications" / "reed-workshop" / "spec.json"
ENGINE = ROOT / "scripts" / "compose_app.py"
RUNTIME = ROOT / "assets" / "compose" / "runtime.js"
COMMERCE = {"catalog", "pricing", "inventory", "cart", "checkout", "orders"}


class GeneralizabilityTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = compose_app.load_registry()
        self.atlas = json.loads(ATLAS.read_text(encoding="utf-8"))
        self.haven = json.loads(HAVEN.read_text(encoding="utf-8"))

    def test_both_specifications_match_the_registry(self) -> None:
        self.assertEqual(compose_app.validate_spec(self.atlas, self.registry), [])
        self.assertEqual(compose_app.validate_spec(self.haven, self.registry), [])

    def test_haven_omits_commerce_modules(self) -> None:
        selected = set(self.haven["modules"])
        self.assertTrue(COMMERCE.isdisjoint(selected), selected)
        self.assertIn("scheduling", selected)
        self.assertIn("documents", selected)
        self.assertIn("settings", selected)

    def test_atlas_uses_a_distinct_pricing_workflow(self) -> None:
        reed = json.loads(REED.read_text(encoding="utf-8"))
        self.assertEqual(self.atlas["config"]["pricing"]["mode"], "tier")
        self.assertEqual(reed["config"]["pricing"]["mode"], "variant")
        self.assertEqual(self.atlas["workflow"]["lifecycle_machine"], "rental")

    def test_unsupported_membership_module_is_rejected(self) -> None:
        self.haven["modules"].append("membership")
        errors = compose_app.validate_spec(self.haven, self.registry)
        self.assertTrue(any("unsupported module: membership" in error for error in errors), errors)

    def test_haven_scheduling_still_requires_lifecycle(self) -> None:
        self.haven["modules"] = [module for module in self.haven["modules"] if module != "lifecycle"]
        errors = compose_app.validate_spec(self.haven, self.registry)
        self.assertTrue(any("missing dependency" in error for error in errors), errors)

    def test_unknown_lifecycle_machine_is_rejected(self) -> None:
        self.atlas["workflow"]["lifecycle_machine"] = "auction"
        errors = compose_app.validate_spec(self.atlas, self.registry)
        self.assertTrue(any("invalid configuration" in error for error in errors), errors)

    def test_engine_and_runtime_do_not_name_the_composed_applications(self) -> None:
        engine = ENGINE.read_text(encoding="utf-8")
        runtime = RUNTIME.read_text(encoding="utf-8")
        for needle in ("Atlas", "atlas-equipment", "Haven", "haven-studios", "Reed", "reed-workshop"):
            self.assertNotIn(needle, engine)
            self.assertNotIn(needle, runtime)

    def test_composed_labs_follow_their_own_specifications(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            atlas = Path(tmp) / "atlas"
            haven = Path(tmp) / "haven"
            compose_app.compose(ATLAS, atlas)
            compose_app.compose(HAVEN, haven)
            atlas_spec = json.loads((atlas / "src" / "composition.json").read_text(encoding="utf-8"))
            haven_spec = json.loads((haven / "src" / "composition.json").read_text(encoding="utf-8"))
            self.assertIn("catalog", atlas_spec["modules"])
            self.assertNotIn("catalog", haven_spec["modules"])
            self.assertTrue((atlas / "src" / "views" / "rentals.ejs").is_file())
            self.assertTrue((haven / "src" / "views" / "documents.ejs").is_file())
            self.assertFalse((haven / "src" / "views" / "cart.ejs").exists())
            self.assertFalse((haven / "src" / "views" / "catalog.ejs").exists())
            self.assertFalse((haven / "src" / "views" / "jobs.ejs").exists())
            runtime = (haven / "src" / "compose-runtime.js").read_text(encoding="utf-8")
            self.assertIn("schedule.slotTaken", runtime)
            self.assertIn("documents.documentText", runtime)
            self.assertNotIn("checkout.place", runtime.split("if (serves")[0])


if __name__ == "__main__":
    unittest.main()
