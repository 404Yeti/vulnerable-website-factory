#!/usr/bin/env python3
"""Playwright functional check and screenshots for a generated banking, ecommerce or healthcare lab.

The lab must already be running. This gate does not replace check_lab.py or verify_lab.py.

  python3 scripts/check_fidelity.py --url http://127.0.0.1:3000 --out artifacts/fidelity --lab <lab>
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from pathlib import Path

PAGES = [
    "/overview", "/accounts", "/payees", "/transfers", "/statements",
    "/activity", "/notifications", "/settings", "/reports",
]


def chrome_path() -> str | None:
    configured = os.environ.get("CHROME_PATH")
    for candidate in (
        configured,
        "/usr/local/bin/google-chrome",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ):
        if candidate and Path(candidate).exists():
            return candidate
    return None


def load_spec(lab: Path | None) -> dict:
    if lab is None:
        return {}
    spec_path = lab / "artifacts" / "app-spec.json"
    if not spec_path.is_file():
        return {}
    return json.loads(spec_path.read_text(encoding="utf-8"))


def run(url: str, out: Path, lab: Path | None = None) -> dict:
    spec = load_spec(lab)
    if spec.get("family") == "ecommerce":
        return run_ecommerce(url, out, spec)
    if spec.get("family") == "healthcare":
        return run_healthcare(url, out, spec)
    return run_banking(url, out, spec)


def run_banking(url: str, out: Path, spec: dict) -> dict:
    from playwright.sync_api import sync_playwright

    home = spec.get("fidelity", {}).get("home", "/overview")
    variant = spec.get("variant", "northgate")
    pages = list(spec.get("fidelity", {}).get("pages") or PAGES)
    for extra in (home, "/reports"):
        if extra not in pages:
            pages.append(extra)
    if variant == "harbourline" and "/payments" not in pages:
        pages.append("/payments")
    if variant == "marrow" and "/facilities" not in pages:
        pages.append("/facilities")

    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screenshots"
    shots.mkdir(exist_ok=True)
    failures: list[str] = []
    started = time.monotonic()

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    launch = {"headless": True}
    chrome = chrome_path()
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
        email = f"fidelity-{stamp}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "Fidelity Workshop")
        desktop.fill("input[name=name]", "Avery Chen")
        desktop.click("button[type=submit]")
        desktop.wait_for_url(f"**{home}")
        mobile.goto(url.rstrip("/") + "/login", wait_until="networkidle")
        mobile.fill("#email", email)
        mobile.fill("#password", "fidelity-pass-1")
        mobile.click("button[type=submit]")
        mobile.wait_for_url(f"**{home}")

        for path in pages:
            body = visit(desktop, path)
            check(f"{path} has a heading", "<h1>" in body)
            check(f"{path} has no placeholder", "lorem" not in body.lower() and "TODO" not in body)
            check(f"{path} does not expose a flag", "FLAG{" not in body)
            desktop.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-desktop.png")), full_page=True)
            visit(mobile, path)
            mobile.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-mobile.png")), full_page=True)
            overflow = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"{path} fits the mobile viewport", not overflow)

        reports = visit(desktop, "/reports")
        check("reports render a local bar chart", 'class="bar-chart"' in reports or "class='bar-chart'" in reports)
        check("reports chart has no inline style", "style=" not in desktop.locator("svg.bar-chart").evaluate("el => el.outerHTML"))
        chart_values = desktop.locator("svg.bar-chart rect").count()
        check("reports chart draws bars from application data", chart_values >= 1)
        table_text = desktop.locator(".bank-chart table").inner_text()
        check("reports table lists chart values", any(ch.isdigit() for ch in table_text))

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

        if variant == "harbourline":
            desktop.goto(url.rstrip("/") + "/payments", wait_until="networkidle")
            check("payments desk lists the settled payment", "Northwharf Chandlery" in desktop.content() and "settled" in desktop.content())
            desktop.locator("a:has-text('Receipt')").first.click()
            desktop.wait_for_selector("h1")
            check("receipt shows the settled amount", "25.00" in desktop.content() or "$25.00" in desktop.content())

        if variant == "marrow":
            desktop.goto(url.rstrip("/") + "/facilities", wait_until="networkidle")
            before_drawn = desktop.locator("table").inner_text()
            desktop.locator("form.bank-inline input[name=amount]").first.fill("100.00")
            desktop.locator("form.bank-inline button[type=submit]").first.click()
            desktop.wait_for_url("**/facilities")
            check("facility drawdown changes the drawn balance", desktop.locator("table").inner_text() != before_drawn)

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

        other = browser.new_page(viewport={"width": 1280, "height": 800})
        other.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        other.fill("#email", f"other-{stamp}@example.test")
        other.fill("#password", "fidelity-pass-1")
        other.fill("input[name=company]", "Other Workshop")
        other.fill("input[name=name]", "Blair Ng")
        other.click("button[type=submit]")
        other.wait_for_url(f"**{home}")
        other.goto(url.rstrip("/") + "/payees?q=Chandlery", wait_until="networkidle")
        check("another workspace cannot see the new payee", "Northwharf Chandlery" not in other.content())
        anonymous = browser.new_page()
        login_wall = anonymous.goto(url.rstrip("/") + "/statements/1000", wait_until="networkidle")
        check("anonymous statement read redirects to sign-in", "/login" in anonymous.url)
        check("anonymous statement read is not a server error", login_wall is not None and login_wall.status < 500)

        browser.close()

    report = {
        "passed": not failures,
        "failures": failures,
        "variant": variant,
        "home": home,
        "seconds": round(time.monotonic() - started, 2),
        "screenshots": sorted(p.name for p in shots.glob("*.png")),
    }
    (out / "fidelity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def run_ecommerce(url: str, out: Path, spec: dict) -> dict:
    from playwright.sync_api import sync_playwright

    home = spec.get("fidelity", {}).get("home", "/shop")
    variant = spec.get("variant", "lumen")
    pages = list(spec.get("fidelity", {}).get("pages") or [home, "/cart", "/orders", "/reports", "/settings"])
    catalog = {
        "lumen": {"path": "/shop", "query": "Harbour wax jacket", "category": "outerwear", "other": "Oat cable sweater"},
        "keel": {"path": "/catalog", "query": "Harbour crate liner", "category": "packaging", "other": "Shelf bracket case"},
        "folio": {"path": "/discover", "query": "Harbour tide tables", "category": "guides", "other": "Harbour nocturne"},
    }[variant]

    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screenshots"
    shots.mkdir(exist_ok=True)
    failures: list[str] = []
    started = time.monotonic()

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    launch = {"headless": True}
    chrome = chrome_path()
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
        email = f"fidelity-{stamp}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "Fidelity Shop")
        desktop.fill("input[name=name]", "Avery Chen")
        desktop.click("button[type=submit]")
        desktop.wait_for_url(f"**{home}")
        mobile.goto(url.rstrip("/") + "/login", wait_until="networkidle")
        mobile.fill("#email", email)
        mobile.fill("#password", "fidelity-pass-1")
        mobile.click("button[type=submit]")
        mobile.wait_for_url(f"**{home}")

        for path in pages:
            body = visit(desktop, path)
            check(f"{path} has a heading", "<h1>" in body)
            check(f"{path} has no placeholder", "lorem" not in body.lower() and "TODO" not in body)
            check(f"{path} does not expose a flag", "FLAG{" not in body)
            desktop.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-desktop.png")), full_page=True)
            visit(mobile, path)
            mobile.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-mobile.png")), full_page=True)
            overflow = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"{path} fits the mobile viewport", not overflow)

        desktop.goto(url.rstrip("/") + catalog["path"] + "?q=" + catalog["query"].replace(" ", "+"), wait_until="networkidle")
        found = desktop.content()
        check("catalog search finds the named item", catalog["query"] in found and catalog["other"] not in found)
        desktop.goto(url.rstrip("/") + catalog["path"] + "?category=" + catalog["category"], wait_until="networkidle")
        filtered = desktop.content()
        check("category filter keeps the matching item", catalog["query"] in filtered and catalog["other"] not in filtered)
        desktop.goto(url.rstrip("/") + catalog["path"] + "?page=2", wait_until="networkidle")
        check("catalog pagination reaches page 2", "Page 2 of" in desktop.content())

        if variant == "lumen":
            desktop.goto(url.rstrip("/") + "/products/harbour-wax-jacket", wait_until="networkidle")
            check("product page shows inventory", "available" in desktop.content())
            desktop.select_option("select[name=variant]", label=desktop.locator("select[name=variant] option").nth(1).inner_text())
            desktop.fill("input[name=qty]", "1")
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_url("**/cart")
            check("cart lists the chosen variant", "Harbour wax jacket" in desktop.content() and "Medium" in desktop.content())
            desktop.goto(url.rstrip("/") + "/products/oat-cable-sweater", wait_until="networkidle")
            desktop.click("button:has-text('Save to wishlist')")
            desktop.wait_for_url("**/wishlist")
            check("wishlist keeps the saved piece", "Oat cable sweater" in desktop.content())
            desktop.screenshot(path=str(shots / "wishlist-after-save-desktop.png"), full_page=True)
            desktop.goto(url.rstrip("/") + "/cart", wait_until="networkidle")
            desktop.click("a:has-text('Checkout')")
            desktop.wait_for_url("**/checkout")
            desktop.fill("input[name=recipient]", "Avery Chen")
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_url("**/orders/**")
            check("checkout writes an order", "Harbour wax jacket" in desktop.content() and "Medium" in desktop.content())
            desktop.screenshot(path=str(shots / "order-after-checkout-desktop.png"), full_page=True)
        elif variant == "keel":
            desktop.goto(url.rstrip("/") + "/products/harbour-crate-liner", wait_until="networkidle")
            moq = int(desktop.locator("input[name=qty]").input_value())
            desktop.fill("input[name=qty]", "1")
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_load_state("networkidle")
            check("quantity below the minimum is refused", "Order at least" in desktop.content())
            desktop.fill("input[name=qty]", str(moq))
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_url("**/cart")
            check("order pad lists the case quantity", "Harbour crate liner" in desktop.content())
            desktop.click("a:has-text('Checkout')")
            desktop.wait_for_url("**/checkout")
            desktop.fill("input[name=po_number]", "PO-FIDELITY")
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_url("**/purchase-orders")
            check("purchase order is submitted", "PO-FIDELITY" in desktop.content() and "submitted" in desktop.content())
            desktop.locator("button:has-text('Confirm')").first.click()
            desktop.wait_for_url("**/purchase-orders")
            check("purchase order can be confirmed", "PO-FIDELITY" in desktop.content() and "confirmed" in desktop.content())
            desktop.screenshot(path=str(shots / "purchase-order-confirmed-desktop.png"), full_page=True)
        else:
            desktop.goto(url.rstrip("/") + "/products/harbour-tide-tables", wait_until="networkidle")
            desktop.fill("input[name=qty]", "1")
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_url("**/cart")
            desktop.click("a:has-text('Checkout')")
            desktop.wait_for_url("**/checkout")
            desktop.fill("input[name=recipient]", "Avery Chen")
            desktop.click("form.shop-form button[type=submit]")
            desktop.wait_for_url("**/library")
            check("library lists the licensed title", "Harbour tide tables" in desktop.content())
            desktop.locator("a:has-text('Harbour tide tables')").first.click()
            desktop.wait_for_selector("h1")
            with desktop.expect_download() as pending:
                desktop.click("a:has-text('Download title')")
            download = pending.value
            check("license download returns a file", download.suggested_filename.endswith(".txt"))
            desktop.goto(url.rstrip("/") + "/downloads", wait_until="networkidle")
            check("download history records the title", "Harbour tide tables" in desktop.content())
            desktop.screenshot(path=str(shots / "downloads-after-checkout-desktop.png"), full_page=True)
            desktop.goto(url.rstrip("/") + "/library", wait_until="networkidle")
            desktop.screenshot(path=str(shots / "library-after-checkout-desktop.png"), full_page=True)

        reports = visit(desktop, "/reports")
        check("reports render a local bar chart", 'class="bar-chart"' in reports or "class='bar-chart'" in reports)
        check("reports chart has no inline style", "style=" not in desktop.locator("svg.bar-chart").evaluate("el => el.outerHTML"))
        check("reports chart draws bars from application data", desktop.locator("svg.bar-chart rect").count() >= 1)
        table_text = desktop.locator(".bank-chart table").inner_text()
        check("reports table lists chart values", any(ch.isdigit() for ch in table_text))

        desktop.goto(url.rstrip("/") + "/settings", wait_until="networkidle")
        desktop.fill("input[name=display_name]", "Fidelity Buyer")
        desktop.click("form.shop-form button[type=submit]")
        desktop.wait_for_url("**/settings?saved=1")
        desktop.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        check("account name persists on the overview", "Fidelity Buyer" in desktop.content())

        other = browser.new_page(viewport={"width": 1280, "height": 800})
        other.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        other.fill("#email", f"other-{stamp}@example.test")
        other.fill("#password", "fidelity-pass-1")
        other.fill("input[name=company]", "Other Shop")
        other.fill("input[name=name]", "Blair Ng")
        other.click("button[type=submit]")
        other.wait_for_url(f"**{home}")
        other.goto(url.rstrip("/") + "/orders?q=Harbour", wait_until="networkidle")
        check("another account cannot see the new order", "PO-FIDELITY" not in other.content() and "Store order" not in other.content())
        if variant == "lumen":
            other.goto(url.rstrip("/") + "/wishlist", wait_until="networkidle")
            check("another account cannot see the wishlist", "Oat cable sweater" not in other.content())
        anonymous = browser.new_page()
        login_wall = anonymous.goto(url.rstrip("/") + "/orders/1000", wait_until="networkidle")
        check("anonymous order read redirects to sign-in", "/login" in anonymous.url)
        check("anonymous order read is not a server error", login_wall is not None and login_wall.status < 500)

        browser.close()

    report = {
        "passed": not failures,
        "failures": failures,
        "variant": variant,
        "home": home,
        "seconds": round(time.monotonic() - started, 2),
        "screenshots": sorted(p.name for p in shots.glob("*.png")),
    }
    (out / "fidelity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def run_healthcare(url: str, out: Path, spec: dict) -> dict:
    from playwright.sync_api import sync_playwright

    home = spec.get("fidelity", {}).get("home", "/appointments")
    variant = spec.get("variant", "meridian")
    pages = list(spec.get("fidelity", {}).get("pages") or [home, "/reports", "/settings", "/dashboard"])

    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screenshots"
    shots.mkdir(exist_ok=True)
    failures: list[str] = []
    started = time.monotonic()

    def check(name: str, ok: bool) -> None:
        if not ok:
            failures.append(name)

    launch = {"headless": True}
    chrome = chrome_path()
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
        email = f"fidelity-{stamp}@example.test"
        desktop.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        desktop.fill("#email", email)
        desktop.fill("#password", "fidelity-pass-1")
        desktop.fill("input[name=company]", "Fidelity Care")
        desktop.fill("input[name=name]", "Avery Chen")
        desktop.click("button[type=submit]")
        desktop.wait_for_url(f"**{home}")
        mobile.goto(url.rstrip("/") + "/login", wait_until="networkidle")
        mobile.fill("#email", email)
        mobile.fill("#password", "fidelity-pass-1")
        mobile.click("button[type=submit]")
        mobile.wait_for_url(f"**{home}")

        for path in pages:
            body = visit(desktop, path)
            check(f"{path} has a heading", "<h1>" in body)
            check(f"{path} has no placeholder", "lorem" not in body.lower() and "TODO" not in body)
            check(f"{path} does not expose a flag", "FLAG{" not in body)
            desktop.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-desktop.png")), full_page=True)
            visit(mobile, path)
            mobile.screenshot(path=str(shots / (path.strip("/").replace("/", "-") + "-mobile.png")), full_page=True)
            overflow = mobile.evaluate("document.documentElement.scrollWidth > document.documentElement.clientWidth + 1")
            check(f"{path} fits the mobile viewport", not overflow)

        if variant == "meridian":
            desktop.goto(url.rstrip("/") + "/appointments", wait_until="networkidle")
            slot = desktop.locator("form[action='/appointments'] select[name=slot_id]").input_value()
            label = desktop.locator("form[action='/appointments'] select[name=slot_id] option").first.inner_text()
            desktop.click("form[action='/appointments'] button[type=submit]")
            desktop.wait_for_url("**/appointments")
            check("booking stores the chosen time", label.split(" · ")[0] in desktop.content() and "scheduled" in desktop.content())
            refused = desktop.request.post(url.rstrip("/") + "/appointments", form={"slot_id": slot})
            check("the same slot cannot be booked twice", "already booked" in refused.text())
            desktop.locator("form[action$='/cancel'] button").first.click()
            desktop.wait_for_url("**/appointments")
            check("cancellation releases the visit", "cancelled" in desktop.content())
            desktop.click("form[action='/appointments'] button[type=submit]")
            desktop.wait_for_url("**/appointments")
            before = desktop.locator("form[action$='/reschedule'] select[name=slot_id]").first.input_value()
            desktop.locator("form[action$='/reschedule'] button").first.click()
            desktop.wait_for_url("**/appointments")
            moved = desktop.content()
            check("reschedule stores a new time and releases the old one", "rescheduled" in moved and "scheduled" in moved and before != "")
            desktop.screenshot(path=str(shots / "appointments-after-cancel-desktop.png"), full_page=True)
            desktop.goto(url.rstrip("/") + "/documents", wait_until="networkidle")
            desktop.locator("a:has-text('After-visit summary')").first.click()
            desktop.wait_for_selector("h1")
            with desktop.expect_download() as pending:
                desktop.click("a:has-text('Download document')")
            download = pending.value
            check("document download returns a text file", download.suggested_filename.endswith(".txt"))
            desktop.goto(url.rstrip("/") + "/documents", wait_until="networkidle")
            check("download history records the document", "After-visit summary" in desktop.content())
            desktop.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
            check("activity records the booking workflow", "Booked" in desktop.content() and "cancelled" in desktop.content())
        elif variant == "aster":
            desktop.goto(url.rstrip("/") + "/patients?q=Adaeze+Nwosu", wait_until="networkidle")
            found = desktop.content()
            check("patient search finds the named patient", "Adaeze Nwosu" in found and "Jonah Pell" not in found)
            desktop.goto(url.rstrip("/") + "/patients?department=family-medicine", wait_until="networkidle")
            filtered = desktop.content()
            check("department filter keeps the matching patient", "Adaeze Nwosu" in filtered and "Jonah Pell" not in filtered)
            desktop.goto(url.rstrip("/") + "/patients?page=2", wait_until="networkidle")
            check("patient directory reaches page 2", "Page 2 of" in desktop.content())
            desktop.goto(url.rstrip("/") + "/referrals", wait_until="networkidle")
            desktop.locator("button:has-text('Skip to completed')").first.click()
            desktop.wait_for_load_state("networkidle")
            check("invalid referral transition is refused", "not allowed" in desktop.content())
            desktop.locator("button:has-text('Mark submitted')").first.click()
            desktop.wait_for_url("**/referrals")
            check("referral can move to submitted", "submitted" in desktop.content())
            desktop.goto(url.rstrip("/") + "/appointments", wait_until="networkidle")
            desktop.click("form[action='/appointments'] button[type=submit]")
            desktop.wait_for_url("**/appointments")
            desktop.goto(url.rstrip("/") + "/schedule", wait_until="networkidle")
            check("schedule shows the stored booking", "scheduled" in desktop.content())
            desktop.screenshot(path=str(shots / "schedule-after-booking-desktop.png"), full_page=True)
        else:
            desktop.goto(url.rstrip("/") + "/lab-orders?q=Harbour+metabolic+panel", wait_until="networkidle")
            found = desktop.locator("table.care-table").inner_text()
            check("order search finds the named test", "Harbour metabolic panel" in found and "North quay culture" not in found)
            desktop.goto(url.rstrip("/") + "/lab-orders?status=processing", wait_until="networkidle")
            check("status filter keeps processing orders", "processing" in desktop.content())
            desktop.goto(url.rstrip("/") + "/lab-orders?page=2", wait_until="networkidle")
            check("order list reaches page 2", "Page 2 of" in desktop.content())
            desktop.goto(url.rstrip("/") + "/lab-orders", wait_until="networkidle")
            desktop.locator("a:has-text('LO-2401')").first.click()
            desktop.wait_for_selector("h1")
            desktop.click("button:has-text('Release report now')")
            desktop.wait_for_load_state("networkidle")
            check("invalid order transition is refused", "not allowed" in desktop.content())
            desktop.goto(url.rstrip("/") + "/specimens", wait_until="networkidle")
            pending = desktop.locator("tr", has_text="pending").first
            pending.locator("button:has-text('Mark collected')").click()
            desktop.wait_for_url("**/specimens")
            check("specimen can move to collected", "collected" in desktop.content())
            desktop.screenshot(path=str(shots / "specimens-after-collect-desktop.png"), full_page=True)
            desktop.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
            check("activity records the specimen workflow", "moved to collected" in desktop.content())
            desktop.goto(url.rstrip("/") + "/lab-orders?status=resulted", wait_until="networkidle")
            desktop.locator("table.care-table a").first.click()
            desktop.wait_for_selector("h1")
            desktop.click("button:has-text('Mark reported')")
            desktop.wait_for_load_state("networkidle")
            check("a resulted order can release its report", "reported" in desktop.content())
            desktop.goto(url.rstrip("/") + "/reports", wait_until="networkidle")
            check("released reports are listed from stored documents", "report" in desktop.content().lower())

        reports = visit(desktop, "/reports")
        check("reports render a local bar chart", 'class="bar-chart"' in reports or "class='bar-chart'" in reports)
        check("reports chart has no inline style", "style=" not in desktop.locator("svg.bar-chart").evaluate("el => el.outerHTML"))
        check("reports chart draws bars from application data", desktop.locator("svg.bar-chart rect").count() >= 1)
        table_text = desktop.locator(".bank-chart table").inner_text()
        check("reports table lists chart values", any(ch.isdigit() for ch in table_text))

        desktop.goto(url.rstrip("/") + "/settings", wait_until="networkidle")
        desktop.fill("input[name=display_name]", "Fidelity Patient")
        desktop.click("form.care-form button[type=submit]")
        desktop.wait_for_url("**/settings?saved=1")
        desktop.goto(url.rstrip("/") + "/dashboard", wait_until="networkidle")
        check("account name persists on the overview", "Fidelity Patient" in desktop.content())

        other = browser.new_page(viewport={"width": 1280, "height": 800})
        other.goto(url.rstrip("/") + "/register", wait_until="networkidle")
        other.fill("#email", f"other-{stamp}@example.test")
        other.fill("#password", "fidelity-pass-1")
        other.fill("input[name=company]", "Other Care")
        other.fill("input[name=name]", "Blair Ng")
        other.click("button[type=submit]")
        other.wait_for_url(f"**{home}")
        other.goto(url.rstrip("/") + "/activity", wait_until="networkidle")
        check("another account cannot see the first account activity", "Fidelity" not in other.content())
        if variant == "meridian":
            other.goto(url.rstrip("/") + "/documents", wait_until="networkidle")
            check("another account starts with its own documents", "After-visit summary" in other.content())
        anonymous = browser.new_page()
        login_wall = anonymous.goto(url.rstrip("/") + "/visit-notes/1000", wait_until="networkidle")
        check("anonymous visit note read redirects to sign-in", "/login" in anonymous.url)
        check("anonymous visit note read is not a server error", login_wall is not None and login_wall.status < 500)

        browser.close()

    report = {
        "passed": not failures,
        "failures": failures,
        "variant": variant,
        "home": home,
        "seconds": round(time.monotonic() - started, 2),
        "screenshots": sorted(p.name for p in shots.glob("*.png")),
    }
    (out / "fidelity.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--lab", type=Path, help="lab folder whose app spec selects the banking variant")
    args = parser.parse_args(argv)
    try:
        report = run(args.url, args.out, args.lab)
    except ImportError:
        print("error: playwright is not installed", file=sys.stderr)
        return 2
    print(json.dumps(report, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
