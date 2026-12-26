#!/usr/bin/env python3
"""Playwright functional check and screenshots for a generated banking lab.

The lab must already be running. This gate does not replace check_lab.py or verify_lab.py.

  python3 scripts/check_fidelity.py --url http://127.0.0.1:3000 --out artifacts/fidelity
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

PAGES = [
    "/overview", "/accounts", "/payees", "/transfers", "/statements",
    "/activity", "/notifications", "/settings",
]


def run(url: str, out: Path) -> dict:
    from playwright.sync_api import sync_playwright

    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screenshots"
    shots.mkdir(exist_ok=True)
    failures: list[str] = []
    started = time.monotonic()

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(executable_path="/usr/local/bin/google-chrome", headless=True)
        desktop = browser.new_page(viewport={"width": 1280, "height": 800})
        mobile = browser.new_page(viewport={"width": 390, "height": 844})

        def visit(page, path: str) -> str:
            response = page.goto(url.rstrip("/") + path, wait_until="networkidle")
            check(f"{path} responds", response is not None and response.ok)
            return page.content()

        visit(desktop, "/")
        desktop.screenshot(path=str(shots / "landing-desktop.png"), full_page=True)
        visit(mobile, "/")
        mobile.screenshot(path=str(shots / "landing-mobile.png"), full_page=True)

        email = f"fidelity-{int(time.time())}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "Fidelity Workshop")
        desktop.fill("input[name=name]", "Avery Chen")
        desktop.click("button[type=submit]")
        desktop.wait_for_url("**/overview")
        mobile.goto(url.rstrip("/") + "/login", wait_until="networkidle")
        mobile.fill("#email", email)
        mobile.fill("#password", "fidelity-pass-1")
        mobile.click("button[type=submit]")
        mobile.wait_for_url("**/overview")

        for path in PAGES:
            body = visit(desktop, path)
            check(f"{path} has a heading", "<h1>" in body)
            check(f"{path} has no placeholder", "lorem" not in body.lower() and "TODO" not in body)
            desktop.screenshot(path=str(shots / (path.strip("/") + "-desktop.png")), full_page=True)
            visit(mobile, path)
            mobile.screenshot(path=str(shots / (path.strip("/") + "-mobile.png")), full_page=True)
            overflow = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"{path} fits the mobile viewport", not overflow)

        desktop.goto(url.rstrip("/") + "/accounts?q=Payroll", wait_until="networkidle")
        check("account search finds Payroll", "Payroll" in desktop.content() and "Operating" not in desktop.locator("table").inner_text())
        desktop.goto(url.rstrip("/") + "/accounts?kind=savings", wait_until="networkidle")
        savings = desktop.locator("table").inner_text()
        check("account filter keeps savings", "Tax reserve" in savings and "Payroll" not in savings)

        desktop.goto(url.rstrip("/") + "/payees?page=2", wait_until="networkidle")
        check("payee pagination reaches page 2", "Page 2 of" in desktop.content())

        desktop.goto(url.rstrip("/") + "/overview", wait_until="networkidle")
        before = desktop.locator(".bank-metrics strong").first.inner_text()
        desktop.goto(url.rstrip("/") + "/payees", wait_until="networkidle")
        desktop.fill("input[name=name]", "Northwharf Chandlery")
        desktop.fill("input[name=bank]", "Harbour Mutual")
        desktop.fill("input[name=account_number]", "88123456")
        desktop.click("form.bank-form button[type=submit]")
        desktop.wait_for_url("**/payees")
        desktop.goto(url.rstrip("/") + "/payees?q=Chandlery", wait_until="networkidle")
        check("new payee is listed", "Northwharf Chandlery" in desktop.content())

        desktop.goto(url.rstrip("/") + "/transfers", wait_until="networkidle")
        desktop.select_option("select[name=payee_id]", label="Northwharf Chandlery")
        desktop.fill("input[name=amount]", "25.00")
        desktop.fill("input[name=memo]", "April rope order")
        desktop.click("form.bank-form button[type=submit]")
        desktop.wait_for_url("**/transfers")
        desktop.click("button:has-text('Confirm')")
        desktop.wait_for_url("**/transfers")
        check("transfer settles", "settled" in desktop.content())

        desktop.goto(url.rstrip("/") + "/overview", wait_until="networkidle")
        after = desktop.locator(".bank-metrics strong").first.inner_text()
        check("overview balance changes after settlement", before != after)
        check("settlement appears in activity", "Settled a transfer" in desktop.goto(url.rstrip("/") + "/activity").text())

        desktop.goto(url.rstrip("/") + "/settings", wait_until="networkidle")
        desktop.fill("input[name=display_name]", "Fidelity Treasury")
        desktop.click("form.bank-form button[type=submit]")
        desktop.wait_for_url("**/settings?saved=1")
        desktop.goto(url.rstrip("/") + "/overview", wait_until="networkidle")
        check("settings persist on the overview", "Fidelity Treasury" in desktop.content())

        desktop.goto(url.rstrip("/") + "/accounts", wait_until="networkidle")
        desktop.click("table a")
        desktop.wait_for_selector("h1")
        check("account detail shows ledger lines", "Card settlement" in desktop.content() or "Supplier payment" in desktop.content())

        browser.close()

    report = {
        "passed": not failures,
        "failures": failures,
        "seconds": round(time.monotonic() - started, 2),
        "screenshots": sorted(p.name for p in shots.glob("*.png")),
    }
    (out / "fidelity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lab", type=Path, help="accepted so the build prompt can name the lab; the URL is required")
    args = parser.parse_args(argv)
    try:
        report = run(args.url, args.out)
    except ImportError:
        print("error: playwright is not installed", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
