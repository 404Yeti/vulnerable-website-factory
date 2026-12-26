"""Healthcare family: three workspaces, separate from challenge difficulty."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import check_lab  # noqa: E402
import new_lab  # noqa: E402

FAMILIES = json.loads((ROOT / "assets" / "chassis" / "families.json").read_text(encoding="utf-8"))
HEALTHCARE = ROOT / "assets" / "chassis" / "healthcare" / "src"
VARIANTS = ("meridian", "aster", "helix")


class HealthcareRegistryTests(unittest.TestCase):
    def test_healthcare_is_implemented_with_three_variants(self) -> None:
        healthcare = next(item for item in FAMILIES["families"] if item["id"] == "healthcare")
        self.assertTrue(healthcare["implemented"])
        self.assertEqual(healthcare["variants"], ["meridian", "aster", "helix"])
        self.assertGreaterEqual(len(healthcare["layouts"]), 3)
        self.assertTrue((ROOT / "assets" / "chassis" / "kit" / "families" / "healthcare.css").is_file())


class HealthcareComponentTests(unittest.TestCase):
    def test_lifecycle_rejects_skipped_and_terminal_transitions(self) -> None:
        script = r"""
const { canTransition, nextStatuses } = require(process.argv[1]);
const cases = [
  ["appointment", "scheduled", "cancelled", true],
  ["appointment", "scheduled", "completed", false],
  ["appointment", "cancelled", "scheduled", false],
  ["referral", "draft", "submitted", true],
  ["referral", "submitted", "completed", false],
  ["referral", "declined", "accepted", false],
  ["lab_order", "ordered", "reported", false],
  ["lab_order", "resulted", "reported", true],
  ["lab_order", "cancelled", "collected", false],
  ["specimen", "pending", "resulted", false],
  ["specimen", "processing", "resulted", true],
  ["specimen", "resulted", "pending", false],
];
for (const [kind, from, to, expected] of cases) {
  if (canTransition(kind, from, to) !== expected) {
    throw new Error(kind + " " + from + " -> " + to);
  }
}
if (!nextStatuses("appointment", "scheduled").includes("cancelled")) {
  throw new Error("scheduled appointment cannot be cancelled");
}
"""
        result = subprocess.run(
            ["node", "-e", script, str(HEALTHCARE / "lifecycle.js")],
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_schedule_availability_follows_active_appointments(self) -> None:
        script = r"""
const { openSlots, slotTaken } = require(process.argv[1]);
const slots = [{ id: 1 }, { id: 2 }, { id: 3 }];
const appointments = [
  { slot_id: 1, status: "scheduled" },
  { slot_id: 2, status: "cancelled" },
  { slot_id: 3, status: "rescheduled" },
];
if (!slotTaken(appointments, 1)) throw new Error("scheduled slot stayed open");
if (slotTaken(appointments, 2) || slotTaken(appointments, 3)) {
  throw new Error("released slot stayed booked");
}
const open = openSlots(slots, appointments).map((slot) => slot.id);
if (open.join(",") !== "2,3") throw new Error("open slots " + open.join(","));
"""
        result = subprocess.run(
            ["node", "-e", script, str(HEALTHCARE / "schedule.js")],
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_directory_relationships_and_amounts_stay_consistent(self) -> None:
        script = r"""
const directory = require(process.argv[1]);
if (directory.patients.length < 24) throw new Error("directory is too small");
if (directory.labOrders.length < 24) throw new Error("lab orders are too few");
const departments = new Map(directory.departments.map((row) => [row.slug, row]));
const clinicians = new Map(directory.clinicians.map((row) => [row.code, row]));
const patients = new Map(directory.patients.map((row) => [row.mrn, row]));
const tests = new Map(directory.tests.map((row) => [row.code, row]));
for (const patient of directory.patients) {
  const clinician = clinicians.get(patient.clinician);
  if (!clinician) throw new Error(patient.mrn + " has no clinician");
  if (clinician.department !== patient.department) throw new Error(patient.mrn + " clinician department mismatch");
  if (!departments.has(patient.department)) throw new Error(patient.mrn + " has an unknown department");
}
for (const order of directory.labOrders) {
  const patient = patients.get(order.patient);
  const test = tests.get(order.test);
  if (!patient || !test) throw new Error(order.accession + " is missing a patient or test");
  if (order.amount_cents !== test.price_cents) throw new Error(order.accession + " amount does not match the test");
  if (!/^2026-04-0[6-9] /.test(order.ordered_at)) throw new Error(order.accession + " has an inconsistent date");
  if (!order.specimen.startsWith("SP-")) throw new Error(order.accession + " has no specimen id");
}
const fees = new Set(directory.departments.map((row) => row.fee_cents));
if (fees.size < 3) throw new Error("department fees are not distinct");
"""
        result = subprocess.run(
            ["node", "-e", script, str(HEALTHCARE / "directory.js")],
            text=True,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)


class HealthcareSpecTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def test_default_healthcare_lab_is_meridian_and_keeps_the_visit_note_contract(self) -> None:
        lab = self.tmp / "meridian-v04-easy"
        new_lab.generate(lab, "V04", "healthcare", "easy")
        spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
        meta = json.loads((lab / "artifacts" / "lab.json").read_text(encoding="utf-8"))
        self.assertEqual(spec["family"], "healthcare")
        self.assertEqual(spec["variant"], "meridian")
        self.assertEqual(spec["challenge"]["difficulty"], "easy")
        self.assertNotIn("difficulty", spec["fidelity"])
        self.assertEqual(meta["route"], "/visit-notes")
        self.assertEqual(meta["reserved_id"], 1000)
        app = (lab / "src" / "app.js").read_text(encoding="utf-8")
        self.assertIn("family: 'healthcare'", app)
        self.assertIn("/dashboard", app)
        self.assertIn("/visit-notes", app)
        self.assertIn("/appointments", app)
        self.assertTrue((lab / "src" / "lifecycle.js").is_file())
        self.assertTrue((lab / "src" / "schedule.js").is_file())
        self.assertTrue((lab / "src" / "documents.js").is_file())
        report = check_lab.run(lab, "src/slots")
        self.assertEqual(report.warnings, [])
        self.assertEqual(len(report.errors), 2, report.errors)

    def test_three_variants_differ_in_layout_home_and_workflow(self) -> None:
        seen = []
        homes = {"meridian": "/appointments", "aster": "/patients", "helix": "/lab-orders"}
        markers = {
            "meridian": ("/documents", "prescription"),
            "aster": ("/referrals", "referral"),
            "helix": ("/specimens", "specimen"),
        }
        for variant in VARIANTS:
            lab = self.tmp / f"{variant}-v04-easy"
            new_lab.generate(lab, "V04", "healthcare", "easy", variant=variant)
            spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
            app = (lab / "src" / "app.js").read_text(encoding="utf-8")
            seen.append((spec["branding"]["layout"], spec["branding"]["nav"], spec["fidelity"]["home"]))
            self.assertEqual(spec["variant"], variant)
            self.assertEqual(spec["fidelity"]["home"], homes[variant])
            self.assertIn("/reports", spec["fidelity"]["pages"])
            self.assertIn("/activity", spec["fidelity"]["pages"])
            self.assertIn(markers[variant][0], spec["fidelity"]["pages"])
            self.assertIn(markers[variant][1], app.lower())
            self.assertIn("barChart", app)
            self.assertIn("canTransition", app)
            reports = (lab / "src" / "views" / "reports.ejs").read_text(encoding="utf-8")
            self.assertIn("bar-chart", reports)
            self.assertTrue((lab / "public" / "media" / "logo.svg").is_file())
            self.assertTrue((lab / "public" / "media" / f"{variant}-banner.svg").is_file())
        self.assertEqual(len(set(seen)), 3)

    def test_unknown_healthcare_variant_is_rejected(self) -> None:
        with self.assertRaises(ValueError):
            new_lab.generate(self.tmp / "bad-v04-easy", "V04", "healthcare", "easy", variant="lumen")

    def test_healthcare_prompt_keeps_the_generated_workspace(self) -> None:
        lab = self.tmp / "aster-v04-medium"
        new_lab.generate(lab, "V04", "healthcare", "medium", variant="aster")
        prompt = new_lab.agent_prompt(lab)
        self.assertIn("already a complete healthcare product", prompt)
        self.assertIn("Do not edit Dockerfile", prompt)
        self.assertIn("check_fidelity.py", prompt)
        self.assertIn("Do not rerun those gates", prompt)
        self.assertNotIn("Rewrite the landing copy", prompt)

    def test_landings_and_overviews_are_not_the_same_page(self) -> None:
        landing = (HEALTHCARE / "views" / "landing.ejs").read_text(encoding="utf-8")
        dashboard = (HEALTHCARE / "views" / "dashboard.ejs").read_text(encoding="utf-8")
        self.assertIn("Your visits", landing)
        self.assertIn("Clinic desk", landing)
        self.assertIn("Laboratory desk", landing)
        self.assertIn("Upcoming visits", dashboard)
        self.assertIn("Open referrals", dashboard)
        self.assertIn("Orders in process", dashboard)

    def test_logistics_stays_on_the_scaffold(self) -> None:
        lab = self.tmp / "logistics-v04-easy"
        new_lab.generate(lab, "V04", "logistics", "easy")
        self.assertFalse((lab / "artifacts" / "app-spec.json").exists())
        app = (lab / "src" / "app.js").read_text(encoding="utf-8")
        self.assertNotIn("family: 'healthcare'", app)


if __name__ == "__main__":
    unittest.main()
