#!/usr/bin/env python3
"""Playwright check for the composed Atlas Equipment rental portal."""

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
    "/rentals", "/documents", "/activity", "/notifications", "/reports", "/settings",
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
        email = f"yard-{stamp}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "North Yard")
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
        desktop.click("button:has-text('Reserve window')")
        desktop.wait_for_url("**/reservations")
        check("reservation reference is listed", "RS-" in desktop.content())

        other = browser.new_page(viewport={"width": 1280, "height": 800})
        other.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        other.fill("#email", f"other-yard-{stamp}@example.test")
        other.fill("#password", "fidelity-pass-1")
        other.fill("input[name=company]", "Other Yard")
        other.fill("input[name=name]", "Blair Ng")
        other.click("button[type=submit]")
        other.wait_for_url("**/dashboard")
        other.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        check("a reserved unit window is closed to another account", label not in other.locator("#slot_id option").all_inner_texts())
        refused = other.request.post(url.rstrip("/") + "/reservations", form={"slot_id": slot, "notes": "conflict"})
        check("a second reservation of the same unit window is refused", "already reserved" in refused.text())

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        desktop.locator("button:has-text('Cancel')").first.click()
        desktop.wait_for_url("**/reservations")
        check("cancelling releases the reservation", "cancelled" in desktop.content())

        desktop.goto(url.rstrip("/") + "/reservations", wait_until="networkidle")
        desktop.select_option("#slot_id", desktop.locator("#slot_id option").first.get_attribute("value"))
        desktop.click("button:has-text('Reserve window')")
        desktop.wait_for_url("**/reservations")
        desktop.goto(url.rstrip("/") + "/rentals", wait_until="networkidle")
        desktop.fill("#title", "North cut")
        desktop.fill("#notes", "Dispatch the excavator after the banksman check.")
        desktop.click("button:has-text('Open rental')")
        desktop.wait_for_url("**/rentals/*")
        rental_url = desktop.url
        check("rental opens requested", "requested" in desktop.content())
        illegal = desktop.request.post(rental_url.rstrip("/") + "/transition", form={"status": "dispatched"})
        check("an illegal rental transition is refused", "not allowed" in illegal.text() and "requested" in illegal.text())
        desktop.goto(rental_url, wait_until="networkidle")
        desktop.select_option("#status", "confirmed")
        desktop.click("button:has-text('Update rental')")
        desktop.wait_for_load_state("networkidle")
        check("rental can move to confirmed", "confirmed" in desktop.content())
        agreement = desktop.request.get(rental_url.rstrip("/") + "/agreement")
        check("rental agreement downloads", agreement.ok and "North cut" in agreement.text() and "Reference RN-" in agreement.text())

        desktop.goto(url.rstrip("/") + "/documents", wait_until="networkidle")
        check("yard documents are listed", "Yard safety brief" in desktop.content())
        paper_href = desktop.locator("a[href^='/documents/']").first.get_attribute("href")
        desktop.goto(url.rstrip("/") + paper_href, wait_until="networkidle")
        paper = desktop.request.get(url.rstrip("/") + paper_href + "/download")
        check("yard document downloads", paper.ok and "Reference ATL-" in paper.text())

        desktop.goto(url.rstrip("/") + "/catalog?q=Plate+compactor", wait_until="networkidle")
        check("fleet search finds the named unit", "Plate compactor" in desktop.content() and "Skid steer" not in desktop.content())
        desktop.goto(url.rstrip("/") + "/catalog?page=2", wait_until="networkidle")
        check("fleet catalog paginates", "Page 2 of" in desktop.content())

        desktop.goto(url.rstrip("/") + "/catalog/site-generator", wait_until="networkidle")
        desktop.fill("#qty", "1")
        desktop.click("button:has-text('Hold unit')")
        desktop.wait_for_url("**/cart")
        other.goto(url.rstrip("/") + "/catalog/site-generator", wait_until="networkidle")
        other.fill("#qty", "1")
        other.click("button:has-text('Hold unit')")
        other.wait_for_url("**/cart")
        other.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        other.fill("#recipient", "Blair Ng")
        other.click("button:has-text('Place rental checkout')")
        other.wait_for_url("**/orders/*")
        other.goto(url.rstrip("/") + "/inventory", wait_until="networkidle")
        sold = other.locator("tr", has_text="Site generator").locator("td").last.inner_text().strip()
        check("checkout decrements shared stock", sold == "0")

        desktop.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        desktop.fill("#recipient", "Avery Chen")
        desktop.click("button:has-text('Place rental checkout')")
        desktop.wait_for_load_state("networkidle")
        check("a stale checkout rolls back", "no longer available" in desktop.content())
        desktop.goto(url.rstrip("/") + "/orders", wait_until="networkidle")
        check("the failed checkout writes no order", "No rental checkouts yet" in desktop.content())

        desktop.goto(url.rstrip("/") + "/cart", wait_until="networkidle")
        while desktop.locator("button:has-text('Release')").count():
            desktop.locator("button:has-text('Release')").first.click()
            desktop.wait_for_url("**/cart")
        desktop.goto(url.rstrip("/") + "/catalog/plate-compactor", wait_until="networkidle")
        desktop.fill("#qty", "3")
        desktop.click("button:has-text('Hold unit')")
        desktop.wait_for_url("**/cart")
        desktop.goto(url.rstrip("/") + "/checkout", wait_until="networkidle")
        desktop.fill("#recipient", "Avery Chen")
        desktop.click("button:has-text('Place rental checkout')")
        desktop.wait_for_url("**/orders/*")
        check("tier checkout writes the quantity rate", "$75.00" in desktop.content() and "Plate compactor" in desktop.content())

        desktop.goto(url.rstrip("/") + "/reports", wait_until="networkidle")
        check("reports render a local bar chart", "bar-chart" in desktop.content())
        check("reports chart has no inline style", "style=" not in desktop.locator("svg.bar-chart").evaluate("el => el.outerHTML"))

        desktop.goto(url.rstrip("/") + "/settings", wait_until="networkidle")
        desktop.fill("#display_name", "Avery Yard")
        desktop.click("button:has-text('Save account')")
        desktop.wait_for_url("**/settings?saved=1")
        desktop.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        check("account name persists on the overview", "Avery Yard" in desktop.content())
        desktop.screenshot(path=str(shots / "dashboard-after-workflow-desktop.png"), full_page=True)
        mobile.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        mobile.screenshot(path=str(shots / "dashboard-after-workflow-mobile.png"), full_page=True)

        desktop.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
        check("activity records the rental workflow", "Rental checkout placed" in desktop.content())

        other.goto(url.rstrip("/") + "/orders", wait_until="networkidle")
        check("another account cannot see the first account checkout", "Plate compactor" not in other.content())
        other.goto(rental_url, wait_until="networkidle")
        check("another account cannot open the first account rental", "North cut" not in other.content())
        other_paper = other.request.get(url.rstrip("/") + paper_href + "/download")
        check("another account cannot download the first account document", other_paper.status == 404)

        anonymous = browser.new_page()
        login_wall = anonymous.goto(url.rstrip("/") + "/orders/1", wait_until="networkidle")
        check("anonymous checkout read redirects to sign-in", "/login" in anonymous.url)
        check("anonymous checkout read is not a server error", login_wall is not None and login_wall.status < 500)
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
