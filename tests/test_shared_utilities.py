"""Shared chassis utilities. Family queries, rules and layouts stay in the overlays."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import new_lab  # noqa: E402

LIB = ROOT / "assets" / "chassis" / "lib"
FAMILIES = ("banking", "ecommerce", "healthcare")
NINE = (
    ("banking", "northgate"),
    ("banking", "harbourline"),
    ("banking", "marrow"),
    ("ecommerce", "lumen"),
    ("ecommerce", "keel"),
    ("ecommerce", "folio"),
    ("healthcare", "meridian"),
    ("healthcare", "aster"),
    ("healthcare", "helix"),
)


def _node(script: str, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["node", "-e", script, *args],
        text=True,
        capture_output=True,
        check=False,
    )


class SharedUtilityTests(unittest.TestCase):
    def test_lifecycle_rejects_skipped_and_terminal_transitions(self) -> None:
        result = _node(
            r"""
const { canTransition, nextStatuses } = require(process.argv[1]);
const cases = [
  ["appointment", "scheduled", "checked-in", true],
  ["appointment", "scheduled", "completed", false],
  ["appointment", "cancelled", "scheduled", false],
  ["appointment", "completed", "cancelled", false],
  ["referral", "draft", "submitted", true],
  ["referral", "submitted", "completed", false],
  ["referral", "declined", "accepted", false],
  ["lab_order", "ordered", "reported", false],
  ["lab_order", "resulted", "reported", true],
  ["lab_order", "cancelled", "collected", false],
  ["specimen", "pending", "resulted", false],
  ["specimen", "processing", "resulted", true],
  ["specimen", "resulted", "pending", false],
  ["unknown", "scheduled", "cancelled", false],
];
for (const [kind, from, to, expected] of cases) {
  if (canTransition(kind, from, to) !== expected) throw new Error(kind + " " + from + " -> " + to);
}
if (nextStatuses("appointment", "missing").length !== 0) throw new Error("unknown status");
if (!nextStatuses("appointment", "scheduled").includes("cancelled")) throw new Error("cancel");
""",
            str(LIB / "lifecycle.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_schedule_conflicts_follow_active_appointments(self) -> None:
        result = _node(
            r"""
const { openSlots, slotTaken, isActive } = require(process.argv[1]);
const slots = [{ id: 1 }, { id: 2 }, { id: 3 }, { id: 4 }];
const appointments = [
  { slot_id: 1, status: "scheduled" },
  { slot_id: 2, status: "checked-in" },
  { slot_id: 3, status: "cancelled" },
  { slot_id: 4, status: "rescheduled" },
];
if (!isActive("scheduled") || !isActive("checked-in")) throw new Error("active status");
if (isActive("cancelled") || isActive("completed")) throw new Error("released status");
if (!slotTaken(appointments, 1) || !slotTaken(appointments, 2)) throw new Error("held slot");
if (slotTaken(appointments, 3) || slotTaken(appointments, 4)) throw new Error("released slot");
const open = openSlots(slots, appointments).map((slot) => slot.id);
if (open.join(",") !== "3,4") throw new Error("open slots " + open.join(","));
if (slotTaken([], 1)) throw new Error("empty calendar");
""",
            str(LIB / "schedule.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_document_generation_keeps_the_existing_text_shape(self) -> None:
        result = _node(
            r"""
const { documentText } = require(process.argv[1]);
const text = documentText({
  title: "Visit summary",
  reference: "MH-1000",
  issued_at: "2026-04-08 09:00",
  body: "Synthetic note.",
});
const expected = ["Visit summary", "Reference MH-1000", "Issued 2026-04-08 09:00", "", "Synthetic note.", ""].join("\n");
if (text !== expected) throw new Error(JSON.stringify(text));
""",
            str(LIB / "documents.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_chart_rendering_preserves_each_family_output(self) -> None:
        result = _node(
            r"""
const banking = require(process.argv[1]);
const ecommerce = require(process.argv[2]);
const healthcare = require(process.argv[3]);
const rows = [
  { label: "Operating account balance", value: 12, short: "Oper" },
  { label: "Zero", value: 0 },
  { label: "Neg", value: -4 },
];
const fmt = (n) => String(n);
const expected = {
  banking: {"title":"Reports","column":"Amount","fill":"#0f3d4c","bars":[{"label":"Operating account balance","short":"Oper","value":12,"display":"12","height":140,"x":36,"width":48},{"label":"Zero","short":"Zero","value":0,"display":"0","height":0,"x":229,"width":48},{"label":"Neg","short":"Neg","value":0,"display":"0","height":0,"x":422,"width":48}]},
  ecommerce: {"title":"Reports","column":"Amount","fill":"#3d342c","bars":[{"label":"Operating account ","short":"Operating ","value":12,"display":"12","height":140,"x":36,"width":48},{"label":"Zero","short":"Zero","value":0,"display":"0","height":0,"x":229,"width":48},{"label":"Neg","short":"Neg","value":0,"display":"0","height":0,"x":422,"width":48}]},
  healthcare: {"title":"Reports","column":"Amount","fill":"#0f766e","bars":[{"label":"Operating account ","short":"Operating ","value":12,"display":"12","height":140,"x":36,"width":48},{"label":"Zero","short":"Zero","value":0,"display":"0","height":0,"x":229,"width":48},{"label":"Neg","short":"Neg","value":0,"display":"0","height":0,"x":422,"width":48}]},
};
for (const [name, mod] of [["banking", banking], ["ecommerce", ecommerce], ["healthcare", healthcare]]) {
  const actual = JSON.stringify(mod.barChart("Reports", "Amount", rows, fmt));
  if (actual !== JSON.stringify(expected[name])) throw new Error(name + " " + actual);
}
const empty = banking.barChart("Reports", "Amount", [], fmt);
if (empty.bars.length !== 0) throw new Error("empty chart");
""",
            str(ROOT / "assets" / "chassis" / "banking" / "src" / "chart.js"),
            str(ROOT / "assets" / "chassis" / "ecommerce" / "src" / "chart.js"),
            str(ROOT / "assets" / "chassis" / "healthcare" / "src" / "chart.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_search_and_pagination_edge_cases(self) -> None:
        result = _node(
            r"""
const query = require(process.argv[1]);
if (query.searchText("  ab  ") !== "ab") throw new Error("trim");
if (query.searchText("x".repeat(90)).length !== 80) throw new Error("slice");
if (query.searchText(null) !== "") throw new Error("empty search");
if (query.like("a%b_c") !== "%abc%") throw new Error("like " + query.like("a%b_c"));
if (query.pageOf(undefined) !== 1) throw new Error("missing page");
if (query.pageOf("0") !== 1 || query.pageOf("-2") !== 1 || query.pageOf("nope") !== 1) throw new Error("bad page");
if (query.pageOf("3") !== 3) throw new Error("page 3");
if (query.pageCount(0, 10) !== 1) throw new Error("empty pages");
if (query.pageCount(10, 10) !== 1) throw new Error("exact page");
if (query.pageCount(11, 10) !== 2) throw new Error("partial page");
if (query.offset(1, 10) !== 0 || query.offset(3, 8) !== 16) throw new Error("offset");
const model = query.listModel([{ id: 1 }], 2, 11, 10);
if (model.page !== 2 || model.pages !== 2 || model.total !== 11 || model.rows.length !== 1) {
  throw new Error("list model");
}
""",
            str(LIB / "query.js"),
        )
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_family_overlays_call_the_shared_helpers(self) -> None:
        for family in FAMILIES:
            source = (ROOT / "assets" / "chassis" / family / "src" / "app.js").read_text(encoding="utf-8")
            self.assertNotIn("function like(", source, family)
            self.assertNotIn("function pageOf(", source, family)
            self.assertIn("query.like", source, family)
            self.assertIn("query.pageOf", source, family)
            self.assertIn("query.pageCount", source, family)
        healthcare = ROOT / "assets" / "chassis" / "healthcare" / "src"
        for name in ("lifecycle.js", "schedule.js", "documents.js"):
            text = (healthcare / name).read_text(encoding="utf-8")
            self.assertIn("shared(", text, name)
            self.assertNotIn("function canTransition", text)
            self.assertNotIn("function openSlots", text)
            self.assertNotIn("function documentText", text)

    def test_nine_generated_apps_keep_family_queries_and_shared_helpers(self) -> None:
        for industry, variant in NINE:
            with self.subTest(variant=variant), tempfile.TemporaryDirectory() as tmp:
                lab = Path(tmp) / variant
                new_lab.generate(lab, "V04", industry, "easy", variant=variant)
                app = (lab / "src" / "app.js").read_text(encoding="utf-8")
                self.assertIn("query.pageCount", app)
                self.assertTrue((lab / "src" / "chart.js").is_file())
                self.assertTrue((lab / "src" / "shared.js").is_file())
                spec = json.loads((lab / "artifacts" / "app-spec.json").read_text(encoding="utf-8"))
                self.assertEqual(spec["variant"], variant)
                if industry == "healthcare":
                    self.assertIn("FROM visit_notes", app)
                    self.assertTrue((lab / "src" / "lifecycle.js").is_file())


if __name__ == "__main__":
    unittest.main()
