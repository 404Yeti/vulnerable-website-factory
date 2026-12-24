# Ledgerly — worked example of the standalone lab profile

> Author / vault material. This README, `docs/lab-card.md`, `oracle/` and `artifacts/` are
> excluded from the image by `.dockerignore` and are never given to players.

A runnable single-container lab built to `references/13-standalone-lab.md`: a believable
multi-tenant invoicing SaaS (Node 20, Express, EJS, HTMX, better-sqlite3) with exactly one
declared vulnerability, an object-level authorization miss in slot `invoice.read_by_id`.
The UI is the skill's design kit (`assets/design-kit/`, finance theme) rebranded as Ledgerly.

| File | Purpose |
|---|---|
| `docs/lab-card.md` | KEY DETAILS, product surface, victim bootstrap, verification, shortcut review |
| `docs/RUNBOOK.md` | Operator Install & Run (laptop and IP-allowlisted cloud VM) |
| `src/slots/invoice-read.{secure,vulnerable}.js` | The slot's two variants; the image keeps only one |
| `oracle/oracle.py` | Dual oracle plus unintended-path and shared-instance probes (stdlib only) |
| `artifacts/ground-truth.json` | Manifest for the reference build (hashes only, no flag) |
| `artifacts/evidence/` | Redacted oracle, leak-scan and presentation evidence |

## Verify it yourself

```bash
cd examples/ledgerly-idor
docker build -t ledgerly-idor:vulnerable .
docker build --build-arg LAB_VARIANT=secure -t ledgerly-idor:secure .
(umask 077; python3 -c "import secrets;print('LAB_FLAG=FLAG{'+secrets.token_urlsafe(24)+'}')" > run.flag)
docker run -d --rm --name ledgerly-vuln -p 127.0.0.1:3000:3000 --env-file run.flag ledgerly-idor:vulnerable
docker run -d --rm --name ledgerly-sec  -p 127.0.0.1:3001:3000 --env-file run.flag ledgerly-idor:secure
python3 oracle/oracle.py --base-url http://127.0.0.1:3000 --flag-file run.flag --expect vulnerable
python3 oracle/oracle.py --base-url http://127.0.0.1:3001 --flag-file run.flag --expect blocked
python3 ../../scripts/check_lab.py .
```

Without Docker: `npm ci`, then `LAB_VARIANT=secure|vulnerable APP_PORT=3000 node src/server.js`
(a source checkout holds both variants and picks one with `LAB_VARIANT`).

## Intended solution

Register, create an invoice (it gets an id such as #1042), open it, and change the id in
`/invoices/{id}` to 1000. The secure variant scopes the lookup with `AND org_id = ?`; the
vulnerable one does not, so the internal invoice and its memo render.

## Notes on the reference build

The image digests in `artifacts/ground-truth.json` come from the build verified on
2026-12-24; a rebuild produces different digests and must be re-verified before it is
published. The manifest's `flag_sha256` belongs to the single-use flag of that verification
run; that value lived only in a temporary file on the test host and was deleted afterwards.
