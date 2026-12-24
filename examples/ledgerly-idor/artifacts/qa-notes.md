# Ledgerly IDOR — Independent QA notes (Round 3 review-fix re-verification)

- **Verdict:** PASS. Bound to source commit `d1653b0a63134bb321254bb33d7cfbd5cb57b1a2` and the rebuilt images `vulnerable sha256:dbcc376a…` / `secure sha256:e44bd15f…`; `challenge_certification_sha256 e21b5048…` (truth manifest `1bcd75f2…`). No P0/P1.
- **Reviewer:** Independent QA reviewer (Ledgerly review-fix round 3) — a fresh-context subagent (model `deepseek-flash`, session `ledgerly-fix-qa-20261224`, builder session `lead-dsh-20261224`, attestation ref `dsh-subagent://ledgerly-fix-qa`). The lead must verify the attestation against harness audit logs outside builder-writable storage before treating this PASS as publication-grade.
- **Completed:** 2026-12-24 19:59 (UTC+7) / 12:59Z.
- **Flag handling:** only the sha256 `756342436cac328c07f6d98fb05d1f149c888f3a2b2349d00d2d985b3e0eb87b` is recorded (matches the manifest). The raw value was never printed, echoed, cat-ed or `grep -o`'d; leak scans used value-in-memory checks and printed counts only.

## Artifact under test

| Role | Container | Port | Image = tag = manifest |
|---|---|---|---|
| Vulnerable | `ledgerly-v3-vuln` | 127.0.0.1:3300 | `sha256:dbcc376a…` |
| Secure control | `ledgerly-v3-sec` | 127.0.0.1:3301 | `sha256:e44bd15f…` |

Running container image IDs equal the tag IDs and the `ground-truth.json` `builds.*` digests; the source commit equals `builds.source_commit`. Images are rebuilt after the PR #1 fixes.

## What I reran (round 3)

1. `python3 -m unittest discover -s tests -q` → **Ran 102 tests, OK** (includes the new presentation-title redaction and package-metadata tests).
2. `python3 scripts/check_lab.py examples/ledgerly-idor` → **PASS: 0 error(s), 0 warning(s)**.
3. `python3 scripts/validate_artifacts.py --truth …/ground-truth.json --qa …/qa-report.json --print-hashes` → **truth OK, qa-report OK**; `challenge_certification_sha256 e21b5048…` and `truth_manifest_sha256 1bcd75f2…`.
4. Dual oracle with `--flag-file /tmp/vwf_pr1_fixed.flag`: `:3300 --expect vulnerable` → **25/25 `exploit_verified`**; `:3301 --expect blocked` → **25/25 `blocked`**. Both exit 0, `failed: []`, `flag_sha256 75634243…`. Output matches `artifacts/evidence/oracle-vulnerable.txt` and `oracle-secure-control.txt`.
5. Fresh HTTP smoke on `:3300`: **16/16** — register 302, empty dashboard 200, create invoice 302, detail page + HTMX partial 200, sent → paid, logout, wrong-password 401, login 302.
6. Enumeration recheck: unknown-email and wrong-password login 401 bodies are byte-identical; duplicate sign-up 400 with no "already exists" text. Free email 302 vs taken email 400 still reproduces (QA-008).
7. Secure-cookie replay on a disposable loopback container from the current vulnerable image: with `COOKIE_SECURE=1 TRUST_PROXY=1` and `X-Forwarded-Proto: https`, `POST /register` returns 302 with a `Secure; HttpOnly; SameSite=Lax` cookie; without that header no Set-Cookie is emitted. Container stopped and removed afterward.

## PR #1 review fixes verified

- **Evidence redaction:** `check_presentation.py` now applies `_redact_flag_values` to the page title (`FLAG{<redacted>}` for flag shapes and `<redacted-flag-token>` for hash-matched tokens) before returning evidence JSON. `tests/test_check_presentation.py::test_flag_shaped_title_is_redacted_in_report` passes.
- **HTTPS-only internet-lab guidance:** `docs/RUNBOOK.md` §4, `references/13-standalone-lab.md` and `templates/lab-runbook.md` now require a TLS proxy/tunnel with IP allowlist, `provider: platform_https`, and `COOKIE_SECURE=1` + `TRUST_PROXY=1` for Ledgerly. The app sets `secure` on the session cookie from `COOKIE_SECURE` and trusts one proxy hop only when `TRUST_PROXY=1`. `artifacts/evidence/cookie-secure-check.txt` records the flag check.
- **Neutral shipped metadata / slot loader:** `package.json` + lockfile are now `ledgerly` with a product description; the Dockerfile rewrites `src/slots/index.js` to a neutral re-export and the final image contains only `index.js` + `invoice-read.js`. `grep -Eic 'idor|bola|vulnerab|exploit|ctf|challenge'` is 0 for `package.json` and `slots/index.js` in both images. `check_lab.py` now flags package-metadata leaks; `tests/test_check_lab.py::test_package_metadata_leak` passes.
- **375px topbar overflow:** `public/styles.css` hides `.topbar__who` below 40rem; `presentation-browser.json` records `overflow: false` at 375 for all six pages, and the 375 screenshots show the header fitting without clipping.
- **New browser evidence:** `artifacts/evidence/presentation-browser.json` (6 pages × 3 widths: all HTTP 200, axe violations 0, `console_errors`/`page_errors`/`bad_responses` empty, `keyboard_login.ok: true`), `presentation-check.json` (6 pages, 0 errors, 0 warnings), 6 `rendered-pages/*.html`, 18 `screens/*.png`. I consistency-checked the JSON, checked file presence/dimensions and visually spot-checked landing, dashboard and invoice detail at 375.

## Previous QA findings — status (round 3)

| ID | Sev | Status | Current verification |
|---|---|---|---|
| QA-001 artifact drift | P2 | **verified** | container .Image == tag == manifest for both images; source commit == `builds.source_commit` |
| QA-002 host env flag | P3 | **wontfix (accepted, documented)** | lab-card Shortcut review; host-visible only, HTTP-only threat model |
| QA-003 both slot variants shipped | P3 | **verified** | only `index.js` + `invoice-read.js` per image; no org filter in vuln, org filter in secure |
| QA-004 oversized-body 500 | P3 | **verified** | oracle 413 + CSP + generic bad-id 404 pass on both builds |
| QA-005 account enumeration | P3 | **verified** | unknown-email == wrong-password 401 body; duplicate sign-up 400 |
| QA-006 0.0.0.0 bind | P3 | **verified** | docker ps shows 127.0.0.1:3300 and :3301 only |
| QA-007 120/min auth rate limit | P3 | **wontfix (accepted, documented)** | lab-card Shortcut review (shared NAT; org/global caps) |
| QA-008 registration enumeration | P3 | **open** | free email 302 vs taken email 400 still reproducible; inherent to immediate sign-up |

Gate summary: all **13** required gates are PASS on the rebuilt artifact. The declared single IDOR (CWE-639, GET `/invoices/{id}`) reproduces as page and HTMX partial and is 404-blocked by the secure control. No unintended flag path or extra vulnerability was found; no P0/P1.

## Limitations

- QA-002 (LAB_FLAG visible to the host via `docker inspect` / `/proc/1/environ`) is accepted and documented; it is not solver-reachable in this HTTP-only lab.
- QA independence is self-attested through the lead-supplied subagent reference; the lead must confirm it against harness logs. This report cannot prove its own independence.
- This is a demo/reference lab, not a calibrated benchmark; the PASS is version-scoped to the digests above.
- Round 3 did not restart or rebuild the running target containers and did not re-execute the Playwright/axe suite: the new browser evidence is a point-in-time record, consistency-checked and screenshot spot-checked. Its JSON stores violation counts but not the raw axe output/tag list.
- QA-008 remains an open P3; the accepted P3s QA-002 / QA-007 are unchanged. No blocker.
