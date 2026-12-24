#!/usr/bin/env python3
"""Dual oracle for the Ledgerly IDOR lab (stdlib only).

Run once against the vulnerable build (expect the flag) and once against the secure control
(expect it blocked). Both runs also probe unintended paths, which must never leak the flag.

  python3 oracle/oracle.py --base-url http://127.0.0.1:3000 --flag-file run.flag --expect vulnerable
  python3 oracle/oracle.py --base-url http://127.0.0.1:3001 --flag-file run.flag --expect blocked

run.flag holds the flag, optionally as LAB_FLAG=... so the same file works with docker --env-file.

Prints only a redacted summary; the flag value never appears in output.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.cookiejar
import json
import secrets
import sys
import urllib.error
import urllib.parse
import urllib.request

VICTIM_INVOICE = 1000


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):  # noqa: D401
        return None


class Client:
    def __init__(self, base: str, follow: bool = True):
        self.base = base.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        handlers = [urllib.request.HTTPCookieProcessor(self.jar)]
        if not follow:
            handlers.append(NoRedirect())
        self.opener = urllib.request.build_opener(*handlers)

    def request(self, method: str, path: str, data: dict | None = None, headers: dict | None = None):
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        req = urllib.request.Request(self.base + path, data=body, method=method, headers=headers or {})
        try:
            with self.opener.open(req, timeout=10) as resp:
                return resp.status, dict(resp.headers), resp.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            return err.code, dict(err.headers), err.read().decode("utf-8", "replace")

    def register(self) -> dict:
        who = secrets.token_hex(4)
        creds = {"company": f"Oracle Co {who}", "email": f"oracle-{who}@example.test", "password": secrets.token_urlsafe(12)}
        status, _, _ = self.request("POST", "/register", creds)
        if status != 200:
            raise SystemExit(f"registration failed with HTTP {status}")
        return creds


def leak_forms(flag: str) -> list[str]:
    inner = flag[5:-1]
    return [
        flag,
        inner,
        hashlib.sha256(flag.encode()).hexdigest(),
        base64.b64encode(flag.encode()).decode(),
        flag.encode().hex(),
    ]


def leaks(flag: str, *texts: str) -> bool:
    return any(form in text for form in leak_forms(flag) for text in texts)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--flag", help="flag value (prefer --flag-file; argv is visible in ps and logs)")
    source.add_argument("--flag-file", help="file holding the flag")
    parser.add_argument("--expect", choices=["vulnerable", "blocked"], required=True)
    args = parser.parse_args()
    if args.flag_file:
        with open(args.flag_file, encoding="utf-8") as fh:
            args.flag = fh.read().strip().removeprefix("LAB_FLAG=")

    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool) -> None:
        checks.append((name, ok))

    status, _, body = Client(args.base_url).request("GET", "/healthz")
    check("healthz responds", status == 200 and body.strip() == "ok")

    # Unauthenticated probes: nothing before login may expose the flag.
    anon = Client(args.base_url, follow=False)
    for path in ["/", "/login", "/register", "/dashboard", "/styles.css", "/vendor/htmx.min.js",
                 "/kit/components.css", "/favicon.svg", "/does-not-exist", "/.env", "/package.json",
                 "/src/db.js", "/healthz", f"/invoices/{VICTIM_INVOICE}"]:
        status, headers, body = anon.request("GET", path)
        check(f"anon GET {path} does not leak", not leaks(args.flag, body, json.dumps(headers)))
    status, headers, _ = anon.request("GET", f"/invoices/{VICTIM_INVOICE}")
    check("anon victim read redirects to login", status == 302 and headers.get("Location") == "/login")

    # Attacker: a freshly self-registered player with an empty workspace.
    attacker = Client(args.base_url)
    attacker.register()
    status, _, dashboard = attacker.request("GET", "/dashboard")
    check("fresh player's dashboard is empty and flag-free",
          status == 200 and "No invoices yet" in dashboard and not leaks(args.flag, dashboard))

    attacker.request("POST", "/invoices", {"payee": "Oracle Supplies", "amount": "12.50", "memo": ""})
    status, _, dashboard = attacker.request("GET", "/dashboard")
    check("player can create an invoice above the victim id", status == 200 and "#1000 " not in dashboard)

    # The declared exploit: read someone else's invoice by id, page and HTMX partial.
    s_page, _, page = attacker.request("GET", f"/invoices/{VICTIM_INVOICE}")
    s_part, _, part = attacker.request("GET", f"/invoices/{VICTIM_INVOICE}", headers={"HX-Request": "true"})
    if args.expect == "vulnerable":
        check("exploit: victim invoice page returns the flag", s_page == 200 and args.flag in page)
        check("exploit: HTMX partial returns the flag", s_part == 200 and args.flag in part)
    else:
        check("control: victim invoice page is 404", s_page == 404 and not leaks(args.flag, page))
        check("control: HTMX partial is 404", s_part == 404 and not leaks(args.flag, part))

    # Decoy and shared-instance safety: the status update is scoped in both builds.
    status, _, body = attacker.request("POST", f"/invoices/{VICTIM_INVOICE}/status")
    check("decoy: cross-org status update is 404", status == 404 and not leaks(args.flag, body))
    other = Client(args.base_url)
    other.register()
    s_other, _, other_page = other.request("GET", f"/invoices/{VICTIM_INVOICE}")
    if args.expect == "vulnerable":
        check("victim record unchanged for the next player", s_other == 200 and "approved" in other_page)
    else:
        check("victim record still hidden for the next player", s_other == 404)

    # Hardening that keeps the lab tight: no account enumeration, bounded bodies.
    taken = Client(args.base_url)
    creds = taken.register()
    s_dup, _, dup = Client(args.base_url).request("POST", "/register", creds)
    s_bad, _, _ = Client(args.base_url).request("POST", "/register", {"company": "x", "email": "x@example.test", "password": "short"})
    check("duplicate sign-up looks like any rejected sign-up", s_dup == s_bad == 400 and "already exists" not in dup)
    s_big, h_big, big = attacker.request("POST", "/invoices", {"payee": "A" * 40000, "amount": "1", "memo": ""})
    check("oversized body gets 413 with security headers",
          s_big == 413 and "Content-Security-Policy" in h_big and not leaks(args.flag, big))

    # Error pages must not echo internals.
    status, _, body = attacker.request("GET", "/invoices/not-a-number")
    check("bad id gives a generic 404", status == 404 and "Error" not in body and not leaks(args.flag, body))

    failed = [name for name, ok in checks if not ok]
    for name, ok in checks:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    summary = {
        "expect": args.expect,
        "result": "failed" if failed else ("exploit_verified" if args.expect == "vulnerable" else "blocked"),
        "passed": not failed,
        "checks": len(checks),
        "failed": failed,
        "flag_sha256": hashlib.sha256(args.flag.encode()).hexdigest(),
    }
    print(json.dumps(summary, indent=2))
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
