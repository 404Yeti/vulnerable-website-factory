"""Generation modes stay explicit, and a failed composed run does not register or deploy."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
TESTS = ROOT / "tests"
for path in (SCRIPTS, TESTS):
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))

import build_challenge as bc  # noqa: E402
import compose_app  # noqa: E402
import factory_setup as fs  # noqa: E402
import factory_web as fw  # noqa: E402
import plan_app  # noqa: E402
from test_planning import shop_spec, studio_spec, write_agent  # noqa: E402


def _registry(directory: Path) -> Path:
    path = directory / "registry.json"
    path.write_text(json.dumps({"labs": []}) + "\n", encoding="utf-8")
    return path


class StandardModeTests(unittest.TestCase):
    def test_default_dry_run_stays_on_the_standard_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            rc = bc.main(["--workdir", str(workdir), "--difficulty", "easy", "--dry-run"])
            self.assertEqual(rc, 0)
            prompt = (workdir / "BUILD_PROMPT.txt").read_text(encoding="utf-8")
            self.assertNotIn("composed application", prompt.lower())
            self.assertFalse((workdir / "generation.json").exists())

    def test_standard_mode_rejects_a_variant_or_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            rc = bc.main([
                "--workdir", str(workdir), "--difficulty", "easy", "--dry-run",
                "--variant", "harbourline",
            ])
            self.assertEqual(rc, 2)
            rc = bc.main([
                "--workdir", str(workdir), "--difficulty", "easy", "--dry-run",
                "--mode", "standard", "--requirement", "Sell bicycle parts.",
            ])
            self.assertEqual(rc, 2)

    def test_banking_default_remains_northgate(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = _registry(Path(tmp))
            rc = bc.main([
                "--workdir", str(workdir), "--registry", str(registry),
                "--industry", "banking", "--class", "V01", "--difficulty", "easy",
            ])
            self.assertEqual(rc, 0)
            specs = list(workdir.glob("*/artifacts/app-spec.json"))
            self.assertEqual(len(specs), 1)
            spec = json.loads(specs[0].read_text(encoding="utf-8"))
            self.assertEqual(spec.get("variant"), "northgate")


class VariantModeTests(unittest.TestCase):
    def test_variant_mode_requires_an_explicit_variant(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = bc.main([
                "--workdir", str(Path(tmp) / "runs"), "--mode", "variant",
                "--industry", "banking", "--class", "V01", "--difficulty", "easy", "--dry-run",
            ])
            self.assertEqual(rc, 2)

    def test_variant_mode_selects_the_named_application(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            workdir = Path(tmp) / "runs"
            registry = _registry(Path(tmp))
            rc = bc.main([
                "--workdir", str(workdir), "--registry", str(registry),
                "--mode", "variant", "--variant", "harbourline",
                "--industry", "banking", "--class", "V01", "--difficulty", "easy",
            ])
            self.assertEqual(rc, 0)
            specs = list(workdir.glob("*/artifacts/app-spec.json"))
            self.assertEqual(len(specs), 1)
            spec = json.loads(specs[0].read_text(encoding="utf-8"))
            self.assertEqual(spec.get("variant"), "harbourline")
            self.assertEqual(spec.get("product"), "Harbourline")

    def test_variant_must_match_the_selected_industry(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = bc.main([
                "--workdir", str(Path(tmp) / "runs"), "--mode", "variant",
                "--variant", "lumen", "--industry", "banking", "--class", "V01",
                "--difficulty", "easy", "--dry-run",
            ])
            self.assertEqual(rc, 2)


class ComposedModeTests(unittest.TestCase):
    def test_custom_mode_is_an_alias_for_composed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = bc.main([
                "--workdir", str(Path(tmp) / "runs"), "--mode", "custom", "--dry-run",
            ])
            self.assertEqual(rc, 2)
            workdir = Path(tmp) / "custom-runs"
            rc = bc.main([
                "--workdir", str(workdir), "--mode", "custom",
                "--requirement", "Sell bicycle parts.", "--dry-run",
            ])
            self.assertEqual(rc, 0)
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "dry-run")

    def test_composed_mode_requires_a_requirement(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            rc = bc.main([
                "--workdir", str(Path(tmp) / "runs"), "--mode", "composed", "--dry-run",
            ])
            self.assertEqual(rc, 2)

    def test_composed_deploy_waits_for_a_passing_functional_check(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch("composed_generate.compose_lab", return_value=workdir / "lab"), \
                    mock.patch("composed_generate.build_image", return_value=0.2), \
                    mock.patch("composed_generate.functional_check", return_value=(False, "functional gate failed")), \
                    mock.patch("composed_generate.deploy_lab") as deploy:
                rc = bc.main([
                    "--workdir", str(workdir), "--mode", "composed",
                    "--requirement", "Sell bicycle parts and keep rider orders private.",
                    "--agent-cmd", command, "--deploy",
                ])
            self.assertNotEqual(rc, 0)
            deploy.assert_not_called()
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertFalse(record["deployed"])

    def test_unsupported_requirement_does_not_compose_or_register(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            registry = _registry(root)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch.object(compose_app, "compose") as compose:
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--mode", "composed",
                    "--requirement", "Lantern Desk charges members a monthly fee and renews each subscription.",
                    "--agent-cmd", command, "--register",
                ])
            self.assertNotEqual(rc, 0)
            compose.assert_not_called()
            self.assertEqual(json.loads(registry.read_text(encoding="utf-8"))["labs"], [])
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "unsupported")
            self.assertFalse(record["registered"])
            self.assertFalse(record["deployed"])

    def test_invalid_specification_does_not_compose(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            spec = shop_spec()
            spec["config"]["pricing"] = {"mode": "auction"}
            payload = {"status": "planned", "limitations": [], "spec": spec}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch.object(compose_app, "compose") as compose:
                rc = bc.main([
                    "--workdir", str(workdir), "--mode", "composed",
                    "--requirement", "Sell bicycle parts.",
                    "--agent-cmd", command, "--corrections", "0",
                ])
            self.assertNotEqual(rc, 0)
            compose.assert_not_called()
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "rejected")

    def test_planner_timeout_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            command = write_agent(root, """
                import time
                time.sleep(5)
            """)
            with mock.patch.object(compose_app, "compose") as compose:
                rc = bc.main([
                    "--workdir", str(workdir), "--mode", "composed",
                    "--requirement", "Sell bicycle parts.",
                    "--agent-cmd", command, "--plan-timeout", "1", "--corrections", "0",
                ])
            self.assertNotEqual(rc, 0)
            compose.assert_not_called()
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "failed")
            self.assertIn("timed out", record["error"].lower())

    def test_failed_functional_gate_does_not_register_or_deploy(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            registry = _registry(root)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch("composed_generate.compose_lab", return_value=workdir / "lab") as compose, \
                    mock.patch("composed_generate.build_image", return_value=0.2), \
                    mock.patch("composed_generate.functional_check", return_value=(False, "functional gate failed")):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--mode", "composed", "--requirement", "Sell bicycle parts and keep rider orders private.",
                    "--agent-cmd", command, "--register",
                ])
            self.assertNotEqual(rc, 0)
            compose.assert_called_once()
            self.assertEqual(json.loads(registry.read_text(encoding="utf-8"))["labs"], [])
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "failed")
            self.assertFalse(record["registered"])
            self.assertFalse(record["deployed"])

    def test_successful_composed_run_stays_undeployed(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            registry = _registry(root)
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch("composed_generate.compose_lab", return_value=workdir / "lab"), \
                    mock.patch("composed_generate.build_image", return_value=0.2), \
                    mock.patch("composed_generate.functional_check", return_value=(True, "functional gate passed")):
                rc = bc.main([
                    "--workdir", str(workdir), "--registry", str(registry),
                    "--mode", "composed",
                    "--requirement", "Sell bicycle parts and keep rider orders private.",
                    "--agent-cmd", command, "--register",
                ])
            self.assertEqual(rc, 0)
            self.assertEqual(json.loads(registry.read_text(encoding="utf-8"))["labs"], [])
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertEqual(record["status"], "accepted")
            self.assertFalse(record["deployed"])
            self.assertFalse(record["deployment_disabled"])

    def test_successful_composed_run_deploys_with_a_public_tunnel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch("composed_generate.compose_lab", return_value=workdir / "lab"), \
                    mock.patch("composed_generate.build_image", return_value=0.2), \
                    mock.patch("composed_generate.functional_check", return_value=(True, "functional gate passed")), \
                    mock.patch("composed_generate.deploy_lab", return_value=0) as deploy:
                rc = bc.main([
                    "--workdir", str(workdir), "--mode", "composed",
                    "--requirement", "Sell bicycle parts and keep rider orders private.",
                    "--agent-cmd", command, "--deploy", "--protocol", "http2",
                ])
            self.assertEqual(rc, 0)
            deploy.assert_called_once()
            self.assertEqual(deploy.call_args.kwargs["tunnel"], True)
            self.assertEqual(deploy.call_args.kwargs["protocol"], "http2")
            record = json.loads((workdir / "generation.json").read_text(encoding="utf-8"))
            self.assertTrue(record["deployed"])

    def test_local_only_class_deploys_a_composed_lab_without_a_tunnel(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            workdir = root / "runs"
            payload = {"status": "planned", "limitations": [], "spec": shop_spec()}
            command = write_agent(root, f"""
                import json, sys
                from pathlib import Path
                work = Path(sys.argv[1])
                (work / "plan.json").write_text({json.dumps(json.dumps(payload))}, encoding="utf-8")
            """)
            with mock.patch("composed_generate.compose_lab", return_value=workdir / "lab"), \
                    mock.patch("composed_generate.build_image", return_value=0.2), \
                    mock.patch("composed_generate.functional_check", return_value=(True, "functional gate passed")), \
                    mock.patch("composed_generate.deploy_lab", return_value=0) as deploy:
                rc = bc.main([
                    "--workdir", str(workdir), "--mode", "composed",
                    "--requirement", "Sell bicycle parts and keep rider orders private.",
                    "--agent-cmd", command, "--class", "V05", "--deploy",
                ])
            self.assertEqual(rc, 0)
            deploy.assert_called_once()
            self.assertFalse(deploy.call_args.kwargs["tunnel"])


class FactoryModeTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self._saved_env_file = fs.ENV_FILE
        fs.ENV_FILE = Path(self._tmp.name) / ".factory" / "agent.env"
        self._saved = os.environ.pop("FACTORY_AGENT_CMD", None)
        os.environ["FACTORY_AGENT_CMD"] = "my-agent --file {prompt_file}"

    def tearDown(self) -> None:
        fs.ENV_FILE = self._saved_env_file
        self._tmp.cleanup()
        if self._saved is not None:
            os.environ["FACTORY_AGENT_CMD"] = self._saved
        else:
            os.environ.pop("FACTORY_AGENT_CMD", None)

    def test_default_build_command_omits_mode_flags(self) -> None:
        cmd = fw.build_cmd({"difficulty": "easy"})
        self.assertNotIn("--mode", cmd)
        self.assertNotIn("--variant", cmd)
        self.assertNotIn("--requirement", cmd)
        self.assertIn("--deploy", cmd)

    def test_standard_variant_selection_uses_the_variant_command(self) -> None:
        cmd = fw.build_cmd({
            "mode": "standard", "variant": "harbourline", "industry": "banking", "difficulty": "easy",
        })
        self.assertIn("--mode", cmd)
        self.assertIn("variant", cmd)
        self.assertIn("harbourline", cmd)

    def test_custom_mode_keeps_the_composed_command(self) -> None:
        cmd = fw.build_cmd({
            "mode": "custom",
            "requirement": "Sell bicycle parts and keep rider orders private.",
        })
        self.assertIn("--mode", cmd)
        self.assertIn("composed", cmd)
        self.assertNotIn("custom", cmd)
        self.assertIn("--deploy", cmd)

    def test_variant_build_command_is_explicit(self) -> None:
        cmd = fw.build_cmd({
            "mode": "variant", "variant": "harbourline", "industry": "banking", "difficulty": "easy",
        })
        self.assertIn("--mode", cmd)
        self.assertIn("variant", cmd)
        self.assertIn("--variant", cmd)
        self.assertIn("harbourline", cmd)

    def test_composed_build_requires_a_requirement_and_deploys(self) -> None:
        with self.assertRaises(ValueError):
            fw.build_cmd({"mode": "composed"})
        cmd = fw.build_cmd({
            "mode": "composed",
            "requirement": "Sell bicycle parts and keep rider orders private.",
            "deploy": True,
            "protocol": "http2",
        })
        self.assertIn("--mode", cmd)
        self.assertIn("composed", cmd)
        self.assertIn("--requirement", cmd)
        self.assertIn("--deploy", cmd)
        self.assertIn("--protocol", cmd)
        self.assertIn("http2", cmd)
        self.assertNotIn("--register", cmd)
        local = fw.build_cmd({
            "mode": "custom",
            "requirement": "Sell bicycle parts and keep rider orders private.",
            "vuln_class": "V05",
        })
        self.assertIn("--class", local)
        self.assertIn("V05", local)
        self.assertIn("--deploy", local)
        planned = fw.build_cmd({
            "mode": "custom",
            "requirement": "Sell bicycle parts and keep rider orders private.",
            "dry_run": True,
        })
        self.assertIn("--dry-run", planned)
        self.assertIn("--deploy", planned)
        self.assertNotIn("--agent-cmd", planned)

    def test_page_keeps_standard_as_the_default_choice(self) -> None:
        html = fw.render_page()
        self.assertIn('id="mode"', html)
        self.assertIn('value="standard"', html)
        self.assertIn("Standard", html)
        self.assertIn("Custom", html)
        self.assertNotIn("Reference variant", html)
        self.assertNotIn("Lumen Atelier", html)
        self.assertNotIn("Family default", html)
        self.assertNotIn("AI composed", html)
        self.assertIn("Build &amp; deploy", html)
        self.assertNotIn('value="composed"', html)
        self.assertNotIn("innerHTML", html)

    def test_options_list_modes_and_reference_variants(self) -> None:
        options = fw.options_payload()
        self.assertEqual([item["id"] for item in options["modes"]], ["standard", "custom"])
        self.assertEqual(options["variants"], [])
        self.assertTrue(options["composed_deploy"])


class DiversityTests(unittest.TestCase):
    def test_prompt_does_not_paste_example_record_names(self) -> None:
        context = plan_app.planner_context(compose_app.load_registry())
        prompt = plan_app._prompt("Sell bicycle parts and keep rider orders private.", context, [], None)
        self.assertNotIn("Harbor Tools", prompt)
        self.assertNotIn("Bench chisel", prompt)
        self.assertNotIn("Quiet Rooms", prompt)
        self.assertIn("acceptance is a list of strings", prompt)
        self.assertIn("product.category is that slug", prompt)
        self.assertIn("select the orders module", prompt)
        self.assertIn("workflow is an object, not a module", prompt)
        self.assertIn("select settings", prompt)
        self.assertNotIn("Quiet study", prompt)
        self.assertNotIn("Practice room", prompt)
        self.assertIn("VALUE", prompt)
        self.assertLess(len(prompt), 7000)
        corrected = plan_app._prompt(
            "Sell bicycle parts and keep rider orders private.",
            context,
            ["invalid configuration: the requirement needs orders"],
            {"status": "planned"},
        )
        self.assertIn("acceptance is a list of strings", corrected)
        self.assertIn("the requirement needs orders", corrected)

    def test_copied_example_records_are_rejected(self) -> None:
        spec = shop_spec()
        spec["identity"]["product"] = "Harbor Tools"
        spec["dataset"]["products"][0]["name"] = "Bench chisel"
        errors = plan_app.diversity_errors(spec)
        self.assertTrue(errors)

    def test_structural_signature_tracks_workflow_not_only_the_name(self) -> None:
        shop = plan_app.structural_signature(shop_spec())
        renamed = shop_spec()
        renamed["identity"]["product"] = "Another Parts Counter"
        self.assertEqual(shop["modules"], plan_app.structural_signature(renamed)["modules"])
        studio = studio_spec()
        self.assertNotEqual(shop["modules"], plan_app.structural_signature(studio)["modules"])
        self.assertNotEqual(shop["routes"], plan_app.structural_signature(studio)["routes"])


if __name__ == "__main__":
    unittest.main()
