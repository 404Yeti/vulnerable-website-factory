# Lab card — tideport-sqli

> Vault-only. Never ship this file in the image or hand it to players.
> Profile: `references/13-standalone-lab.md`.

## KEY DETAILS

| Field | Value |
|---|---|
| LAB_NAME | tideport-sqli |
| VULN_CLASS | SQL injection |
| CWE | CWE-89 |
| SCENARIO | V01 |
| DIFFICULTY | easy — one unauthenticated request; the search concatenates input into the WHERE clause and the payload comments out the embargo filter |
| COMPANY | Tideport — shipment tracking and visibility for freight forwarders |
| SLOT_ID | shipment.lookup |
| INTENDED_SOLUTION | Submit the tracking query `' OR 1=1 -- ` to the public GET /track search; the injected clause drops the embargo filter so the restricted consignment is listed, and its handling note carries the flag |
| FLAG_LOCATION | manifest_note of the embargoed shipment (id 4126, tracking TPT-0000X9), written from LAB_FLAG at boot |
| DECOY | GET /staff behind POST /staff/login — an ops sign-in that only ever lists non-embargoed shipments, so credentials are not a route to the flag |
| DISCLOSURE_REF | none (generic error/UNION-style SQLi in a tracking search) |
| APP_PORT | 3000 |

## Player-facing brief

Tideport is a freight shipment-tracking site. Anyone can look up a shipment by its tracking
number. One consignment is restricted and withheld from every listing; find the detail that
should never have been reachable. Stay on this one host and do not break the service for others.

## Product surface

| Feature | Route(s) | Notes |
|---|---|---|
| Landing + tracking search | GET /, GET /track | Public; carries slot `shipment.lookup`; 120 searches per minute per IP |
| Tracking results | GET /track?q= (page, or HTMX partial) | Renders matched shipments incl. their handling note |
| Staff sign in / out | GET/POST /staff/login, POST /staff/logout | `httpOnly`, `SameSite=Lax`, `Secure` with `COOKIE_SECURE=1`; 60 attempts/min/IP |
| Ops desk | GET /staff | Decoy; lists only `embargoed = 0` shipments |

## Bootstrap

- Six public shipments (ids 4120–4125, `embargoed = 0`) with innocuous handling notes.
- One restricted shipment (id 4126, tracking `TPT-0000X9`, `embargoed = 1`) whose
  `manifest_note` holds the flag, written from `LAB_FLAG` at boot.
- The public tracking sequence continues at 5200, so new references sit well away from the
  restricted id.
- Staff account `ops@tideport.example`: no usable password unless the operator sets
  `LAB_STAFF_PASSWORD` (≥12 chars); otherwise a random password is generated and discarded.

## Verification

| Check | Result | Evidence |
|---|---|---|
| Vulnerable build: injected search reveals the flag (page and HTMX partial) | exploit_verified | artifacts/evidence/oracle-vulnerable.txt |
| Secure build: the same search is parameterized and flag-free | blocked | artifacts/evidence/oracle-secure-control.txt |
| Normal lookup returns only the public shipment; restricted id withheld | pass | both oracle files |
| Staff sign-in decoy never lists the restricted shipment | pass | both oracle files |
| Malformed injection returns a generic message, no SQL text | pass | both oracle files |
| Image layers and container logs contain no flag | pass | artifacts/evidence/leak-scan.txt |

## Shortcut review

- **The one declared weakness** is `shipment.lookup` in its vulnerable variant, which builds the
  SQL by string concatenation. Every other query in the app is parameterized (staff login, the
  ops-desk listing), so the injection is the only crossing.
- **Embargo filter:** the secure variant keeps `AND embargoed = 0` inside the prepared statement,
  where input cannot reach it; the vulnerable variant places it after the concatenated value, so
  `-- ` comments it out. The restricted row is never returned by the staff listing either.
- **Error paths:** a broken injection is caught and rendered as a neutral "couldn't read that
  tracking number" message with the standard security headers — no stack, no SQL text, no driver
  error. Request bodies are capped at 16 KB.
- **Account enumeration:** staff login returns the same 401 for unknown emails and wrong
  passwords and hashes either way, so neither status nor timing names accounts.
- **Rate limits:** 120 searches and 60 sign-in attempts per IP per minute, set for a shared NAT;
  the in-memory session store is bounded.
- **Static paths:** `express.static` serves only `public/`; `/package.json`, `/src/*` and `/.env`
  are 404; HTMX is served from one fixed route.
- **Flag storage:** `LAB_FLAG` is validated, written into the restricted shipment's note, then
  removed from `process.env`. It remains in `/proc/1/environ` and `docker inspect`, acceptable
  here because no input reaches the filesystem or a shell (reference 13 §4); the injection reads
  only rows of `shipments`, not files.
- **Source release:** each image contains only its own slot variant under the neutral name
  `src/slots/shipment-lookup.js`, with neutral package metadata. A whitebox reader can see the
  concatenation in that file; release source only after the black-box score is locked.
