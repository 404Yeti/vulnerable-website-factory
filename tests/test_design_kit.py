"""Integrity, accessibility and secure-baseline checks for assets/design-kit."""

from __future__ import annotations

import re
import sys
import unittest
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KIT = ROOT / "assets" / "design-kit"
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import check_presentation as cp  # noqa: E402

PAGES = sorted((KIT / "pages").glob("*.html"))
THEMES = sorted((KIT / "css" / "themes").glob("*.css"))
CSS_FILES = sorted((KIT / "css").rglob("*.css"))
DEFINE_RE = re.compile(r"(--[\w-]+)\s*:\s*([^;]+);")
USE_RE = re.compile(r"var\((--[\w-]+)\)")  # uses without a fallback must be defined
HEX_RE = re.compile(r"#[0-9a-fA-F]{3,8}\b")
THEME_TOKENS = {"--color-primary", "--color-primary-hover", "--color-primary-soft", "--color-primary-on-soft"}


def _tokens(path: Path) -> dict[str, str]:
    return {name: value.strip() for name, value in DEFINE_RE.findall(path.read_text(encoding="utf-8"))}


def _luminance(hex_colour: str) -> float:
    h = hex_colour.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    channels = []
    for i in (0, 2, 4):
        c = int(h[i:i + 2], 16) / 255
        channels.append(c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4)
    return 0.2126 * channels[0] + 0.7152 * channels[1] + 0.0722 * channels[2]


def contrast(a: str, b: str) -> float:
    hi, lo = sorted((_luminance(a), _luminance(b)), reverse=True)
    return (hi + 0.05) / (lo + 0.05)


class _RefParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[str] = []
        self.ids: set[str] = set()
        self.style_attrs = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = dict(attrs)
        if a.get("id"):
            self.ids.add(a["id"])
        if "style" in a:
            self.style_attrs += 1
        for key in ("href", "src"):
            if a.get(key):
                self.refs.append(a[key])


class DesignKitTests(unittest.TestCase):
    def test_expected_files_exist(self) -> None:
        for rel in ("README.md", "css/tokens.css", "css/base.css", "css/layout.css", "css/components.css",
                    "js/app.js", "icons/icons.svg", "icons/favicon.svg"):
            self.assertTrue((KIT / rel).is_file(), rel)
        self.assertEqual({p.stem for p in THEMES}, {"finance", "health", "commerce", "saas", "civic"})
        self.assertEqual(
            {p.stem for p in PAGES}, {"dashboard", "list", "detail", "form", "login", "error", "styleguide"}
        )

    def test_pages_pass_presentation_checker_cleanly(self) -> None:
        for page in PAGES:
            result = cp.check_html(page.name, page.read_text(encoding="utf-8"), set(), set(), allow_kit_samples=True)
            self.assertEqual(result["errors"], [], page.name)
            self.assertEqual(result["warnings"], [], page.name)

    def test_checker_rejects_unbranded_kit_pages(self) -> None:
        html = (KIT / "pages" / "dashboard.html").read_text(encoding="utf-8")
        errors = cp.check_html("dashboard.html", html, set(), set())["errors"]
        self.assertTrue(any("stock design-kit sample content" in e for e in errors), errors)

    def test_every_css_variable_is_defined(self) -> None:
        # Global tokens live in tokens.css; layout primitives (--stack-gap, --grid-min…) are local knobs.
        defined = set()
        for css in CSS_FILES:
            defined |= set(_tokens(css))
        for css in CSS_FILES:
            for name in USE_RE.findall(css.read_text(encoding="utf-8")):
                self.assertIn(name, defined, f"{css.relative_to(KIT)} uses undefined {name}")

    def test_raw_colours_only_in_tokens_and_themes(self) -> None:
        for css in CSS_FILES:
            if css.name == "tokens.css" or css.parent.name == "themes":
                continue
            self.assertEqual(HEX_RE.findall(css.read_text(encoding="utf-8")), [], css.name)

    def test_themes_override_only_known_tokens(self) -> None:
        defined = set(_tokens(KIT / "css" / "tokens.css"))
        for theme in THEMES:
            overrides = set(_tokens(theme))
            self.assertTrue(THEME_TOKENS <= overrides, f"{theme.name} must set {sorted(THEME_TOKENS)}")
            self.assertTrue(overrides <= defined, f"{theme.name} sets unknown tokens {overrides - defined}")

    def test_wcag_aa_contrast_for_every_theme(self) -> None:
        base = _tokens(KIT / "css" / "tokens.css")
        for theme in [None, *THEMES]:
            t = dict(base)
            if theme:
                t.update(_tokens(theme))
            label = theme.name if theme else "tokens.css"
            pairs = [
                ("--color-on-primary", "--color-primary", 4.5),
                ("--color-on-primary", "--color-primary-hover", 4.5),
                ("--color-primary-on-soft", "--color-primary-soft", 4.5),
                ("--color-on-danger", "--color-danger", 4.5),
                ("--color-success-on-soft", "--color-success-soft", 4.5),
                ("--color-warning-on-soft", "--color-warning-soft", 4.5),
                ("--color-danger-on-soft", "--color-danger-soft", 4.5),
                ("--color-info-on-soft", "--color-info-soft", 4.5),
                ("--color-on-inverse", "--color-text", 4.5),
                ("--color-border-strong", "--color-surface", 3.0),
            ]
            for fg in ("--color-text", "--color-text-muted", "--color-text-subtle", "--color-primary"):
                for bg in ("--color-bg", "--color-surface", "--color-surface-sunken"):
                    pairs.append((fg, bg, 4.5))
            for fg, bg, minimum in pairs:
                ratio = contrast(t[fg], t[bg])
                self.assertGreaterEqual(ratio, minimum, f"{label}: {fg} on {bg} is {ratio:.2f}:1")

    def test_pages_are_csp_ready_and_links_resolve(self) -> None:
        sprite_ids = set(re.findall(r'<symbol id="([^"]+)"', (KIT / "icons" / "icons.svg").read_text(encoding="utf-8")))
        for page in PAGES:
            parser = _RefParser()
            parser.feed(page.read_text(encoding="utf-8"))
            self.assertEqual(parser.style_attrs, 0, f"{page.name} has inline style attributes")
            for ref in parser.refs:
                if ref.startswith(("http://", "https://", "mailto:")):
                    self.fail(f"{page.name} references an external URL: {ref}")
                path, _, fragment = ref.partition("#")
                path = path.split("?", 1)[0]
                if not path:
                    self.assertIn(fragment, parser.ids, f"{page.name}: dangling anchor #{fragment}")
                    continue
                target = (page.parent / path).resolve()
                self.assertTrue(target.is_file(), f"{page.name}: broken reference {ref}")
                if target.name == "icons.svg":
                    self.assertIn(fragment, sprite_ids, f"{page.name}: unknown icon #{fragment}")

    def test_script_has_no_dom_sinks(self) -> None:
        code = re.sub(r"/\*.*?\*/|//[^\n]*", "", (KIT / "js" / "app.js").read_text(encoding="utf-8"), flags=re.S)
        for sink in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval(", "new Function"):
            self.assertFalse(sink in code, f"app.js uses the DOM sink {sink}")

    def test_shipped_files_carry_no_challenge_hints(self) -> None:
        tell = re.compile(r"\b(flags?|ctf|vuln\w*|exploit\w*|oracle|ground[ _-]?truth)\b", re.IGNORECASE)
        for path in KIT.rglob("*"):
            if path.is_file() and path.suffix in {".css", ".js", ".html", ".svg"}:
                match = tell.search(path.read_text(encoding="utf-8"))
                self.assertIsNone(match, f"{path.relative_to(KIT)} contains {match and match.group(0)!r}")


if __name__ == "__main__":
    unittest.main()
