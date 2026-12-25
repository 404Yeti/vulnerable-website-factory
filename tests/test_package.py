"""Package-integrity checks for the portable agent skill."""

from __future__ import annotations

import importlib.util
import json
import re
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))


def _load_build_bundle():
    spec = importlib.util.spec_from_file_location("build_bundle", SCRIPTS / "build_bundle.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


class PackageTests(unittest.TestCase):
    def test_frontmatter(self) -> None:
        text = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---\n"))
        frontmatter = text.split("---", 2)[1]
        name_match = re.search(r"^name:\s*(.+)$", frontmatter, re.MULTILINE)
        desc_match = re.search(r"^description:\s*(.+)$", frontmatter, re.MULTILINE)
        self.assertIsNotNone(name_match)
        self.assertIsNotNone(desc_match)
        name = name_match.group(1).strip()
        description = desc_match.group(1).strip()
        self.assertEqual(name, "vulnerable-website-factory")
        self.assertRegex(name, r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)
        self.assertLessEqual(len(description), 1024)
        self.assertGreater(len(description), 80)

    def test_required_files_exist(self) -> None:
        files = [
            "SKILL.md",
            "README.md",
            "README.vi.md",
            "CHANGELOG.md",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "ruff.toml",
            "schemas/ground-truth.schema.json",
            "schemas/findings.schema.json",
            "schemas/qa-report.schema.json",
            "schemas/run-record.schema.json",
            "schemas/adjudications.schema.json",
            "schemas/deployment-record.schema.json",
            "scripts/validate_artifacts.py",
            "scripts/score_findings.py",
            "scripts/build_bundle.py",
            "prompts/qa-reviewer.md",
            "prompts/scenario-reviewer.md",
            "prompts/solver-calibration.md",
            "examples/northstar-bank/ground-truth.json",
            "examples/northstar-bank/findings.sample.json",
            "examples/northstar-bank/qa-report.sample.json",
            "examples/northstar-bank/run-record.sample.json",
            "examples/northstar-bank/adjudications.sample.json",
            "templates/adjudications.json",
            "templates/deployment-record.json",
            "references/11-deployment.md",
            "scripts/deploy_app.py",
            "scripts/check_presentation.py",
            "references/12-app-design-craft.md",
            "assets/design-kit/README.md",
            "assets/design-kit/css/tokens.css",
            "assets/design-kit/js/app.js",
            "assets/design-kit/pages/dashboard.html",
            "references/13-standalone-lab.md",
            "templates/lab-card.md",
            "templates/lab-runbook.md",
            "scripts/check_lab.py",
            "examples/ledgerly-idor/Dockerfile",
            "examples/ledgerly-idor/.dockerignore",
            "examples/ledgerly-idor/README.md",
            "examples/ledgerly-idor/docs/lab-card.md",
            "examples/ledgerly-idor/docs/RUNBOOK.md",
            "examples/ledgerly-idor/oracle/oracle.py",
            "examples/ledgerly-idor/artifacts/ground-truth.json",
            "examples/ledgerly-idor/src/slots/invoice-read.secure.js",
            "examples/ledgerly-idor/src/slots/invoice-read.vulnerable.js",
            "references/14-enterprise-profile.md",
            "assets/enterprise-base/README.md",
            "assets/enterprise-base/Dockerfile",
            "assets/enterprise-base/compose.yaml",
            "assets/enterprise-base/package-lock.json",
            "assets/enterprise-base/scripts/select-slots.cjs",
            "assets/enterprise-base/api/src/slots/types.ts",
            "assets/enterprise-base/api/src/seed/challenge.ts",
            "assets/enterprise-base/api/test/security.test.ts",
            "assets/enterprise-base/api/test/chain.oracle.test.ts",
            "assets/enterprise-base/api/test/chain.attachment.oracle.test.ts",
            "assets/enterprise-base/api/src/slots/invite-accept.unbound_email.ts",
            "assets/enterprise-base/api/src/slots/request-read.any_member.ts",
            "assets/enterprise-base/api/src/slots/attachment-fetch.any_member.ts",
            "assets/enterprise-base/web/src/main.tsx",
            "examples/keystone-larkspur-chain/README.md",
            "examples/keystone-larkspur-chain/docs/lab-card.md",
            "examples/keystone-larkspur-chain/docs/RUNBOOK.md",
            "examples/keystone-larkspur-chain/artifacts/ground-truth.json",
            "examples/keystone-larkspur-chain/artifacts/qa-report.json",
            "examples/keystone-larkspur-file-chain/README.md",
            "examples/keystone-larkspur-file-chain/docs/lab-card.md",
            "examples/keystone-larkspur-file-chain/docs/RUNBOOK.md",
            "examples/keystone-larkspur-file-chain/artifacts/ground-truth.json",
            "examples/keystone-larkspur-file-chain/artifacts/qa-report.json",
            "scripts/run-lab.sh",
            "scripts/select_challenge.py",
            "scripts/build_challenge.py",
            "scripts/factory-build.sh",
            "scripts/factory_web.py",
            "coverage/taxonomy.json",
            "coverage/registry.json",
            ".github/workflows/ci.yml",
            "dist/vulnerable-website-factory.full.md",
        ]
        for relative in files:
            self.assertTrue((ROOT / relative).is_file(), relative)

    def test_all_reference_files_are_linked_from_skill(self) -> None:
        skill = (ROOT / "SKILL.md").read_text(encoding="utf-8")
        for reference in sorted((ROOT / "references").glob("*.md")):
            self.assertIn(reference.name, skill, f"{reference.name} is not discoverable")

    def test_markdown_links_resolve(self) -> None:
        link_re = re.compile(r"\[[^\]]*\]\(([^)]+)\)")
        for markdown in ROOT.rglob("*.md"):
            if "dist" in markdown.parts or "node_modules" in markdown.parts:
                continue
            text = markdown.read_text(encoding="utf-8")
            for target in link_re.findall(text):
                target = target.strip().split()[0]
                if not target or target.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                file_part = target.split("#", 1)[0]
                if not file_part:
                    continue
                resolved = (markdown.parent / file_part).resolve()
                self.assertTrue(
                    resolved.exists(),
                    f"broken link in {markdown.relative_to(ROOT)}: {target}",
                )

    def test_json_files_parse_and_schemas_are_draft_2020_12(self) -> None:
        json_files = list((ROOT / "schemas").glob("*.json"))
        json_files += list((ROOT / "templates").glob("*.json"))
        json_files += list((ROOT / "examples").rglob("*.json"))
        for path in json_files:
            with path.open("r", encoding="utf-8") as handle:
                json.load(handle)
        for schema_path in (ROOT / "schemas").glob("*.json"):
            schema = json.loads(schema_path.read_text(encoding="utf-8"))
            self.assertEqual(
                schema.get("$schema"),
                "https://json-schema.org/draft/2020-12/schema",
                schema_path.name,
            )

    def test_example_schema_pointers_resolve(self) -> None:
        for path in (ROOT / "examples").rglob("*.json"):
            data = json.loads(path.read_text(encoding="utf-8"))
            schema_ref = data.get("$schema")
            if schema_ref:
                resolved = (path.parent / schema_ref).resolve()
                self.assertTrue(resolved.is_file(), f"{path}: $schema -> {schema_ref}")

    def test_bundle_is_fresh(self) -> None:
        module = _load_build_bundle()
        expected = module.build()
        actual = (ROOT / "dist" / "vulnerable-website-factory.full.md").read_text(
            encoding="utf-8"
        )
        self.assertEqual(
            actual,
            expected,
            "dist bundle is stale; run python3 scripts/build_bundle.py",
        )

    def test_no_private_absolute_paths_in_canonical_docs(self) -> None:
        for path in list(ROOT.glob("*.md")) + list((ROOT / "references").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            self.assertNotIn("/Users/quanduong", text, str(path))
            self.assertNotIn("Documents/Github", text, str(path))


if __name__ == "__main__":
    unittest.main()
