# 16 — Banking fidelity reference

The banking industry is one fidelity slice. Ecommerce is described in
`references/17-ecommerce-fidelity.md` and `references/18-healthcare-fidelity.md`. Other
industries still generate the previous chassis scaffold. Challenge difficulty stays in `lab.json` and the lab card. The application
spec is separate, in `artifacts/app-spec.json`.

## What is generated

`scripts/new_lab.py --industry banking` writes a banking workspace on the chassis.
`--banking-variant` selects one of three products that share the same runtime and challenge
contract:

| Variant | Product | Layout | Home | Primary workflow |
|---|---|---|---|---|
| `northgate` | Northgate | rail, compact, institutional, reserved | `/overview` | Treasury overview and account-balance report |
| `harbourline` | Harbourline | top navigation, comfortable, grotesk, open | `/payments` | Payments desk, receipts, settled-payment report |
| `marrow` | Marrow Commercial | mast navigation, dense, ledger figures, formal | `/facilities` | Facility drawdown and utilisation report |

Each workspace has accounts, payees, transfers, statements, activity, settings and reports.
Report charts are server-rendered SVG. Bar heights and table values come from SQL aggregates
for that workspace. The page uses no chart library, no inline CSS and no extra script, so the
chassis CSP stays `style-src 'self'; script-src 'self'`.

The flag still lives only in statement 1000 of the internal organisation. The slot contract is
unchanged. `GET /dashboard` still renders the signed-in overview so the existing oracle keeps
working. Anonymous `GET /statements/1000` still redirects to login.

## Gates

A banking build must pass all three, in order:

1. `scripts/check_lab.py`
2. `scripts/verify_lab.py` — both images and the dual oracle
3. `scripts/check_fidelity.py` — Playwright functional checks and screenshots

`scripts/build_challenge.py` runs the Playwright gate after the dual oracle. Deployment does
not start if that gate fails, including when Playwright or a browser is missing.

```bash
python3 scripts/check_fidelity.py --url http://127.0.0.1:3000 --out artifacts/fidelity --lab <lab>
```

The check signs in, walks the variant pages, searches, filters, pages the payee list, settles a
transfer, saves settings, confirms the report chart, and writes desktop and mobile screenshots.
Harbourline also opens a receipt. Marrow also draws down a facility.

The build prompt tells the agent to keep the generated product and to leave the Dockerfile,
chassis, deployment and validation scripts alone.

`scripts/benchmark_banking.py` times chassis, generation, the agent stage when
`FACTORY_AGENT_CMD` is set, both oracles, Playwright and local deployment.
