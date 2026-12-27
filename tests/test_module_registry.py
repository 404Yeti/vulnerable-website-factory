"""Module registry contracts. Generation of the nine applications stays unchanged."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import module_registry  # noqa: E402
import new_lab  # noqa: E402

REGISTRY = ROOT / "assets" / "modules" / "registry.json"
NINE = (
    "northgate",
    "harbourline",
    "marrow",
    "lumen",
    "keel",
    "folio",
    "meridian",
    "aster",
    "helix",
)


def _registry() -> dict:
    return json.loads(REGISTRY.read_text(encoding="utf-8"))


class ModuleRegistryTests(unittest.TestCase):
    def test_shipped_registry_matches_the_schema_and_describes_nine_apps(self) -> None:
        schema = json.loads((ROOT / "schemas" / "module-registry.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["properties"]["version"]["const"], 1)
        registry = module_registry.load_registry(REGISTRY)
        for key in schema["required"]:
            self.assertIn(key, registry)
        self.assertEqual(module_registry.schema_errors(registry), [])
        errors = module_registry.validate_registry(registry)
        self.assertEqual(errors, [])
        shared = {
            "listing": "assets/chassis/lib/query.js",
            "chart": "assets/chassis/lib/chart.js",
            "lifecycle": "assets/chassis/lib/lifecycle.js",
            "scheduling": "assets/chassis/lib/schedule.js",
            "documents": "assets/chassis/lib/documents.js",
            "catalog": "assets/chassis/lib/catalog.js",
            "pricing": "assets/chassis/lib/pricing.js",
            "inventory": "assets/chassis/lib/inventory.js",
            "cart": "assets/chassis/lib/cart.js",
            "checkout": "assets/chassis/lib/checkout.js",
            "activity": "assets/chassis/lib/activity.js",
            "notifications": "assets/chassis/lib/notifications.js",
        }
        by_id = {module["id"]: module for module in registry["modules"]}
        for module_id, implementation in shared.items():
            self.assertEqual(by_id[module_id]["implementation"], implementation)
            self.assertTrue((ROOT / implementation).is_file(), implementation)

    def test_schema_and_runtime_validator_both_reject_an_extra_field(self) -> None:
        registry = module_registry.load_registry(REGISTRY)
        registry["unexpected"] = True
        schema_problems = module_registry.schema_errors(registry)
        runtime_problems = module_registry.validate_registry(registry)
        self.assertTrue(schema_problems, schema_problems)
        self.assertTrue(any("invalid configuration" in error for error in runtime_problems), runtime_problems)

    def test_schema_rejects_a_table_scope_outside_the_declared_set(self) -> None:
        registry = module_registry.load_registry(REGISTRY)
        registry["modules"][0]["tables"] = [{"name": "orgs", "scope": "global"}]
        self.assertTrue(module_registry.schema_errors(registry))
        errors = module_registry.validate_registry(registry)
        self.assertTrue(any("undeclared data scope" in error or "invalid configuration" in error for error in errors), errors)
        ids = [app["id"] for app in registry["applications"]]
        self.assertEqual(ids, list(NINE))
        for app in registry["applications"]:
            self.assertEqual(module_registry.validate_application(registry, app), [])

    def test_missing_dependency_is_rejected(self) -> None:
        registry = module_registry.load_registry(REGISTRY)
        app = {
            "id": "broken-checkout",
            "modules": ["auth", "checkout"],
            "config": {},
        }
        errors = module_registry.validate_application(registry, app)
        self.assertTrue(any("missing dependency" in error for error in errors), errors)

    def test_conflicting_routes_are_rejected(self) -> None:
        registry = module_registry.load_registry(REGISTRY)
        registry["modules"].append({
            "id": "activity-report",
            "version": "1",
            "requires": ["auth"],
            "config": {},
            "tables": [{"name": "activity", "scope": "workspace"}],
            "routes": [{"method": "GET", "path": "/reports", "owner": "activity-report"}],
            "views": [],
            "tests": ["fixture"],
        })
        app = {
            "id": "broken-routes",
            "modules": ["auth", "chart", "reports", "activity-report"],
            "config": {},
        }
        errors = module_registry.validate_application(registry, app)
        self.assertTrue(any("conflicting route" in error for error in errors), errors)

    def test_invalid_configuration_is_rejected(self) -> None:
        registry = module_registry.load_registry(REGISTRY)
        app = {
            "id": "broken-config",
            "modules": ["auth", "listing"],
            "config": {"listing": {"page_size": "eight"}},
        }
        errors = module_registry.validate_application(registry, app)
        self.assertTrue(any("invalid configuration" in error for error in errors), errors)

    def test_undeclared_data_scope_is_rejected(self) -> None:
        registry = _registry()
        registry["modules"][0]["tables"] = [{"name": "orgs"}]
        errors = module_registry.validate_registry(registry)
        self.assertTrue(any("undeclared data scope" in error for error in errors), errors)

    def test_nine_generated_apps_still_match_the_registry_descriptions(self) -> None:
        registry = module_registry.load_registry(REGISTRY)
        by_id = {app["id"]: app for app in registry["applications"]}
        for app_id in NINE:
            described = by_id[app_id]
            with self.subTest(app=app_id), tempfile.TemporaryDirectory() as tmp:
                lab = Path(tmp) / f"{app_id}-v04-easy"
                new_lab.generate(
                    lab,
                    "V04",
                    described["industry"],
                    "easy",
                    variant=described["variant"],
                )
                spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
                self.assertEqual(spec["family"], described["family"])
                self.assertEqual(spec["variant"], described["variant"])
                self.assertEqual(spec["product"], described["product"])
                self.assertEqual(spec["fidelity"]["home"], described["home"])
                self.assertEqual(spec["branding"]["layout"], described["layout"])
                source = (lab / "src" / "app.js").read_text(encoding="utf-8")
                page_size = described["config"]["listing"]["page_size"]
                self.assertIn(f"const PAGE = {page_size};", source)
                for route in described["routes"]:
                    self.assertIn(route, source)


if __name__ == "__main__":
    unittest.main()
