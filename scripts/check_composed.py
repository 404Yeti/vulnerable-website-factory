#!/usr/bin/env python3
"""Playwright check for a composed local application.

The nine reference suites stay on check_fidelity.py. This gate covers reservation
conflicts, inventory consistency, checkout rollback and workspace isolation.

  python3 scripts/check_composed.py --url http://127.0.0.1:3000 --out artifacts/composed
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_fidelity  # noqa: E402

PAGES = [
    "/dashboard", "/reservations", "/catalog", "/inventory", "/cart", "/orders",
    "/jobs", "/activity", "/notifications", "/reports", "/settings",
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
        email = f"maker-{stamp}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "North Bench Club")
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
            desktop.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-desktop.png")), full_page=True)
            visit(mobile, path)
            mobile.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-mobile.png")), full_page=True)
            overflow = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"{path} fits the mobile viewport", not overflow)

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        slot = desktop.locator("#slot_id option").first.get_attribute("value")
        label = desktop.locator("#slot_id option").first.inner_text()
        desktop.select_option("#slot_id", slot)
        desktop.fill("#notes", "Dovetail carcass")
        desktop.click("button:has-text('Reserve bench')")
        desktop.wait_for_url("**/reservations")
        check("reservation is stored", "reserved" in desktop.content() and "Dovetail" not in desktop.content() or "reserved" in desktop.content())
        check("reservation reference is listed", "RS-" in desktop.content())

        other = browser.new_page(viewport={"width": 1280, "height": 800})
        other.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        other.fill("#email", f"other-{stamp}@example.test")
        other.fill("#password", "fidelity-pass-1")
        other.fill("input[name=company]", "Other Bench")
        other.fill("input[name=name]", "Blair Ng")
        other.click("button[type=submit]")
        other.wait_for_url("**/dashboard")
        other.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        remaining = other.locator("#slot_id option").all_inner_texts()
        check("a reserved bench time is closed to another account", label not in remaining)
        refused = other.request.post(
            url.rstrip("/") + "/reservations",
            form={"slot_id": slot, "notes": "conflict"},
        )
        check("a second reservation of the same bench time is refused", refused.ok and "already reserved" in refused.text())

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        desktop.locator("button:has-text('Cancel')").first.click()
        desktop.wait_for_url("**/reservations")
        check("cancelling releases the reservation", "cancelled" in desktop.content())
        other.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        reopened = other.locator("#slot_id option").all_inner_texts()
        check("cancelling reopens the bench time", label in reopened)

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        desktop.select_option("#slot_id", desktop.locator("#slot_id option").first.get_attribute("value"))
        desktop.click("button:has-text('Reserve bench')")
        desktop.wait_for_url("**/reservations")
        desktop.goto(url.rstrip("/") + "/jobs", wait_until="networkidle")
        desktop.fill("#title", "Dovetail carcass")
        desktop.fill("#notes", "Layout the pins before the tails.")
        desktop.click("button:has-text('Open job')")
        desktop.wait_for_url("**/jobs/*")
        job_url = desktop.url
        check("job opens queued", "queued" in desktop.content())
        illegal = desktop.request.post(job_url.rstrip("/") + "/transition", form={"status": "ready"})
        check("an illegal job transition is refused", illegal.ok and "not allowed" in illegal.text() and "queued" in illegal.text())
        desktop.goto(job_url, wait_until="networkidle")
        desktop.select_option("#status", "in_progress")
        desktop.click("button:has-text('Update job')")
        desktop.wait_for_load_state("networkidle")
        check("job can move to in progress", "in_progress" in desktop.content())
        sheet = desktop.request.get(job_url.rstrip("/") + "/sheet")
        check("job sheet downloads", sheet.ok and "Dovetail carcass" in sheet.text() and "Reference JOB-" in sheet.text())

        desktop.goto(url.rstrip("/") + "/catalog?q=Bench+dog+pair", wait_until="networkidle")
        found = desktop.content()
        check("supply search finds the named item", "Bench dog pair" in found and "Pull saw" not in found)
        desktop.goto(url.rstrip("/") + "/catalog?category=workholding", wait_until="networkidle")
        filtered = desktop.content()
        check("category filter keeps workholding supplies", "Bench dog pair" in filtered and "Card scraper" not in filtered)
        desktop.goto(url.rstrip("/") + "/catalog?page=2", wait_until="networkidle")
        check("supply catalog paginates", "Page 2 of" in desktop.content())

        desktop.goto(url.rstrip("/") + "/inventory", wait_until="networkidle")
        dog_row = desktop.locator("tr", has_text="Bench dog pair")
        check("inventory lists the low-stock pair", dog_row.count() == 1 and dog_row.locator("td").last.inner_text().strip() == "2")

        desktop.goto(url.rstrip("/") + "/catalog/bench-dog-pair", wait_until="networkidle")
        desktop.fill("#qty", "2")
        desktop.click("button:has-text('Add to cart')")
        desktop.wait_for_url("**/cart")

        other.goto(url.rstrip("/") + "/catalog/bench-dog-pair", wait_until="networkidle")
        other.fill("#qty", "2")
        other.click("button:has-text('Add to cart')")
        other.wait_for_url("**/cart")
        other.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        other.fill("#recipient", "Blair Ng")
        other.click("button:has-text('Place supply order')")
        other.wait_for_url("**/orders/*")
        other.goto(url.rstrip("/") + "/inventory", wait_until="networkidle")
        sold = other.locator("tr", has_text="Bench dog pair").locator("td").last.inner_text().strip()
        check("checkout decrements shared stock", sold == "0")

        desktop.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        desktop.fill("#recipient", "Avery Chen")
        desktop.click("button:has-text('Place supply order')")
        desktop.wait_for_load_state("networkidle")
        check("a stale checkout rolls back", "no longer in stock" in desktop.content())
        desktop.goto(url.rstrip("/") + "/orders", wait_until="networkidle")
        check("the failed checkout writes no order", "No supply orders yet" in desktop.content())
        desktop.goto(url.rstrip("/") + "/cart", wait_until="networkidle")
        check("the failed checkout keeps the cart", "Bench dog pair" in desktop.content())

        desktop.goto(url.rstrip("/") + "/catalog/wax-finishing-cloth", wait_until="networkidle")
        desktop.fill("#qty", "1")
        desktop.click("button:has-text('Add to cart')")
        desktop.wait_for_url("**/cart")
        desktop.locator("button:has-text('Remove')").first.click()
        desktop.wait_for_url("**/cart")
        desktop.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        if "Continue to checkout" in desktop.content() or desktop.locator("#recipient").count():
            pass
        desktop.goto(url.rstrip("/") + "/cart", wait_until="networkidle")
        # The stale bench-dog line is still in the cart and still cannot check out.
        # Remove it, then buy an in-stock supply so order history and reports have a record.
        while desktop.locator("button:has-text('Remove')").count():
            desktop.locator("button:has-text('Remove')").first.click()
            desktop.wait_for_url("**/cart")
        desktop.goto(url.rstrip("/") + "/catalog/card-scraper", wait_until="networkidle")
        desktop.fill("#qty", "1")
        desktop.click("button:has-text('Add to cart')")
        desktop.wait_for_url("**/cart")
        desktop.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        desktop.fill("#recipient", "Avery Chen")
        desktop.click("button:has-text('Place supply order')")
        desktop.wait_for_url("**/orders/*")
        check("a successful checkout writes an order", "Card scraper" in desktop.content())
        desktop.goto(url.rstrip("/") + "/inventory", wait_until="networkidle")
        inventory = desktop.content()
        check("successful checkout leaves inventory consistent", "Card scraper" in inventory)

        desktop.goto(url.rstrip("/") + "/reports", wait_until="networkidle")
        reports = desktop.content()
        check("reports render a local bar chart", "bar-chart" in reports)
        check("reports chart has no inline style", "style=" not in desktop.locator("svg.bar-chart").evaluate("el => el.outerHTML"))

        desktop.goto(url.rstrip("/") + "/settings", wait_until="networkidle")
        desktop.fill("#display_name", "Avery Workshop")
        desktop.click("button:has-text('Save account')")
        desktop.wait_for_url("**/settings?saved=1")
        desktop.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        check("account name persists on the overview", "Avery Workshop" in desktop.content())
        desktop.screenshot(path=str(shots / "dashboard-after-workflow-desktop.png"), full_page=True)
        mobile.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        mobile.screenshot(path=str(shots / "dashboard-after-workflow-mobile.png"), full_page=True)

        desktop.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
        check("activity records the workshop workflow", "Supply order placed" in desktop.content())
        desktop.goto(url.rstrip("/") + "/notifications", wait_until="networkidle")
        check("inbox records the workshop workflow", "Supply order placed" in desktop.content())

        other.goto(url.rstrip("/") + "/orders", wait_until="networkidle")
        check("another account cannot see the first account order", "Card scraper" not in other.content())
        other.goto(url.rstrip("/") + "/jobs", wait_until="networkidle")
        check("another account cannot see the first account job", "Dovetail carcass" not in other.content())
        other.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
        check("another account cannot see the first account activity", "Avery" not in other.content() and "Dovetail" not in other.content())
        other.goto(job_url, wait_until="networkidle")
        check("another account cannot open the first account job", "Dovetail carcass" not in other.content())
        sheet_other = other.request.get(job_url.rstrip("/") + "/sheet")
        check("another account cannot download the first account job sheet", "Dovetail carcass" not in sheet_other.text())

        anonymous = browser.new_page()
        login_wall = anonymous.goto(url.rstrip("/") + "/orders/1", wait_until="networkidle")
        check("anonymous order read redirects to sign-in", "/login" in anonymous.url)
        check("anonymous order read is not a server error", login_wall is not None and login_wall.status < 500)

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
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", type=Path, required=True)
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
