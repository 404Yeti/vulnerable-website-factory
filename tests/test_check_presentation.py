"""Tests for the static presentation/markup-leak checker."""

from __future__ import annotations

import hashlib
import io
import json
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_presentation as cp  # noqa: E402

GOOD = """<!doctype html>
<html lang="en"><head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Manage invoices and payments for your business.">
<title>Invoices · NorthStar Bank</title>
<link rel="stylesheet" href="/static/app.css"><script src="/static/app.js" defer></script>
</head><body>
<header><nav aria-label="Primary"><a href="/dashboard">Dashboard</a></nav></header>
<main><h1>Invoices</h1>
<form><label for="q">Search invoices</label><input id="q" name="q" type="search">
<label>Status <select name="status"><option>Open</option></select></label>
<input type="hidden" name="csrf" value="x"><button type="submit">Search</button></form>
<img src="/static/logo.svg" alt="NorthStar Bank">
<p>No invoices match these filters yet.</p></main></body></html>
"""

BAD = """<html><head><title>Vuln Lab</title>
<script src="https://cdn.example.com/lib.js"></script></head><body>
<!-- TODO: flag is in /api/admin/audit -->
<h2>Lorem ipsum dolor sit amet</h2>
<div data-secret="FLAG{0123456789abcdef0123456789abcdef}"></div>
<input name="username"><img src="/x.png">
<button onclick="go()">Go</button><script>var a=1;</script>
//# sourceMappingURL=app.js.map
</body></html>
"""


class PresentationCheckTests(unittest.TestCase):
    def test_professional_page_passes(self) -> None:
        result = cp.check_html("good", GOOD, set(), {"127.0.0.1"})
        self.assertEqual(result["errors"], [])
        self.assertEqual(result["warnings"], [])

    def test_toy_page_fails_every_check_class(self) -> None:
        errors = " | ".join(cp.check_html("bad", BAD, set(), {"127.0.0.1"})["errors"])
        for expected in (
            "missing <html lang>",
            "viewport",
            "exactly one <h1>",
            "unlabelled form control",
            "without alt",
            "placeholder copy",
            "flag-shaped value in data-attribute",
            "challenge-revealing word",
            "sourceMappingURL",
        ):
            self.assertIn(expected, errors)
        self.assertNotIn("0123456789abcdef", errors, "raw flag must be redacted")

    def test_warnings_for_inline_code_and_cdn(self) -> None:
        warnings = " | ".join(cp.check_html("bad", BAD, set(), {"127.0.0.1"})["warnings"])
        self.assertIn("inline event handler", warnings)
        self.assertIn("inline <script>", warnings)
        self.assertIn("third-party asset", warnings)

    def test_stored_flag_hash_is_detected_without_flag_shape(self) -> None:
        secret = "nsb_live_7f3a9c21d4"
        page = GOOD.replace('content="Manage', f'content="{secret} Manage')
        hashes = {hashlib.sha256(secret.encode()).hexdigest()}
        errors = cp.check_html("leak", page, hashes, set())["errors"]
        self.assertTrue(any("stored flag hash in meta" in e for e in errors), errors)
        self.assertFalse(any(secret in e for e in errors))

    def test_flag_shaped_title_is_redacted_in_report(self) -> None:
        flag = "FLAG{0123456789abcdef0123456789abcdef}"
        page = GOOD.replace(
            "<title>Invoices · NorthStar Bank</title>", f"<title>{flag}</title>"
        )
        result = cp.check_html("flag-title", page, set(), {"127.0.0.1"})
        self.assertTrue(any("flag-shaped value in title" in e for e in result["errors"]))
        self.assertNotIn(flag, json.dumps(result))
        self.assertNotIn("0123456789abcdef", json.dumps(result))

        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "flag-title.html").write_text(page, encoding="utf-8")
            out = root / "report.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cp.main(["--html-dir", str(root), "--out", str(out)]), 1)
            self.assertNotIn(flag, out.read_text(encoding="utf-8"))

    def test_cli_html_dir_writes_evidence_and_exit_codes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "good.html").write_text(GOOD, encoding="utf-8")
            out = root / "report.json"
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cp.main(["--html-dir", str(root), "--out", str(out)]), 0)
            report = json.loads(out.read_text(encoding="utf-8"))
            self.assertEqual(report["gate"], "presentation_quality")
            self.assertEqual(report["errors"], 0)
            (root / "bad.html").write_text(BAD, encoding="utf-8")
            with redirect_stdout(io.StringIO()):
                self.assertEqual(cp.main(["--html-dir", str(root), "--out", str(out)]), 1)
            self.assertNotIn("0123456789abcdef", out.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
