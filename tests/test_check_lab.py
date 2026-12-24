"""Tests for the standalone-lab static checker and the Ledgerly worked example."""

from __future__ import annotations

import io
import json
import re
import shutil
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_lab  # noqa: E402
import validate_artifacts as va  # noqa: E402

EXAMPLE = ROOT / "examples" / "ledgerly-idor"


class CheckLabTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.lab = Path(self.tmp.name) / "lab"
        shutil.copytree(EXAMPLE, self.lab, ignore=shutil.ignore_patterns("node_modules"))

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def errors(self) -> list[str]:
        return check_lab.run(self.lab, "src/slots").errors

    def edit(self, rel: str, old: str, new: str) -> None:
        path = self.lab / rel
        text = path.read_text(encoding="utf-8")
        self.assertIn(old, text, f"fixture drifted: {old!r} not in {rel}")
        path.write_text(text.replace(old, new, 1), encoding="utf-8")

    def assertFlags(self, needle: str) -> None:
        errs = self.errors()
        self.assertTrue(any(needle in e for e in errs), f"{needle!r} not in {errs}")

    def test_example_passes(self) -> None:
        self.assertEqual(self.errors(), [])

    def test_cli_exit_codes_and_report(self) -> None:
        out = Path(self.tmp.name) / "report.json"
        with redirect_stdout(io.StringIO()):
            self.assertEqual(check_lab.main([str(self.lab), "--out", str(out)]), 0)
        self.assertEqual(json.loads(out.read_text())["status"], "pass")
        (self.lab / "docker-compose.yml").write_text("services: {}\n")
        with redirect_stdout(io.StringIO()):
            self.assertEqual(check_lab.main([str(self.lab)]), 1)
            self.assertEqual(check_lab.main([str(self.lab / "missing")]), 2)

    def test_root_user(self) -> None:
        self.edit("Dockerfile", "USER node", "USER root")
        self.assertFlags("runs as root")

    def test_missing_user(self) -> None:
        self.edit("Dockerfile", "USER node\n", "")
        self.assertFlags("no USER")

    def test_flag_baked_into_image(self) -> None:
        self.edit("Dockerfile", "    APP_PORT=3000", "    APP_PORT=3000 \\\n    LAB_FLAG=x")
        self.assertFlags("LAB_FLAG must be injected")

    def test_no_variant_build_arg(self) -> None:
        self.edit("Dockerfile", "ARG LAB_VARIANT=vulnerable", "")
        self.assertFlags("ARG LAB_VARIANT")

    def test_vault_material_shipped(self) -> None:
        self.edit(".dockerignore", "oracle\n", "")
        self.assertFlags("oracle is author/vault material")

    def test_compose_file(self) -> None:
        (self.lab / "compose.yaml").write_text("services: {}\n")
        self.assertFlags("compose file")

    def test_missing_secure_twin(self) -> None:
        (self.lab / "src/slots/invoice-read.secure.js").unlink()
        self.assertFlags("no invoice-read.secure.js twin")

    def test_real_flag_literal(self) -> None:
        (self.lab / "src/seed.js").write_text("const code = 'FLAG{abcdefghijklmnopqrstuvwxyz12}';\n")
        self.assertFlags("real-looking flag literal")

    def test_guessable_default_flag(self) -> None:
        self.edit("src/server.js", "let flag = process.env.LAB_FLAG;",
                  "let flag = process.env.LAB_FLAG || 'flag{REPLACE_ME}';")
        self.assertFlags("guessable default flag")

    def test_cdn_asset(self) -> None:
        self.edit("src/views/partials/head.ejs", '<script src="/vendor/htmx.min.js" defer></script>',
                  '<script src="https://unpkg.com/htmx.org@2.0.4"></script>')
        self.assertFlags("third-party script")

    def test_tell_tale_comment(self) -> None:
        self.edit("src/routes/invoices.js", "router.get('/invoices/:id'",
                  "// VULNERABLE: no org check (intended solution)\nrouter.get('/invoices/:id'")
        self.assertFlags("tell-tale comment")

    def test_tell_tale_template_comment(self) -> None:
        self.edit("src/views/invoice-panel.ejs", "<article", "<%# victim memo renders here %>\n<article")
        self.assertFlags("tell-tale comment")

    def test_package_metadata_leak(self) -> None:
        self.edit(
            "package.json",
            "Ledgerly — invoicing and billing for growing teams.",
            "Single-container vulnerable lab (IDOR/BOLA)",
        )
        self.assertFlags("package metadata")

    def test_runbook_placeholder(self) -> None:
        self.edit("docs/RUNBOOK.md", "http://localhost:3000", "http://localhost:<APP_PORT>")
        self.assertFlags("unfilled placeholders")

    def test_lab_card_missing_key(self) -> None:
        self.edit("docs/lab-card.md", "| DECOY |", "| NOTES |")
        self.assertFlags("KEY DETAILS missing DECOY")

    def test_runbook_reveals_solution(self) -> None:
        card = (self.lab / "docs/lab-card.md").read_text(encoding="utf-8")
        solution = re.search(r"\| INTENDED_SOLUTION \| (.+?) \|", card).group(1)
        with (self.lab / "docs/RUNBOOK.md").open("a", encoding="utf-8") as fh:
            fh.write(f"\nHint: {solution}\n")
        self.assertFlags("reveals INTENDED_SOLUTION")


class LedgerlyExampleTests(unittest.TestCase):
    def test_ground_truth_validates(self) -> None:
        truth = json.loads((EXAMPLE / "artifacts/ground-truth.json").read_text(encoding="utf-8"))
        self.assertEqual(va.validate_truth(truth), [])
        vuln = truth["vulns"][0]
        self.assertEqual(vuln["slot_id"], "invoice.read_by_id")
        self.assertEqual(vuln["endpoint"], "GET /invoices/{id}")
        self.assertNotEqual(truth["builds"]["vulnerable_image"], truth["builds"]["secure_image"])

    def test_slot_variants_differ_only_in_scope(self) -> None:
        secure = (EXAMPLE / "src/slots/invoice-read.secure.js").read_text(encoding="utf-8")
        vulnerable = (EXAMPLE / "src/slots/invoice-read.vulnerable.js").read_text(encoding="utf-8")
        self.assertIn("AND org_id = ?", secure)
        self.assertNotIn("org_id", vulnerable)

    def test_flag_is_runtime_only(self) -> None:
        server = (EXAMPLE / "src/server.js").read_text(encoding="utf-8")
        self.assertIn("delete process.env.LAB_FLAG", server)
        self.assertIn(r"FLAG\{[A-Za-z0-9_-]{24,}\}", server)
        self.assertIn("randomBytes", server)

    def test_evidence_is_redacted_and_passing(self) -> None:
        for name, result in [("oracle-vulnerable.txt", "exploit_verified"),
                             ("oracle-secure-control.txt", "blocked")]:
            text = (EXAMPLE / "artifacts/evidence" / name).read_text(encoding="utf-8")
            self.assertIn(f'"result": "{result}"', text)
            self.assertIn('"passed": true', text)
            self.assertIsNone(check_lab.REAL_FLAG_RE.search(text))


if __name__ == "__main__":
    unittest.main()
