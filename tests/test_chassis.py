"""Tests for the lab chassis: image context, the lab generator and the dynamic verifier.

The Docker end-to-end test builds the chassis and a generated lab, so it runs only with
VWF_DOCKER_TESTS=1 (the CI "chassis" job sets it).
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import chassis  # noqa: E402
import check_lab  # noqa: E402
import new_lab  # noqa: E402
import verify_lab  # noqa: E402

TAXONOMY = json.loads((ROOT / "coverage" / "taxonomy.json").read_text(encoding="utf-8"))
EXPECTED_GAPS = 2  # the vulnerable slot variant and the lab card's <FILL_...> fields


def finish_v04(lab: Path) -> None:
    """Do the agent's part for a generated V04 lab: vulnerable variant, exploit, lab card."""
    table = json.loads((lab / "artifacts" / "lab.json").read_text())["route"].strip("/").replace("-", "_")
    (lab / "src" / "slots" / "record-read.vulnerable.js").write_text(
        "'use strict';\n\nmodule.exports = (db, id) =>\n"
        f"  db.prepare('SELECT * FROM {table} WHERE id = ?').get(id);\n", encoding="utf-8")
    oracle = lab / "oracle" / "oracle.py"
    oracle.write_text(oracle.read_text().replace(
        '    raise NotImplementedError("write the exploit and control checks for this lab")',
        "    player = Client(base_url)\n"
        "    player.register()\n"
        '    status, _, body = player.request("GET", f"{ROUTE}/{RESERVED_ID}")\n'
        '    if expect == "vulnerable":\n'
        '        check("player reads the reserved record", status == 200 and flag in body)\n'
        "    else:\n"
        '        check("reserved record is hidden", status == 404 and not leaks(flag, body))'), encoding="utf-8")
    card = lab / "docs" / "lab-card.md"
    card.write_text(card.read_text().replace("<FILL_INTENDED_SOLUTION>", "Open record 1000 by number.")
                    .replace("<FILL_WHY_THIS_DIFFICULTY>", "One request."), encoding="utf-8")


class ChassisContextTests(unittest.TestCase):
    def test_context_has_runtime_and_kit_but_not_scaffold(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            chassis.stage_context(Path(tmp))
            files = {p.relative_to(tmp).as_posix() for p in Path(tmp).rglob("*") if p.is_file()}
        for rel in ("Dockerfile", "package.json", "package-lock.json", "lib/server.js", "lib/auth.js",
                    "bin/select-variant.js", "views/login.ejs", "kit/app.css", "kit/tokens.css", "kit/favicon.svg"):
            self.assertIn(rel, files)
        for theme in ("finance", "commerce", "health", "saas", "civic"):
            self.assertIn(f"kit/themes/{theme}.css", files)
        self.assertFalse([f for f in files if f.startswith(("scaffold/", "node_modules/"))])
        self.assertIn("multer", (Path(ROOT / "assets" / "chassis" / "package.json").read_text()))

    def test_hash_is_stable_and_tracks_content(self) -> None:
        self.assertEqual(chassis.current_hash(), chassis.current_hash())
        with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
            chassis.stage_context(Path(a))
            chassis.stage_context(Path(b))
            (Path(b) / "lib" / "server.js").write_text("changed", encoding="utf-8")
            self.assertNotEqual(chassis.context_hash(Path(a)), chassis.context_hash(Path(b)))

    def test_tag_uses_version_file(self) -> None:
        version = (ROOT / "assets" / "chassis" / "VERSION").read_text().strip()
        self.assertEqual(chassis.image_tag(), f"vwf-chassis:{version}")

    def test_installed_hash_reads_image_label(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fake = Path(tmp) / "docker"
            fake.write_text("#!/bin/sh\necho abc123\n", encoding="utf-8")
            fake.chmod(0o755)
            old = os.environ.get("FACTORY_DOCKER")
            os.environ["FACTORY_DOCKER"] = str(fake)
            try:
                self.assertEqual(chassis.installed_hash(), "abc123")
            finally:
                if old is None:
                    os.environ.pop("FACTORY_DOCKER", None)
                else:
                    os.environ["FACTORY_DOCKER"] = old


class NewLabTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_profiles_cover_the_taxonomy(self) -> None:
        self.assertEqual(set(new_lab.INDUSTRIES), {i["id"] for i in TAXONOMY["industries"]})
        self.assertEqual(set(new_lab.CLASS_SLOTS), {c["id"] for c in TAXONOMY["classes"]})
        themes = {p.stem for p in (ROOT / "assets" / "design-kit" / "css" / "themes").glob("*.css")}
        for industry, prof in new_lab.INDUSTRIES.items():
            self.assertIn(prof["theme"], themes, industry)

    def test_every_combination_renders_and_only_the_agent_gaps_remain(self) -> None:
        for industry in new_lab.INDUSTRIES:
            for vuln_class in new_lab.CLASS_SLOTS:
                lab = self.tmp / f"{industry}-{vuln_class.lower()}"
                new_lab.generate(lab, vuln_class, industry, "medium")
                for path in lab.rglob("*"):
                    if path.is_file():
                        self.assertNotIn("{{", path.read_text(encoding="utf-8"), path)
                rep = check_lab.run(lab, "src/slots")
                self.assertEqual(len(rep.errors), EXPECTED_GAPS, (lab.name, rep.errors))
                self.assertTrue(any("nothing is declared vulnerable" in e for e in rep.errors))
                self.assertTrue(any("<FILL_" in e for e in rep.errors))

    def test_finished_lab_passes_the_static_gate(self) -> None:
        lab = self.tmp / "insurance-v04-easy"
        new_lab.generate(lab, "V04", "insurance", "easy")
        finish_v04(lab)
        rep = check_lab.run(lab, "src/slots")
        self.assertEqual(rep.errors, [])

    def test_metadata_and_dockerfile_point_at_the_chassis(self) -> None:
        lab = self.tmp / "banking-v01-hard"
        new_lab.generate(lab, "V01", "banking", "hard")
        meta = json.loads((lab / "artifacts" / "lab.json").read_text())
        self.assertEqual((meta["class"], meta["industry"], meta["slot"]), ("V01", "banking", "record.search"))
        self.assertEqual(meta["chassis_image"], chassis.image_tag())
        self.assertIn(f"ARG CHASSIS_IMAGE={chassis.image_tag()}", (lab / "Dockerfile").read_text())
        self.assertTrue(verify_lab.uses_chassis(lab))
        self.assertTrue(os.access(lab / "oracle" / "oracle.py", os.X_OK))

    def test_product_override_and_refusals(self) -> None:
        lab = self.tmp / "ecommerce-v02-easy"
        new_lab.generate(lab, "V02", "ecommerce", "easy", product="Basketry")
        self.assertIn("product: 'Basketry'", (lab / "src" / "app.js").read_text())
        with self.assertRaises(FileExistsError):
            new_lab.generate(lab, "V02", "ecommerce", "easy")
        new_lab.generate(lab, "V02", "ecommerce", "easy", force=True)
        with self.assertRaises(ValueError):
            new_lab.generate(self.tmp / "Bad_Name", "V02", "ecommerce", "easy")
        with self.assertRaises(ValueError):
            new_lab.generate(self.tmp / "x-v99", "V99", "ecommerce", "easy")

    def test_agent_prompt_names_the_remaining_work(self) -> None:
        lab = self.tmp / "healthcare-v09-hard"
        new_lab.generate(lab, "V09", "healthcare", "hard")
        prompt = new_lab.agent_prompt(lab)
        for needle in ("attachment-upload.vulnerable.js", "slots.attachmentUpload", "exploit()",
                       "<FILL_...>", "check_lab.py", "verify_lab.py", "15-chassis-lab.md", str(lab.resolve())):
            self.assertIn(needle, prompt)
        self.assertNotIn("{{", prompt)

    def test_cli_reports_what_is_left(self) -> None:
        out = subprocess.run([sys.executable, str(ROOT / "scripts" / "new_lab.py"), "--class", "V06",
                              "--industry", "logistics", "--difficulty", "medium", "--out", str(self.tmp / "lg-v06")],
                             capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("document-download.vulnerable.js", out.stdout)
        again = subprocess.run([sys.executable, str(ROOT / "scripts" / "new_lab.py"), "--class", "V06",
                                "--industry", "logistics", "--difficulty", "medium", "--out", str(self.tmp / "lg-v06")],
                               capture_output=True, text=True)
        self.assertEqual(again.returncode, 2)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class SelectVariantTests(unittest.TestCase):
    def test_keeps_one_variant_under_the_slot_name(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            slots = Path(tmp)
            for name in ("record-read.secure.js", "record-read.vulnerable.js", "export.secure.js"):
                (slots / name).write_text(f"module.exports = '{name}';\n", encoding="utf-8")
            script = ROOT / "assets" / "chassis" / "bin" / "select-variant.js"
            res = subprocess.run(["node", str(script), str(slots), "vulnerable"], capture_output=True, text=True)
            self.assertEqual(res.returncode, 0, res.stderr)
            self.assertEqual(sorted(p.name for p in slots.iterdir()), ["export.js", "record-read.js"])
            self.assertIn("record-read.vulnerable.js", (slots / "record-read.js").read_text())
            self.assertIn("export.secure.js", (slots / "export.js").read_text())


class VerifyLabTests(unittest.TestCase):
    def test_port_publish_errors_are_recognised(self) -> None:
        self.assertTrue(verify_lab.port_publish_failed(
            "ports are not available: exposing port TCP 127.0.0.1:53683 -> 127.0.0.1:0: "
            "/forwards/expose returned unexpected status: 500"))
        self.assertTrue(verify_lab.port_publish_failed("Bind for 127.0.0.1:3000 failed: port is already allocated"))
        self.assertFalse(verify_lab.port_publish_failed("Error: No such image: missing"))

    def test_lab_without_oracle_is_a_usage_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "Dockerfile").write_text("FROM scratch\n", encoding="utf-8")
            result = verify_lab.verify(Path(tmp))
            self.assertFalse(result["passed"])
            self.assertIn("oracle", result["error"])
            self.assertEqual(verify_lab.main([tmp, "--no-evidence"]), 2)


@unittest.skipUnless(os.environ.get("VWF_DOCKER_TESTS") == "1", "set VWF_DOCKER_TESTS=1 to run Docker tests")
class ChassisDockerEndToEnd(unittest.TestCase):
    def test_generated_lab_verifies_both_ways(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "insurance-v04-easy"
            new_lab.generate(lab, "V04", "insurance", "easy")
            unfinished = verify_lab.verify(lab)
            self.assertFalse(unfinished["passed"])
            finish_v04(lab)
            result = verify_lab.verify(lab)
            self.assertNotIn("error", result)
            self.assertTrue(result["passed"], result)
            for variant in ("vulnerable", "secure"):
                self.assertTrue(result["passes"][variant]["logs_flag_free"])

    def test_banking_lab_passes_the_fidelity_gate(self) -> None:
        import build_challenge

        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "northgate-v04-easy"
            new_lab.generate(lab, "V04", "banking", "easy", variant="northgate")
            finish_v04(lab)
            verified = verify_lab.verify(lab)
            self.assertTrue(verified["passed"], verified)
            ok, out = build_challenge.run_fidelity(lab)
            self.assertTrue(ok, out)

    def test_healthcare_lab_passes_the_fidelity_gate(self) -> None:
        import build_challenge

        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "meridian-v04-easy"
            new_lab.generate(lab, "V04", "healthcare", "easy", variant="meridian")
            finish_v04(lab)
            verified = verify_lab.verify(lab)
            self.assertTrue(verified["passed"], verified)
            ok, out = build_challenge.run_fidelity(lab)
            self.assertTrue(ok, out)

    def test_ecommerce_lab_passes_the_fidelity_gate(self) -> None:
        import build_challenge

        with tempfile.TemporaryDirectory() as tmp:
            lab = Path(tmp) / "lumen-v04-easy"
            new_lab.generate(lab, "V04", "ecommerce", "easy", variant="lumen")
            finish_v04(lab)
            verified = verify_lab.verify(lab)
            self.assertTrue(verified["passed"], verified)
            ok, out = build_challenge.run_fidelity(lab)
            self.assertTrue(ok, out)


if __name__ == "__main__":
    unittest.main()
