# 16 — Banking fidelity reference

The banking industry is the first fidelity slice. Other industries still generate the
previous chassis scaffold. Challenge difficulty stays in `lab.json` and the lab card.
The application spec is separate, in `artifacts/app-spec.json`.

## What is generated

`scripts/new_lab.py --industry banking` writes a Northgate workspace on the chassis:

- design family `banking`: rail navigation, compact tables, serif headings, local CSS only
- pages: overview, accounts, account detail, payees, transfers, statements, activity,
  notifications, settings
- a new workspace is filled with accounts, payees, ledger lines, statements and activity
- overview totals are `SUM` and `COUNT` queries, not fixed numbers
- transfers are simulated: prepare, then confirm, then the balance and activity change

The flag still lives only in statement 1000 of the internal organisation. The slot
contract is unchanged. `GET /dashboard` still renders the signed-in overview so the
existing oracle keeps working.

## Gates

Keep `check_lab.py` and `verify_lab.py`. For a running banking lab, also run:

```bash
python3 scripts/check_fidelity.py --url http://127.0.0.1:3000 --out artifacts/fidelity
```

That check signs in, walks the pages, searches, filters, pages the payee list, settles a
transfer, saves settings, and writes desktop and mobile screenshots. It needs Playwright
and a local Chrome. It does not replace the dual oracle.

The build prompt tells the agent to keep the generated product and to leave the
Dockerfile, chassis, deployment and validation scripts alone.
