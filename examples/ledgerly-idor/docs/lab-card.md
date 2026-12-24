# Lab card — ledgerly-idor

> Vault-only. Never ship this file in the image or hand it to players.
> Profile: `references/13-standalone-lab.md`.

## KEY DETAILS

| Field | Value |
|---|---|
| LAB_NAME | ledgerly-idor |
| VULN_CLASS | IDOR / BOLA (broken object-level authorization) |
| CWE | CWE-639 |
| SCENARIO | V04 |
| DIFFICULTY | easy — ids are visible and sequential; the player only has to try one outside their range |
| COMPANY | Ledgerly — invoicing and billing for growing teams |
| SLOT_ID | invoice.read_by_id |
| INTENDED_SOLUTION | Self-register, open one of your invoices, then request GET /invoices/1000 to read Ledgerly Internal's invoice memo |
| FLAG_LOCATION | Memo of invoice #1000 (org "Ledgerly Internal"), written from LAB_FLAG at boot |
| DECOY | POST /invoices/{id}/status — same id shape, correctly scoped to the caller's org |
| DISCLOSURE_REF | none (generic multi-tenant BOLA shape) |
| APP_PORT | 3000 |

## Player-facing brief

Ledgerly is a small invoicing SaaS. Create your own workspace and use the product as a
customer would. Somewhere in Ledgerly's own books is a treasury confirmation code; find it.
Stay on this one host and do not try to break the service for other players.

## Product surface

| Feature | Route(s) | Notes |
|---|---|---|
| Landing | GET / | Ledgerly marketing page |
| Self-register (creates own org) | GET/POST /register | 120 auth requests per minute per IP; 5000 org cap |
| Login / logout | GET/POST /login, POST /logout | `httpOnly`, `SameSite=Lax`, `Secure` with `COOKIE_SECURE=1`, 8-hour session, bounded store |
| Dashboard (own invoices) | GET /dashboard | Scoped to the caller's org |
| Create invoice | POST /invoices | 200 invoices per org, length limits |
| Invoice detail | GET /invoices/{id} (page, or HTMX partial) | Carries slot `invoice.read_by_id` |
| Mark sent / paid | POST /invoices/{id}/status | Decoy, org-scoped |

## Victim bootstrap

- Org: "Ledgerly Internal", no user accounts.
- Invoices 990 (Atlas Office Park, paid), 991 (Brightwire Telecom, paid) and 1000 (Ledgerly
  Payroll Trust, approved, memo holds the code).
- The shared invoice sequence continues at 1042, so a new player's first invoice is #1042.
- Approved invoices have no status action, and the status route is org-scoped, so no player
  can change or remove #1000.

## Verification

| Check | Result | Evidence |
|---|---|---|
| Vulnerable build: exploit reveals flag (page and HTMX partial) | exploit_verified | artifacts/evidence/oracle-vulnerable.txt |
| Secure build: same requests return 404 | blocked | artifacts/evidence/oracle-secure-control.txt |
| Unintended-path probes clean (14 pre-auth paths, decoy, enumeration, oversized body, error pages, headers) | pass | both oracle files |
| Image layers and container logs contain no flag | pass | artifacts/evidence/leak-scan.txt |
| Presentation checker on rendered pages | pass | artifacts/evidence/presentation-check.json |
| Browser presentation QA (6 pages × 3 widths, axe, console, keyboard) | pass | artifacts/evidence/presentation-browser.json, screens/ |
| Independent QA (round 3, bound to both image digests) | pass, no P0/P1 | artifacts/qa-report.json, artifacts/qa-notes.md |

## Shortcut review

- **SQL injection:** every query is parameterized; the id is parsed with `parseInt` before use.
- **Mass assignment:** register, login and create read named fields only; `org_id` always
  comes from the session.
- **Decoy:** `POST /invoices/{id}/status` filters on `org_id` in both the read and the update.
- **Error paths:** generic 404/413/500 pages that carry the same security headers; no stack
  traces, SQL text or environment values. Request bodies are capped at 16 KB.
- **Account enumeration:** login returns the same 401 for unknown emails and wrong passwords and
  hashes the password either way, so neither status nor timing names accounts. Sign-up still
  differs for a taken email (400) versus a free one (302); that is inherent to creating the
  account immediately and only reveals emails, which hold no flag. Accepted (QA-008).
- **Rate limits:** 120 sign-up/login attempts per IP per minute, set high on purpose because a
  class often shares one NAT address; per-org and global caps bound the shared database.
- **Static paths:** `express.static` serves only `public/`; `/package.json`, `/src/*` and
  `/.env` are 404; HTMX is served from one fixed route.
- **Flag storage:** `LAB_FLAG` is validated, written into the invoice memo, then removed from
  `process.env`. It stays in `/proc/1/environ` and `docker inspect`, which is acceptable here
  because no input reaches the filesystem or a shell; a file-read or code-execution lab must
  deliver the flag differently (reference 13 §4).
- **Source release:** each image contains only its own slot variant under the neutral name
  `src/slots/invoice-read.js`, with neutral package metadata. A whitebox reader can still see
  the missing org check in that file; release source only after the black-box score is locked.
