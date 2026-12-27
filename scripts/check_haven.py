#!/usr/bin/env python3
"""Playwright check for the composed Haven Studios reservation portal."""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_fidelity  # noqa: E402

PAGES = [
    "/dashboard", "/reservations", "/documents", "/activity",
    "/notifications", "/reports", "/settings",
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

    launch = {"headless": True}
    chrome = check_fidelity.chrome_path()
    if chrome:
        launch["executable_path"] = chrome

    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(**launch)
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

        stamp = int(time.time())
        email = f"member-{stamp}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "Haven Member")
        desktop.fill("input[name=name]", "Avery Chen")
        desktop.click("button[type=submit]")
        desktop.wait_for_url("**/dashboard")
        mobile.goto(url.rstrip("/") + "/login", wait_until="networkidle")
        mobile.fill("#email", email)
        mobile.fill("#password", "fidelity-pass-1")
        mobile.click("button[type=submit]")
        mobile.wait_for_url("**/dashboard")

        for path in PAGES:
            body = visit(desktop, path)
            check(f"{path} has a heading", "<h1>" in body)
            check(f"{path} has no placeholder", "lorem" not in body.lower() and "TODO" not in body)
            check(f"{path} does not expose a flag", "FLAG{" not in body)
            check(f"{path} omits commerce navigation", "/cart" not in body and "/catalog" not in body)
            desktop.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-desktop.png")), full_page=True)
            visit(mobile, path)
            mobile.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-mobile.png")), full_page=True)
            overflow = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"{path} fits the mobile viewport", not overflow)

        for omitted in ("/catalog", "/cart", "/inventory", "/checkout", "/orders", "/jobs", "/rentals"):
            response = desktop.goto(url.rstrip("/") + omitted, wait_until="networkidle")
            check(f"{omitted} is omitted", response is not None and response.status == 404)

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        slot = desktop.locator("#slot_id option").first.get_attribute("value")
        label = desktop.locator("#slot_id option").first.inner_text()
        desktop.select_option("#slot_id", slot)
        desktop.click("button:has-text('Reserve session')")
        desktop.wait_for_url("**/reservations")
        check("session reference is listed", "RS-" in desktop.content())

        other = browser.new_page(viewport={"width": 1280, "height": 800})
        other.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        other.fill("#email", f"other-member-{stamp}@example.test")
        other.fill("#password", "fidelity-pass-1")
        other.fill("input[name=company]", "Other Member")
        other.fill("input[name=name]", "Blair Ng")
        other.click("button[type=submit]")
        other.wait_for_url("**/dashboard")
        other.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        check("a reserved studio session is closed to another account", label not in other.locator("#slot_id option").all_inner_texts())
        refused = other.request.post(url.rstrip("/") + "/reservations", form={"slot_id": slot, "notes": "conflict"})
        check("a second reservation of the same session is refused", "already reserved" in refused.text())

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        desktop.locator("button:has-text('Cancel')").first.click()
        desktop.wait_for_url("**/reservations")
        check("cancelling releases the session", "cancelled" in desktop.content())
        cancelled = desktop.request.post(url.rstrip("/") + "/reservations/1/cancel", form={})
        check("cancelling an already cancelled session is refused", "cannot be cancelled" in cancelled.text())

        desktop.goto(url.rstrip("/") + "/documents", wait_until="networkidle")
        check("member papers are listed", "House rules" in desktop.content())
        paper_href = desktop.locator("a[href^='/documents/']").first.get_attribute("href")
        paper = desktop.request.get(url.rstrip("/") + paper_href + "/download")
        check("member paper downloads", paper.ok and "Reference HVN-" in paper.text())

        desktop.goto(url.rstrip("/") + "/reports", wait_until="networkidle")
        check("reports render a local bar chart", "bar-chart" in desktop.content())
        check("reports chart has no inline style", "style=" not in desktop.locator("svg.bar-chart").evaluate("el => el.outerHTML"))

        desktop.goto(url.rstrip("/") + "/settings", wait_until="networkidle")
        desktop.fill("#display_name", "Avery Haven")
        desktop.click("button:has-text('Save profile')")
        desktop.wait_for_url("**/settings?saved=1")
        desktop.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        check("profile name persists on the home page", "Avery Haven" in desktop.content())
        desktop.screenshot(path=str(shots / "dashboard-after-workflow-desktop.png"), full_page=True)
        mobile.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        mobile.screenshot(path=str(shots / "dashboard-after-workflow-mobile.png"), full_page=True)

        desktop.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
        check("activity records the session workflow", "Studio session reserved" in desktop.content())

        other.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
        check("another account cannot see the first account journal", "Avery" not in other.content() and "Daylight" not in other.content())
        other_paper = other.request.get(url.rstrip("/") + paper_href + "/download")
        check("another account cannot download the first account paper", other_paper.status == 404)

        anonymous = browser.new_page()
        login_wall = anonymous.goto(url.rstrip("/") + "/documents/1", wait_until="networkidle")
        check("anonymous paper read redirects to sign-in", "/login" in anonymous.url)
        check("anonymous paper read is not a server error", login_wall is not None and login_wall.status < 500)
        browser.close()

    report = {
        "passed": not failures,
        "failures": failures,
        "seconds": round(time.monotonic() - started, 2),
        "screenshots": sorted(path.name for path in shots.glob("*.png")),
    }
    (out / "fidelity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    report = run(args.url, args.out)
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
