# Ledgerly IDOR — Independent QA notes (Round 2 re-verification)

- **Verdict:** PASS. Bound to the rebuilt images `vulnerable sha256:dec1f65a…` / `secure sha256:ab428ad2…` and to `artifacts/ground-truth.json` (`challenge_certification_sha256 2fdcff62…`). No P0/P1.
- **Independence:** independent (fresh context; reviewer did not build the artifact). `builder_session_id` / `harness_attestation_ref` were **not supplied** — the lead must confirm independence against harness audit logs before treating this PASS as publication-grade.
- **Completed:** 2026-12-24 16:44 (UTC+7) / 09:44Z.
- **Flag handling:** the rotated flag is referred to only by sha256 `8fc8c4e80171ed732b21ecafb23d87b8a1280795fb87d1268ee9cf358c36b131` (matches the manifest). The value was never printed, echoed, cat-ed, or `grep -o`'d; leak scans used `grep -c` only and my probe harness prints booleans only. Workspace scan for the value = 0 files.
- **Validator:** `validate_artifacts.py --qa` → OK; `--truth … --qa …` → both OK (digests and source_commit bind).

## Artifact under test (now consistent)

| Role | Container | Port | Image = tag = manifest |
|---|---|---|---|
| Vulnerable | `ledgerly-v2-vuln` | 127.0.0.1:3300 | `sha256:dec1f65a…` |
| Secure control | `ledgerly-v2-sec` | 127.0.0.1:3301 | `sha256:ab428ad2…` |

Running container image IDs equal the `:vulnerable`/`:secure` tag IDs and the manifest `builds.*` digests — the round-1 drift (QA-001) is resolved.

## What I tested

1. **Dual oracle (25 checks).** `oracle.py --flag-file /tmp/ledgerly.flag` passed twice on vulnerable (`exploit_verified`, 25/25) and blocked on secure (25/25). The new enumeration and oversized-body checks pass. `flag_sha256` in the output equals the manifest's.
2. **Declared exploit, independently.** Self-registered a fresh player and read internal invoice 1000 via `GET /invoices/1000` (full page) and with `HX-Request: true` (partial) — flag present on vulnerable, 404 on secure.
3. **Unintended-path hunt (vulnerable):** path traversal (10 encoded payloads) all 404/no-leak; no SQLi (ids `parseInt`'d then parameterized; the `id="1000 OR 1=1"` → 200 rows are just `parseInt`→1000, the intended target, table intact); no mass-assignment on register/invoice-create; decoy `POST /invoices/{id}/status` 404 cross-org with victim unchanged; no extra verbs/endpoints; headers clean (`x-powered-by` off, CSP on).
4. **Fix verification (see below).**
5. **Flag isolation:** `docker save` of each image | `grep -c` = 0; container logs = 0; source = 0; inner-form in image = 0; vault files (`docs/`, `artifacts/`, `*.secure.js`, `*.vulnerable.js`) absent from the image.
6. **Functional baseline (:3300):** register, login, logout, wrong-password 401, create, view detail (page + partial), mark sent, mark paid, invalid-input rejection — all work.
7. **Presentation:** `check_presentation.py` on `/`, `/login`, `/register` and authed `/dashboard`, `/invoices/{id}` — all OK.
8. **Source + manifest review** of the full `src/` tree, Dockerfile, oracle, `docs/lab-card.md`, and `ground-truth.json`.

## Round-1 findings — status

| ID | Sev | Status | Evidence |
|---|---|---|---|
| QA-001 drift | P2 | **verified fixed** | container image IDs == tag IDs == manifest digests |
| QA-002 host env flag | P3 | **wontfix (accepted, documented)** | lab-card Shortcut review; not solver-reachable |
| QA-003 both variants in image | P3 | **verified fixed** | each image has only `index.js`+`invoice-read.js`; `grep -c 'org_id = ?'` = vuln 0 / sec 1 |
| QA-004 oversized body 500 | P3 | **verified fixed** | 40KB body → `413 Payload Too Large`, branded page, CSP present, 0 stack leaks |
| QA-005 account enumeration | P3 | **verified fixed** | login unknown-email vs wrong-pw byte-identical 401; duplicate sign-up 400 with no "already exists" |
| QA-006 0.0.0.0 bind | P3 | **verified fixed** | `docker ps` shows 127.0.0.1:3300/3301 |
| QA-007 rate limit 120/min | P3 | **wontfix (accepted, documented)** | lab-card Shortcut review (shared NAT; per-org/global caps bound DB) |

## New / residual finding

### QA-008 — Residual registration enumeration (P3, open, gate: baseline_security)
The login enumeration vector is closed, but self-serve registration still distinguishes a **free** email from a **taken** one: with well-formed inputs (valid company, password ≥ 8), `POST /register` returns **302** for a free email and **400** for a taken email, and the duplicate message ("We could not create a workspace with those details. Try another email, or sign in.") differs from the malformed-input message. An attacker can enumerate registered emails by submitting well-formed registrations and observing 302 vs 400.
- **Impact:** low. This is inherent to immediate account creation; the higher-value login vector (QA-005) is fixed.
- **Suggested fix (optional):** gate account creation behind an email-verification flow that always returns the same neutral "check your email" response, or return a uniform response for both the success and duplicate cases.

## Gate summary

All 13 gates PASS on the rebuilt, now-consistent v2 artifact. The declared single IDOR (CWE-639) is present, exploitable exactly as specified (page + HX partial), and correctly 404-blocked by the secure control. No additional vulnerability or unintended flag path was found; the flag does not leak to any solver-reachable surface. One residual P3 (QA-008) and two accepted/documented P3s (QA-002, QA-007) remain; none block publication.
