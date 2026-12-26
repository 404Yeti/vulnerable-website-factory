"""Application planning produces registry-checked specifications before composition."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import compose_app  # noqa: E402
import plan_app  # noqa: E402

FACTORY_WEB = ROOT / "scripts" / "factory_web.py"
NEW_LAB = ROOT / "scripts" / "new_lab.py"


def shop_spec() -> dict:
    return {
        "id": "northline-bikes",
        "purpose": "Sell bicycle parts and keep each rider's orders private.",
        "identity": {
            "product": "Northline Bikes",
            "tagline": "Parts, stock and rider orders",
            "cookie": "northline.sid",
            "home": "/dashboard",
        },
        "branding": {"theme": "commerce", "layout": "counter", "mark": "N"},
        "modules": [
            "auth", "listing", "chart", "settings", "catalog", "pricing", "inventory",
            "cart", "checkout", "orders", "activity", "notifications", "reports",
        ],
        "config": {
            "listing": {"page_size": 4},
            "catalog": {"pricing_mode": "variant", "stock_mode": "product"},
            "pricing": {"mode": "variant"},
            "inventory": {"mode": "product"},
        },
        "workflow": {"copy": {"report_title": "Rider spend"}},
        "routes": [
            {"method": "GET", "path": "/dashboard", "owner": "auth"},
            {"method": "GET", "path": "/catalog", "owner": "catalog"},
            {"method": "GET", "path": "/catalog/:slug", "owner": "catalog"},
            {"method": "GET", "path": "/inventory", "owner": "inventory"},
            {"method": "GET", "path": "/cart", "owner": "cart"},
            {"method": "POST", "path": "/cart", "owner": "cart"},
            {"method": "POST", "path": "/cart/:id/remove", "owner": "cart"},
            {"method": "GET", "path": "/checkout", "owner": "checkout"},
            {"method": "POST", "path": "/checkout", "owner": "checkout"},
            {"method": "GET", "path": "/orders", "owner": "orders"},
            {"method": "GET", "path": "/orders/:id", "owner": "orders"},
            {"method": "GET", "path": "/activity", "owner": "activity"},
            {"method": "GET", "path": "/notifications", "owner": "notifications"},
            {"method": "POST", "path": "/notifications/read", "owner": "notifications"},
            {"method": "GET", "path": "/reports", "owner": "reports"},
            {"method": "GET", "path": "/settings", "owner": "settings"},
            {"method": "POST", "path": "/settings", "owner": "settings"},
        ],
        "navigation": [
            {"href": "/dashboard", "label": "Home"},
            {"href": "/catalog", "label": "Parts"},
            {"href": "/cart", "label": "Cart"},
            {"href": "/orders", "label": "Orders"},
            {"href": "/reports", "label": "Spend"},
            {"href": "/settings", "label": "Account"},
        ],
        "dataset_requirements": ["categories", "products"],
        "acceptance": ["A rider can place a simulated parts order", "Another account cannot read that order"],
        "dataset": {
            "categories": [
                {"slug": "drivetrain", "name": "Drivetrain", "blurb": "Chains and cassettes."},
                {"slug": "brakes", "name": "Brakes", "blurb": "Pads and rotors."},
                {"slug": "wheels", "name": "Wheels", "blurb": "Rims and tires."},
            ],
            "products": [
                {"category": "drivetrain", "slug": "chain-11", "name": "Eleven speed chain", "summary": "Road chain for an eleven speed cassette.", "description": "A nickel chain sized for the shop road group.", "price_cents": 2400, "stock": 3, "image": "/mark.svg"},
                {"category": "drivetrain", "slug": "cassette-11", "name": "Eleven speed cassette", "summary": "Road cassette with a wide climbing range.", "description": "A steel cassette for the same eleven speed group.", "price_cents": 6800, "stock": 2, "image": "/mark.svg"},
                {"category": "brakes", "slug": "pad-road", "name": "Road brake pad", "summary": "Replacement pad for a road caliper.", "description": "A resin pad pair for dry road descents.", "price_cents": 1800, "stock": 8, "image": "/mark.svg"},
                {"category": "brakes", "slug": "rotor-160", "name": "One sixty rotor", "summary": "Six bolt rotor for a road disc.", "description": "A steel rotor sized for the shop disc frames.", "price_cents": 3200, "stock": 4, "image": "/mark.svg"},
                {"category": "wheels", "slug": "tire-28", "name": "Twenty eight tire", "summary": "Clincher tire for a daily road wheel.", "description": "A puncture resistant tire for mixed city roads.", "price_cents": 4100, "stock": 6, "image": "/mark.svg"},
                {"category": "wheels", "slug": "tube-28", "name": "Road inner tube", "summary": "Spare tube for a twenty eight tire.", "description": "A butyl tube with a removable valve core.", "price_cents": 900, "stock": 10, "image": "/mark.svg"},
            ],
        },
    }


def studio_spec() -> dict:
    spec = shop_spec()
    spec.update({
        "id": "quiet-rooms",
        "purpose": "Reserve practice rooms and keep member papers on the account.",
        "identity": {
            "product": "Quiet Rooms",
            "tagline": "Practice rooms and member papers",
            "cookie": "quiet.sid",
            "home": "/dashboard",
        },
        "branding": {"theme": "saas", "layout": "folio", "mark": "Q"},
        "modules": [
            "auth", "chart", "settings", "scheduling", "lifecycle", "documents",
            "activity", "notifications", "reports",
        ],
        "config": {},
        "workflow": {"copy": {"report_title": "Room sessions"}},
        "routes": [
            {"method": "GET", "path": "/dashboard", "owner": "auth"},
            {"method": "GET", "path": "/reservations", "owner": "scheduling"},
            {"method": "POST", "path": "/reservations", "owner": "scheduling"},
            {"method": "POST", "path": "/reservations/:id/cancel", "owner": "scheduling"},
            {"method": "GET", "path": "/documents", "owner": "documents"},
            {"method": "GET", "path": "/documents/:id", "owner": "documents"},
            {"method": "GET", "path": "/documents/:id/download", "owner": "documents"},
            {"method": "GET", "path": "/activity", "owner": "activity"},
            {"method": "GET", "path": "/notifications", "owner": "notifications"},
            {"method": "POST", "path": "/notifications/read", "owner": "notifications"},
            {"method": "GET", "path": "/reports", "owner": "reports"},
            {"method": "GET", "path": "/settings", "owner": "settings"},
            {"method": "POST", "path": "/settings", "owner": "settings"},
        ],
        "navigation": [
            {"href": "/dashboard", "label": "Home"},
            {"href": "/reservations", "label": "Rooms"},
            {"href": "/documents", "label": "Papers"},
            {"href": "/settings", "label": "Profile"},
        ],
        "dataset_requirements": ["resources", "slots", "documents"],
        "acceptance": ["A reserved room stays closed", "A member paper stays on its account"],
        "dataset": {
            "resources": [{"name": "East room", "kind": "studio", "location": "Lane"}],
            "slots": [{"resource": "East room", "starts_at": "2026-07-02 10:00", "ends_at": "2026-07-02 12:00"}],
            "documents": [{
                "title": "Room rules",
                "reference": "QR-RULES",
                "issued_at": "2026-06-01 09:00",
                "body": "Leave the room as you found it.",
            }],
        },
    })
    return spec


def write_agent(directory: Path, body: str) -> str:
    script = directory / "agent.py"
    script.write_text(textwrap.dedent(body), encoding="utf-8")
    return f"{sys.executable} {script} {{workdir}}"


class PlanningContextTests(unittest.TestCase):
    def test_context_lists_composable_modules_and_known_limits(self) -> None:
        context = plan_app.planner_context(compose_app.load_registry())
        composable = {item["id"] for item in context["composable_modules"]}
        self.assertIn("catalog", composable)
        self.assertIn("scheduling", composable)
        self.assertNotIn("billing", composable)
        self.assertNotIn("transfers", composable)
        unavailable = {item["id"] for item in context["unavailable_modules"]}
        self.assertIn("billing", unavailable)
        self.assertIn("civic", context["themes"])
        self.assertEqual(set(context["lifecycle_machines"]), {"job", "rental"})
        self.assertTrue(any("billing" in limit for limit in context["limitations"]))

    def test_factory_interface_calls_the_planner_only_for_composed_mode(self) -> None:
        factory = FACTORY_WEB.read_text(encoding="utf-8")
        self.assertIn('mode == "composed"', factory)
        self.assertNotIn("plan_app", NEW_LAB.read_text(encoding="utf-8"))
        self.assertNotIn("compose_app", NEW_LAB.read_text(encoding="utf-8"))


class PlanningValidationTests(unittest.TestCase):
    def setUp(self) -> None:
        self.registry = compose_app.load_registry()

    def test_shop_and_studio_specs_are_accepted(self) -> None:
        self.assertEqual(plan_app.validate_plan(shop_spec(), self.registry), [])
        self.assertEqual(plan_app.validate_plan(studio_spec(), compose_app.load_registry()), [])
        self.assertNotIn("catalog", studio_spec()["modules"])
        self.assertNotIn("cart", studio_spec()["modules"])

    def test_unsupported_module_is_rejected(self) -> None:
        spec = shop_spec()
        spec["modules"].append("billing")
        errors = plan_app.validate_plan(spec, self.registry)
        self.assertTrue(any("unsupported" in error for error in errors), errors)

    def test_invalid_configuration_is_rejected(self) -> None:
        spec = shop_spec()
        spec["config"]["pricing"]["mode"] = "auction"
        errors = plan_app.validate_plan(spec, self.registry)
        self.assertTrue(any("invalid configuration" in error for error in errors), errors)

    def test_conflicting_routes_are_rejected(self) -> None:
        spec = shop_spec()
        spec["routes"].append(dict(spec["routes"][0]))
        errors = plan_app.validate_plan(spec, self.registry)
        self.assertTrue(any("conflicting route" in error for error in errors), errors)

    def test_missing_dependency_is_rejected(self) -> None:
        spec = shop_spec()
        spec["modules"] = [module for module in spec["modules"] if module != "listing"]
        errors = plan_app.validate_plan(spec, self.registry)
        self.assertTrue(any("missing dependency" in error for error in errors), errors)

    def test_missing_catalog_dataset_is_rejected(self) -> None:
        spec = shop_spec()
        spec["dataset"] = {}
        errors = plan_app.validate_plan(spec, self.registry)
        self.assertTrue(any("dataset" in error for error in errors), errors)

    def test_navigation_to_an_unlisted_route_is_rejected(self) -> None:
        spec = shop_spec()
        spec["navigation"].append({"href": "/billing", "label": "Bills"})
        errors = plan_app.validate_plan(spec, self.registry)
        self.assertTrue(any("navigation" in error for error in errors), errors)

    def test_expand_drops_an_unsupported_lifecycle_machine(self) -> None:
        spec = shop_spec()
        spec["workflow"] = {"lifecycle_machine": "checkout"}
        expanded = plan_app.expand_spec(spec)
        self.assertNotEqual((expanded.get("workflow") or {}).get("lifecycle_machine"), "checkout")
        self.assertEqual(plan_app.validate_plan(expanded, self.registry), [])
        self.assertTrue(any(
            "lifecycle machine" in error
            for error in plan_app.validate_plan(spec, self.registry)
        ))

    def test_existing_composition_specs_still_validate(self) -> None:
        reed = json.loads((ROOT / "assets/applications/reed-workshop/spec.json").read_text(encoding="utf-8"))
        self.assertEqual(compose_app.validate_spec(reed, self.registry), [])


class PlanningLoopTests(unittest.TestCase):
    def test_claude_stream_json_result_is_read_as_the_plan(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json
                print(json.dumps({{"type": "system", "subtype": "init"}}))
                print(json.dumps({{"type": "assistant", "message": {{"content": [{{"type": "text", "text": "Planning the shop."}}]}}}}))
                print(json.dumps({{"type": "result", "subtype": "success", "result": json.dumps({json.dumps(payload)})}}))
            """)
            result = plan_app.plan(
                "A bicycle parts counter with orders and no room booking.",
                root / "out",
                agent_cmd=command,
                corrections=0,
            )
            self.assertEqual(result["status"], "planned", result)
            self.assertFalse((root / "out" / "planning" / "plan.json").exists())

    def test_planner_writes_a_valid_spec_and_presentation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            result = plan_app.plan(
                "A bicycle parts counter with orders and no room booking.",
                root / "out",
                agent_cmd=command,
            )
            self.assertEqual(result["status"], "planned")
            spec = json.loads((root / "out" / "spec.json").read_text(encoding="utf-8"))
            self.assertEqual(spec["identity"]["product"], "Northline Bikes")
            presentation = Path(spec["presentation"])
            if not presentation.is_absolute():
                presentation = ROOT / presentation
            self.assertTrue((presentation / "views" / "catalog.ejs").is_file())
            self.assertTrue((presentation / "public" / "styles.css").is_file())
            self.assertEqual(spec["branding"]["family"], "ecommerce")
            self.assertEqual(spec["branding"]["variant"], "lumen")
            catalog = (presentation / "views" / "catalog.ejs").read_text(encoding="utf-8")
            landing = (presentation / "views" / "landing.ejs").read_text(encoding="utf-8")
            self.assertIn("shop-card", catalog)
            self.assertIn("shop-featured", landing)
            self.assertTrue((presentation / "public" / "media" / "lumen-banner.svg").is_file())
            self.assertTrue((presentation / "public" / "media" / "wordmark.svg").is_file())
            self.assertNotIn("Lumen Atelier", (presentation / "public" / "media" / "wordmark.svg").read_text(encoding="utf-8"))
            image = spec["dataset"]["products"][0]["image"]
            self.assertTrue(image.startswith("/media/"))
            self.assertNotEqual(image, "/mark.svg")
            self.assertTrue((presentation / "public" / image.lstrip("/")).is_file())
            matched = plan_app.apply_reference({
                **shop_spec(),
                "dataset": {
                    **shop_spec()["dataset"],
                    "products": [{
                        **shop_spec()["dataset"]["products"][0],
                        "name": "Ash serving board",
                        "slug": "ash-board",
                        "image": "/mark.svg",
                    }, *shop_spec()["dataset"]["products"][1:]],
                },
            })
            self.assertEqual(matched["dataset"]["products"][0]["image"], "/media/lumen-ash-serving-board.svg")
            self.assertEqual(compose_app.validate_spec(spec, compose_app.load_registry()), [])

    def test_thin_commerce_catalog_fails_presentation_acceptance(self) -> None:
        spec = shop_spec()
        spec["dataset"]["categories"] = spec["dataset"]["categories"][:1]
        spec["dataset"]["products"] = spec["dataset"]["products"][:1]
        errors = plan_app.presentation_errors(spec)
        self.assertTrue(any("3 categories" in item for item in errors))
        self.assertTrue(any("6 products" in item for item in errors))
        rich = plan_app.apply_reference(shop_spec())
        self.assertEqual(plan_app.presentation_errors(rich), [])
        self.assertEqual(plan_app.presentation_errors(studio_spec()), [])
        self.assertEqual(plan_app.family_presentation_errors(studio_spec()), [])
        health = studio_spec()
        health["branding"]["theme"] = "health"
        health = plan_app.apply_reference(health)
        self.assertTrue(any("2 resources" in item for item in plan_app.family_presentation_errors(health)))
        health["dataset"]["resources"].append({"name": "West room", "kind": "studio", "location": "Court"})
        health["dataset"]["documents"].append({
            "title": "Visit notes",
            "reference": "QR-NOTES",
            "issued_at": "2026-06-02 09:00",
            "body": "Bring the appointment card.",
        })
        self.assertEqual(plan_app.family_presentation_errors(health), [])

    def test_reference_selection_follows_the_closest_family(self) -> None:
        shop = shop_spec()
        self.assertEqual(plan_app.select_reference(shop), {"family": "ecommerce", "variant": "lumen"})
        shop["config"]["pricing"]["mode"] = "tier"
        shop["config"]["catalog"]["pricing_mode"] = "tier"
        self.assertEqual(plan_app.select_reference(shop)["variant"], "keel")
        studio = studio_spec()
        studio["branding"]["theme"] = "health"
        self.assertEqual(plan_app.select_reference(studio), {"family": "healthcare", "variant": "meridian"})

    def test_unsupported_requirement_is_recorded_without_inventing_a_module(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = {
                "status": "unsupported",
                "limitations": ["Membership billing is not a composed module."],
                "spec": None,
            }
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            result = plan_app.plan(
                "Charge members a monthly fee and renew the subscription.",
                root / "out",
                agent_cmd=command,
            )
            self.assertEqual(result["status"], "unsupported")
            self.assertTrue(any("billing" in item.lower() for item in result["limitations"]))
            self.assertFalse((root / "out" / "spec.json").exists())

    def test_planned_answer_for_an_unsupported_requirement_stays_unsupported(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            result = plan_app.plan(
                "Lantern Desk charges members a monthly fee and renews each subscription.",
                root / "out",
                agent_cmd=command,
                corrections=0,
            )
            self.assertEqual(result["status"], "unsupported")
            self.assertTrue(result["limitations"])
            self.assertFalse((root / "out" / "spec.json").exists())

    def test_invalid_plan_is_corrected_once(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad = shop_spec()
            bad["modules"].append("billing")
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                marker = work / "attempt.txt"
                attempt = int(marker.read_text(encoding="utf-8")) if marker.exists() else 0
                marker.write_text(str(attempt + 1), encoding="utf-8")
                if attempt == 0:
                    payload = {{"status": "planned", "limitations": [], "spec": {json.dumps(bad)}}}
                else:
                    prompt = (work / "prompt.txt").read_text(encoding="utf-8")
                    assert "billing" in prompt
                    payload = {{"status": "planned", "limitations": [], "spec": {json.dumps(shop_spec())}}}
                (work / "plan.json").write_text(json.dumps(payload), encoding="utf-8")
            """)
            result = plan_app.plan("Sell bicycle parts.", root / "out", agent_cmd=command, corrections=1)
            self.assertEqual(result["status"], "planned")
            self.assertEqual(result["attempts"], 2)

    def test_correction_stops_after_the_bound(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            bad = shop_spec()
            bad["config"]["pricing"]["mode"] = "auction"
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                marker = work / "attempt.txt"
                attempt = int(marker.read_text(encoding="utf-8")) if marker.exists() else 0
                marker.write_text(str(attempt + 1), encoding="utf-8")
                payload = {{"status": "planned", "limitations": [], "spec": {json.dumps(bad)}}}
                (work / "plan.json").write_text(json.dumps(payload), encoding="utf-8")
            """)
            result = plan_app.plan("Sell bicycle parts.", root / "out", agent_cmd=command, corrections=1)
            self.assertEqual(result["status"], "rejected")
            self.assertEqual(result["attempts"], 2)
            self.assertTrue(result["errors"])

    def test_compact_plan_receives_routes_from_selected_modules(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            compact = shop_spec()
            compact.pop("routes")
            compact.pop("navigation")
            compact.pop("dataset_requirements")
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps({"status": "planned", "spec": compact}))}, encoding="utf-8")
            """)
            result = plan_app.plan(
                "Sell bicycle parts. There is no room booking.",
                root / "out",
                agent_cmd=command,
            )
            self.assertEqual(result["status"], "planned", result)
            spec = json.loads((root / "out" / "spec.json").read_text(encoding="utf-8"))
            paths = {route["path"] for route in spec["routes"]}
            self.assertIn("/catalog", paths)
            self.assertNotIn("/reservations", paths)
            self.assertIn("products", spec["dataset_requirements"])

    def test_selected_modules_receive_registry_dependencies(self) -> None:
        spec = shop_spec()
        spec["modules"] = [module for module in spec["modules"] if module not in {"listing", "pricing", "catalog", "inventory"}]
        completed = plan_app.expand_spec(spec)
        self.assertIn("catalog", completed["modules"])
        self.assertIn("inventory", completed["modules"])
        self.assertIn("pricing", completed["modules"])
        self.assertEqual(plan_app.validate_plan(completed, compose_app.load_registry()), [])

    def test_excluded_reservations_are_rejected(self) -> None:
        spec = shop_spec()
        spec["modules"].extend(["scheduling", "lifecycle"])
        errors = plan_app.requirement_errors("Sell parts. There is no room booking.", spec)
        self.assertTrue(any("reservations" in error for error in errors), errors)

    def test_omitted_commerce_list_is_rejected(self) -> None:
        spec = shop_spec()
        errors = plan_app.requirement_errors(
            "Quiet Rooms lets members reserve practice rooms. The portal has no catalog, cart, checkout or orders.",
            spec,
        )
        self.assertTrue(any("catalog" in error for error in errors), errors)
        self.assertTrue(any("cart" in error for error in errors), errors)

    def test_reservation_requirement_needs_scheduling(self) -> None:
        errors = plan_app.requirement_errors(
            "Quiet Rooms lets members reserve practice rooms and read house papers.",
            shop_spec(),
        )
        self.assertTrue(any("reservations" in error for error in errors), errors)
        self.assertTrue(any("documents" in error for error in errors), errors)

    def test_rental_requirement_needs_the_rental_machine(self) -> None:
        spec = shop_spec()
        spec["modules"].extend(["scheduling", "lifecycle"])
        spec["workflow"] = {"lifecycle_machine": "job"}
        errors = plan_app.requirement_errors(
            "Cedar Yard rents equipment and opens a rental that moves from requested to returned.",
            spec,
        )
        self.assertTrue(any("rental" in error for error in errors), errors)

    def test_tier_requirement_rejects_variant_pricing(self) -> None:
        errors = plan_app.requirement_errors(
            "Customers browse fleet stock with quantity price tiers.",
            shop_spec(),
        )
        self.assertTrue(any("tier" in error for error in errors), errors)

    def test_undeclared_config_keys_are_dropped_before_validation(self) -> None:
        spec = shop_spec()
        spec["config"]["cart"] = {"mode": "product"}
        self.assertTrue(any("cart.mode" in error for error in plan_app.validate_plan(spec, compose_app.load_registry())))
        completed = plan_app.expand_spec(spec)
        self.assertNotIn("cart", completed["config"])
        self.assertEqual(plan_app.validate_plan(completed, compose_app.load_registry()), [])

    def test_route_owned_by_the_wrong_module_is_replaced(self) -> None:
        spec = studio_spec()
        spec["routes"] = [
            route if route["path"] != "/settings" else {"method": "GET", "path": "/settings", "owner": "scheduling"}
            for route in spec["routes"]
        ]
        completed = plan_app.expand_spec(spec)
        owners = {(route["method"], route["path"]): route["owner"] for route in completed["routes"]}
        self.assertEqual(owners[("GET", "/settings")], "settings")
        self.assertEqual(plan_app.validate_plan(completed, compose_app.load_registry()), [])

    def test_scheduling_dependency_does_not_open_job_routes(self) -> None:
        spec = studio_spec()
        spec["modules"] = [module for module in spec["modules"] if module != "lifecycle"]
        spec["routes"] = [route for route in spec["routes"] if not str(route["path"]).startswith("/jobs")]
        completed = plan_app.expand_spec(spec)
        paths = {route["path"] for route in completed["routes"]}
        self.assertIn("lifecycle", completed["modules"])
        self.assertIn("/reservations", paths)
        self.assertNotIn("/jobs", paths)
        self.assertNotIn("/rentals", paths)
        kept = plan_app.expand_spec(studio_spec())
        kept_paths = {route["path"] for route in kept["routes"]}
        self.assertNotIn("/jobs", kept_paths)

    def test_billing_requirement_cannot_be_planned_as_a_shop(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            result = plan_app.plan(
                "Lantern Desk charges members a monthly fee and renews each subscription.",
                root / "out",
                agent_cmd=command,
                corrections=0,
            )
            self.assertEqual(result["status"], "unsupported")
            self.assertTrue(any("unsupported" in item for item in result["limitations"]), result)
            self.assertFalse((root / "out" / "spec.json").exists())

    def test_unknown_slot_resource_is_rejected(self) -> None:
        spec = studio_spec()
        spec["dataset"]["slots"][0]["resource"] = "Missing room"
        errors = plan_app.validate_plan(spec, compose_app.load_registry())
        self.assertTrue(any("resource" in error for error in errors), errors)

    def test_bare_specification_is_accepted_as_planned(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(shop_spec()))}, encoding="utf-8")
            """)
            result = plan_app.plan("Sell bicycle parts.", root / "out", agent_cmd=command)
            self.assertEqual(result["status"], "planned")

    def test_cli_plans_from_a_requirement_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            requirement = root / "requirement.txt"
            requirement.write_text("Sell bicycle parts and keep rider orders private.\n", encoding="utf-8")
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            completed = subprocess.run(
                [
                    sys.executable, str(ROOT / "scripts" / "plan_app.py"),
                    "--requirement-file", str(requirement),
                    "--out", str(root / "out"),
                    "--agent-cmd", command,
                ],
                cwd=ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
            self.assertEqual(completed.returncode, 0, completed.stderr)
            self.assertIn("planned", completed.stdout)


if __name__ == "__main__":
    unittest.main()
