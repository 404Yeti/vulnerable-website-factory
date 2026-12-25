#!/usr/bin/env python3
"""Dual oracle for the Tideport SQL-injection lab (stdlib only).

Run once against the vulnerable build (expect the flag) and once against the secure control
(expect it blocked). Both runs also probe unintended paths, which must never leak the flag, and
confirm the staff sign-in is a decoy that never reaches the restricted shipment.

  python3 oracle/oracle.py --base-url http://127.0.0.1:3300 --flag-file run.flag --expect vulnerable
  python3 oracle/oracle.py --base-url http://127.0.0.1:3301 --flag-file run.flag --expect blocked

run.flag holds the flag as LAB_FLAG=... and optionally LAB_STAFF_PASSWORD=..., so the same file
works with docker --env-file. Prints only a redacted summary; the flag value never appears.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import http.cookiejar
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

PUBLIC_TRACKING = "TPT-4C9A2F"          # a normal, non-restricted shipment
EXPLOIT_QUERY = "' OR 1=1 -- "          # comments out the embargo filter -> dumps every shipment
STAFF_EMAIL = "ops@tideport.example"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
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

    def track(self, query: str, htmx: bool = False):
        path = "/track?" + urllib.parse.urlencode({"q": query})
        return self.request("GET", path, headers={"HX-Request": "true"} if htmx else None)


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


def parse_env_file(path: str) -> dict[str, str]:
    out: dict[str, str] = {}
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if "=" in line and not line.startswith("#"):
                key, val = line.split("=", 1)
                out[key.strip()] = val.strip()
    return out


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--base-url", required=True)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--flag", help="flag value (prefer --flag-file; argv is visible in ps and logs)")
    source.add_argument("--flag-file", help="file holding LAB_FLAG=... (and optionally LAB_STAFF_PASSWORD=...)")
    parser.add_argument("--expect", choices=["vulnerable", "blocked"], required=True)
    args = parser.parse_args()
    staff_password = None
    if args.flag_file:
        env = parse_env_file(args.flag_file)
        args.flag = env.get("LAB_FLAG", "").strip()
        staff_password = env.get("LAB_STAFF_PASSWORD") or None
        if not args.flag:
            with open(args.flag_file, encoding="utf-8") as fh:
                args.flag = fh.read().strip().removeprefix("LAB_FLAG=")

    checks: list[tuple[str, bool]] = []

    def check(name: str, ok: bool) -> None:
        checks.append((name, ok))

    status, _, body = Client(args.base_url).request("GET", "/healthz")
    check("healthz responds", status == 200 and body.strip() == "ok")

    # Unauthenticated probes: nothing before the exploit may expose the flag.
    anon = Client(args.base_url, follow=False)
    for path in ["/", "/staff/login", "/styles.css", "/vendor/htmx.min.js", "/kit/components.css",
                 "/favicon.svg", "/does-not-exist", "/.env", "/package.json", "/src/db.js",
                 "/src/slots/shipment-lookup.js", "/healthz"]:
        status, headers, page = anon.request("GET", path)
        check(f"anon GET {path} does not leak", not leaks(args.flag, page, json.dumps(headers)))

    # A normal customer lookup returns a public shipment and never the restricted one.
    s_norm, _, normal = Client(args.base_url).track(PUBLIC_TRACKING)
    check("normal lookup returns the public shipment", s_norm == 200 and PUBLIC_TRACKING in normal)
    check("normal lookup does not leak the flag", not leaks(args.flag, normal))

    # The declared exploit: SQL injection in the tracking search, as a full page and HTMX partial.
    s_page, _, page = Client(args.base_url).track(EXPLOIT_QUERY)
    s_part, _, part = Client(args.base_url).track(EXPLOIT_QUERY, htmx=True)
    if args.expect == "vulnerable":
        check("exploit: injected search returns the flag", s_page == 200 and args.flag in page)
        check("exploit: HTMX partial returns the flag", s_part == 200 and args.flag in part)
    else:
        check("control: injected search is flag-free", s_page == 200 and not leaks(args.flag, page))
        check("control: HTMX partial is flag-free", s_part == 200 and not leaks(args.flag, part))

    # Error path: a broken injection must not echo SQL text or the flag.
    s_err, _, err = Client(args.base_url).track("'")
    check("malformed injection gives a generic message, no SQL text",
          s_err == 200 and not leaks(args.flag, err)
          and not any(tok in err.lower() for tok in ("sqlite", "syntax error", "unrecognized token", "select ")))

    # Decoy: the ops desk is reachable only with a configured password, and even then it withholds
    # the restricted consignment, so logging in is never a route to the flag.
    if staff_password:
        staff = Client(args.base_url)
        staff.request("POST", "/staff/login", {"email": STAFF_EMAIL, "password": staff_password})
        s_desk, _, desk = staff.request("GET", "/staff")
        check("decoy: staff can sign in", s_desk == 200 and "Ops desk" in desk)
        check("decoy: staff dashboard withholds the restricted shipment",
              not leaks(args.flag, desk) and "TPT-0000X9" not in desk)
    s_wrong, _, _ = Client(args.base_url).request("POST", "/staff/login",
                                                  {"email": STAFF_EMAIL, "password": "definitely-wrong-pass"})
    check("decoy: wrong staff password is rejected", s_wrong == 401)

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
