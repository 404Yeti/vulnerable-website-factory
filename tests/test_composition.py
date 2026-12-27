"""Composition specifications are checked against the module registry before a lab is written."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import compose_app  # noqa: E402
import new_lab  # noqa: E402

SPEC = ROOT / "assets" / "applications" / "reed-workshop" / "spec.json"
ENGINE = ROOT / "scripts" / "compose_app.py"
RUNTIME = ROOT / "assets" / "compose" / "runtime.js"


class CompositionSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.spec = json.loads(SPEC.read_text(encoding="utf-8"))
        self.registry = compose_app.load_registry()

    def test_reed_workshop_spec_matches_the_registry(self) -> None:
        self.assertEqual(compose_app.validate_spec(self.spec, self.registry), [])

    def test_unknown_module_is_rejected(self) -> None:
        self.spec["modules"].append("teleport")
        errors = compose_app.validate_spec(self.spec, self.registry)
        self.assertTrue(any("unsupported module" in error for error in errors), errors)

    def test_missing_dependency_is_rejected(self) -> None:
        self.spec["modules"] = [module for module in self.spec["modules"] if module != "cart"]
        errors = compose_app.validate_spec(self.spec, self.registry)
        self.assertTrue(any("missing dependency" in error for error in errors), errors)

    def test_conflicting_routes_are_rejected(self) -> None:
        self.spec["routes"].append(dict(self.spec["routes"][0]))
        errors = compose_app.validate_spec(self.spec, self.registry)
        self.assertTrue(any("conflicting route" in error for error in errors), errors)

    def test_invalid_configuration_is_rejected(self) -> None:
        self.spec["config"]["pricing"]["mode"] = "auction"
        errors = compose_app.validate_spec(self.spec, self.registry)
        self.assertTrue(any("invalid configuration" in error for error in errors), errors)

    def test_engine_and_runtime_do_not_name_the_reference_application(self) -> None:
        engine = ENGINE.read_text(encoding="utf-8")
        runtime = RUNTIME.read_text(encoding="utf-8")
        self.assertNotIn("Reed", engine)
        self.assertNotIn("reed-workshop", engine)
        self.assertNotIn("Reed", runtime)
        self.assertNotIn("reed-workshop", runtime)

    def test_composed_lab_keeps_business_rules_in_shared_modules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "reed-workshop"
            compose_app.compose(SPEC, lab)
            app = (lab / "src" / "app.js").read_text(encoding="utf-8")
            runtime = (lab / "src" / "compose-runtime.js").read_text(encoding="utf-8")
            spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
            self.assertEqual(spec["generation"], "composed")
            self.assertEqual(spec["product"], "Reed Workshop")
            self.assertIn("compose-runtime", app)
            self.assertIn("checkout.place", runtime)
            self.assertIn("schedule.slotTaken", runtime)
            self.assertIn("lifecycle.canTransition", runtime)
            self.assertIn("documents.documentText", runtime)
            self.assertTrue((lab / "src" / "views" / "dashboard.ejs").is_file())
            self.assertTrue((lab / "public" / "styles.css").is_file())
            self.assertTrue((lab / "Dockerfile").is_file())

    def test_factory_generation_stays_on_the_nine_overlay_applications(self) -> None:
        factory = (ROOT / "scripts" / "factory_web.py").read_text(encoding="utf-8")
        generator = (ROOT / "scripts" / "new_lab.py").read_text(encoding="utf-8")
        self.assertNotIn("compose_app", factory)
        self.assertNotIn("compose_app", generator)
        self.assertNotIn("reed-workshop", factory)
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "lumen-v04-easy"
            new_lab.generate(lab, "V04", "ecommerce", "easy")
            spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
            self.assertEqual(spec["variant"], "lumen")
            self.assertNotEqual(spec.get("generation"), "composed")


if __name__ == "__main__":
    unittest.main()
