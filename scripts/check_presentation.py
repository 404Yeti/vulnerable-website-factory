#!/usr/bin/env python3
"""Static presentation and markup-leak checks for the `presentation_quality` QA gate.

Dependency-free. Fetches pages from a running target (``--url`` + ``--path``) or reads saved
HTML files (``--html-dir``), then checks what can be verified mechanically:

- document structure: ``<html lang>``, non-empty ``<title>``, viewport meta, exactly one ``<h1>``;
- form controls have an accessible name (``<label for>``, wrapping label, ``aria-label`` or
  ``aria-labelledby``); images have ``alt``;
- placeholder copy in shipped pages (lorem ipsum, "It works!", test123, TODO/FIXME) and the
  design kit's stock sample brand/people (``--allow-kit-samples`` only for the kit itself);
- markup leaks: anything shaped like a flag, a supplied flag SHA-256, or challenge words
  ("flag", "vuln", "ctf", "exploit", "oracle", "manifest") in titles, meta, comments,
  ``data-*`` attributes or script text, and ``sourceMappingURL`` references;
- hardening hints (warnings): inline event handlers, inline scripts, third-party CDN assets.

This covers the mechanical part of the gate only. Responsive screenshots, interaction states,
keyboard journeys and contrast still need browser evidence (see references/12-app-design-craft.md
§8). Use the JSON report (``--out``) as gate evidence; do not paste raw flags into it.

Exit status: 0 = no errors, 1 = errors found, 2 = usage/fetch failure.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

FLAG_SHAPE_RE = re.compile(r"FLAG\{[^}\s]{8,}\}", re.IGNORECASE)
PLACEHOLDER_RE = re.compile(
    r"lorem ipsum|dolor sit amet|it works!|welcome to nginx|test123|asdf|\bfoo\b|\bTODO\b|\bFIXME\b",
    re.IGNORECASE,
)
TELL_RE = re.compile(r"\b(flag|vuln(?:erable)?|ctf|exploit|oracle|manifest|ground[_ -]?truth)\b", re.IGNORECASE)
SOURCE_MAP_RE = re.compile(r"sourceMappingURL\s*=", re.IGNORECASE)
KIT_SAMPLE_RE = re.compile(r"\bMeridian\b|Northwind Logistics|Dana Whitfield|Bluepeak Software|Marcus Okafor")
LABELLED_INPUT_TYPES_EXEMPT = {"hidden", "submit", "button", "reset", "image"}


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_lang: str | None = None
        self.title_parts: list[str] = []
        self.in_title = False
        self.has_viewport = False
        self.h1_count = 0
        self.label_for: set[str] = set()
        self.label_depth = 0
        self.controls: list[dict[str, Any]] = []
        self.images_missing_alt = 0
        self.inline_handlers: list[str] = []
        self.inline_scripts = 0
        self.external_assets: list[str] = []
        self.in_script = False
        self.script_has_src = False
        self.text_parts: list[str] = []
        self.comments: list[str] = []
        self.meta_values: list[str] = []
        self.data_attr_values: list[str] = []
        self.script_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        a = {k.lower(): (v or "") for k, v in attrs}
        for key, value in a.items():
            if key.startswith("on"):
                self.inline_handlers.append(f"<{tag} {key}>")
            if key.startswith("data-"):
                self.data_attr_values.append(f"{key}={value}")
        if tag == "html":
            self.html_lang = a.get("lang") or None
        elif tag == "title":
            self.in_title = True
        elif tag == "meta":
            if a.get("name", "").lower() == "viewport":
                self.has_viewport = True
            if a.get("content"):
                self.meta_values.append(a["content"])
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "label":
            self.label_depth += 1
            if a.get("for"):
                self.label_for.add(a["for"])
        elif tag in {"input", "select", "textarea"}:
            if tag == "input" and a.get("type", "text").lower() in LABELLED_INPUT_TYPES_EXEMPT:
                return
            self.controls.append({
                "tag": tag,
                "id": a.get("id"),
                "name": a.get("name"),
                "wrapped": self.label_depth > 0,
                "aria": bool(a.get("aria-label") or a.get("aria-labelledby") or a.get("title")),
            })
        elif tag == "img":
            if "alt" not in a:
                self.images_missing_alt += 1
            self._asset(a.get("src", ""))
        elif tag == "script":
            self.in_script = True
            self.script_has_src = bool(a.get("src"))
            if a.get("src"):
                self._asset(a["src"])
            else:
                self.inline_scripts += 1
        elif tag == "link" and a.get("href"):
            self._asset(a["href"])

    def handle_endtag(self, tag: str) -> None:
        if tag == "title":
            self.in_title = False
        elif tag == "label" and self.label_depth:
            self.label_depth -= 1
        elif tag == "script":
            self.in_script = False

    def handle_data(self, data: str) -> None:
        if self.in_title:
            self.title_parts.append(data)
        elif self.in_script:
            self.script_text.append(data)
        else:
            self.text_parts.append(data)

    def handle_comment(self, data: str) -> None:
        self.comments.append(data)

    def _asset(self, url: str) -> None:
        if url.startswith(("http://", "https://", "//")):
            self.external_assets.append(url)


def check_html(
    name: str,
    html: str,
    flag_hashes: set[str],
    local_hosts: set[str],
    allow_kit_samples: bool = False,
) -> dict[str, Any]:
    p = _PageParser()
    p.feed(html)
    errors: list[str] = []
    warnings: list[str] = []
    title = "".join(p.title_parts).strip()

    if not p.html_lang:
        errors.append("missing <html lang>")
    if not title:
        errors.append("missing or empty <title>")
    if not p.has_viewport:
        errors.append("missing viewport meta (responsive layout)")
    if p.h1_count != 1:
        errors.append(f"expected exactly one <h1>, found {p.h1_count}")
    for c in p.controls:
        if not (c["wrapped"] or c["aria"] or (c["id"] and c["id"] in p.label_for)):
            errors.append(f"unlabelled form control <{c['tag']} name={c['name']!r}>")
    if p.images_missing_alt:
        errors.append(f"{p.images_missing_alt} <img> without alt attribute")

    visible = " ".join(p.text_parts)
    for m in sorted({m.group(0).lower() for m in PLACEHOLDER_RE.finditer(visible + " " + title)}):
        errors.append(f"placeholder copy in page: {m!r}")
    if not allow_kit_samples:
        for m in sorted({m.group(0) for m in KIT_SAMPLE_RE.finditer(visible + " " + title)}):
            errors.append(f"stock design-kit sample content {m!r}; rebrand with the scenario's own data")

    leak_surfaces = {
        "title": [title],
        "meta": p.meta_values,
        "comment": p.comments,
        "data-attribute": p.data_attr_values,
        "script": p.script_text,
    }
    for surface, values in leak_surfaces.items():
        for value in values:
            if FLAG_SHAPE_RE.search(value):
                errors.append(f"flag-shaped value in {surface} (redacted)")
            for token in re.findall(r"[0-9A-Za-z{}_\-]{8,}", value):
                if hashlib.sha256(token.encode()).hexdigest() in flag_hashes:
                    errors.append(f"value matching a stored flag hash in {surface} (redacted)")
            if surface != "script":
                tell = TELL_RE.search(value)
                if tell:
                    errors.append(f"challenge-revealing word {tell.group(0)!r} in {surface}")
    if FLAG_SHAPE_RE.search(visible):
        errors.append("flag-shaped value in visible page text (redacted)")
    if SOURCE_MAP_RE.search(html):
        errors.append("sourceMappingURL reference shipped to the client")

    if p.inline_handlers:
        warnings.append(f"{len(p.inline_handlers)} inline event handler(s); prefer external scripts + CSP")
    if p.inline_scripts:
        warnings.append(f"{p.inline_scripts} inline <script> block(s); prefer external scripts + CSP")
    third_party = [u for u in p.external_assets if not any(h in u for h in local_hosts)]
    if third_party:
        warnings.append(f"{len(third_party)} third-party asset(s); pin and self-host for isolated labs")

    return {
        "page": name,
        "title": _redact_flag_values(title, flag_hashes),
        "errors": errors,
        "warnings": warnings,
    }


def _redact_flag_values(value: str, flag_hashes: set[str]) -> str:
    """Keep evidence safe even when the checker is reporting a page that already leaks."""

    value = FLAG_SHAPE_RE.sub("FLAG{<redacted>}", value)

    def replace_hashed(match: re.Match[str]) -> str:
        token = match.group(0)
        if hashlib.sha256(token.encode()).hexdigest() in flag_hashes:
            return "<redacted-flag-token>"
        return token

    return re.sub(r"[0-9A-Za-z{}_\-]{8,}", replace_hashed, value)


def _fetch(base: str, path: str, cookie: str | None) -> str:
    req = urllib.request.Request(base.rstrip("/") + path, headers={"User-Agent": "vwf-presentation-check"})
    if cookie:
        req.add_header("Cookie", cookie)
    with urllib.request.urlopen(req, timeout=15) as resp:  # noqa: S310 - lab target only
        return resp.read().decode("utf-8", errors="replace")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = parser.add_mutually_exclusive_group(required=True)
    src.add_argument("--url", help="base URL of the running lab target (local_isolated or authorized lab)")
    src.add_argument("--html-dir", type=Path, help="directory of saved/rendered .html files")
    parser.add_argument("--path", action="append", default=[], help="page path to fetch (repeatable)")
    parser.add_argument("--cookie", help="session cookie for authenticated pages (test account only)")
    parser.add_argument("--truth", type=Path, help="ground-truth manifest; its flag_sha256 values are scanned for")
    parser.add_argument("--out", type=Path, help="write the JSON evidence report here")
    parser.add_argument(
        "--allow-kit-samples",
        action="store_true",
        help="do not flag the design kit's sample brand/people (only for checking assets/design-kit itself)",
    )
    args = parser.parse_args(argv)

    flag_hashes: set[str] = set()
    if args.truth:
        truth = json.loads(args.truth.read_text(encoding="utf-8"))
        flag_hashes = {v["flag_sha256"] for v in truth.get("vulns", []) if v.get("flag_sha256")}

    pages: list[tuple[str, str]] = []
    local_hosts: set[str] = {"127.0.0.1", "localhost"}
    try:
        if args.url:
            if not args.path:
                parser.error("--url requires at least one --path")
            local_hosts.add(re.sub(r"^https?://", "", args.url).split("/")[0])
            for path in args.path:
                pages.append((path, _fetch(args.url, path, args.cookie)))
        else:
            files = sorted(args.html_dir.rglob("*.html"))
            if not files:
                print(f"no .html files under {args.html_dir}", file=sys.stderr)
                return 2
            pages = [(str(f.relative_to(args.html_dir)), f.read_text(encoding="utf-8")) for f in files]
    except (urllib.error.URLError, OSError) as exc:
        print(f"ERROR: cannot read pages: {exc}", file=sys.stderr)
        return 2

    results = [
        check_html(name, html, flag_hashes, local_hosts, args.allow_kit_samples) for name, html in pages
    ]
    total_errors = sum(len(r["errors"]) for r in results)
    report = {
        "gate": "presentation_quality",
        "scope": "static markup checks only; screenshots, states, keyboard and contrast need browser evidence",
        "pages_checked": len(results),
        "errors": total_errors,
        "warnings": sum(len(r["warnings"]) for r in results),
        "results": results,
    }
    for r in results:
        status = "OK" if not r["errors"] else f"FAILED ({len(r['errors'])})"
        print(f"{r['page']}: {status}")
        for e in r["errors"]:
            print(f"  - {e}")
        for w in r["warnings"]:
            print(f"  ~ {w}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return 1 if total_errors else 0


if __name__ == "__main__":
    raise SystemExit(main())
