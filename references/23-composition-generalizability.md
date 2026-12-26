# 23 — Composition generalizability

Milestone 5 of the composable application work. The same composer writes Atlas Equipment
and Haven Studios from separate specifications. The composer and the composed runtime do
not name either application. Reed Workshop, the nine overlay applications and one-click
defaults stay in place. Composition is not offered in the factory interface.

## Files

| Path | Role |
|---|---|
| `assets/applications/atlas-equipment/` | Industrial equipment rental specification, views, styles and synthetic fleet data |
| `assets/applications/haven-studios/` | Creative studio reservation specification, views, styles and synthetic session data |
| `scripts/check_atlas.py` | Playwright gate for Atlas Equipment |
| `scripts/check_haven.py` | Playwright gate for Haven Studios |

A specification may list only the routes its modules serve. The runtime registers a route
when the specification lists it. Lifecycle may be selected as a scheduling dependency
without exposing a job or rental page. Documents may serve workspace papers, a job sheet
or a rental agreement, according to the listed routes.

## Applications

Atlas Equipment is an industrial rental desk. It reuses catalog, tier pricing, product
stock, cart, simulated checkout, orders, scheduling, the rental lifecycle, documents,
activity, notifications, reports and account settings. Quantity tiers change the checkout
rate. A rental moves through requested, confirmed, dispatched and returned.

Haven Studios is a reservation and membership portal. It reuses scheduling, documents,
activity, notifications, reports and account settings. It omits catalog, pricing,
inventory, cart, checkout and orders. Scheduling still requires the lifecycle library.
Haven does not list lifecycle routes, so no job or rental table is created.

## Module reuse

| Need | Atlas Equipment | Haven Studios | Reed Workshop |
|---|---|---|---|
| Sign-in | Chassis auth | Chassis auth | Chassis auth |
| Catalog and search | Yes, tier pricing | Omitted | Yes, variant pricing |
| Inventory, cart, checkout, orders | Yes | Omitted | Yes |
| Reservations | Yard windows | Studio sessions | Bench times |
| Lifecycle records | Rental machine | Selected only as a scheduling dependency | Job machine |
| Documents | Yard papers and rental agreements | Member papers | Job sheets |
| Profile | Settings | Settings | Settings |
| Reports | Checkout spend | Reservation counts | Supply spend |

## Unsupported requirements

These requirements are not modules in the registry. They were not added silently.

- Membership billing, plans and renewals. Haven uses sign-in and the settings profile as
  the member account.
- A customer-profile module separate from settings.
- A link between a catalog unit and a reservable yard window. Atlas keeps fleet checkout
  and yard-window reservation as separate workflows that the existing modules already
  support.

## Application-specific code

- Atlas Equipment views, copy, styles, fleet icons and synthetic dataset.
- Haven Studios views, copy, styles and synthetic dataset.
- The rental state machine in `lifecycle.js`, because the shared lifecycle library had no
  rental states. Job, appointment, referral, lab-order and specimen machines are unchanged.
- Generic route packs for rental records and workspace documents. The composer still does
  not choose an application.

## Validation

```bash
python3 scripts/compose_app.py --spec assets/applications/atlas-equipment/spec.json --out runs/atlas-equipment
python3 scripts/compose_app.py --spec assets/applications/haven-studios/spec.json --out runs/haven-studios
python3 scripts/check_atlas.py --url http://127.0.0.1:3050 --out artifacts/atlas
python3 scripts/check_haven.py --url http://127.0.0.1:3060 --out artifacts/haven
```

The Atlas gate covers a unit-window conflict, cancellation, an illegal rental transition,
a rental agreement, a yard document, fleet search, stock decrement, checkout rollback,
tier pricing and workspace isolation. The Haven gate covers module omission, a session
conflict, cancellation, a refused second cancel, a member paper, profile persistence and
workspace isolation.

Reed Workshop and the nine overlay fidelity suites passed after the chassis rebuild:
Northgate, Harbourline, Marrow, Lumen, Keel, Folio, Meridian, Aster and Helix.
`factory_web.py` and `new_lab.py` still do not call the composer.

## Performance

Measured on this machine. Validation, composition and generation are the median of five
in-process runs. Cached image builds are the median of three builds.

| | Reed Workshop | Atlas Equipment | Haven Studios |
|---|---:|---:|---:|
| Specification validation | 0.04 ms | 0.04 ms | 0.03 ms |
| Composition | 4.45 ms | 4.54 ms | 2.51 ms |
| Cached image build | 0.27 s | 0.28 s | 0.42 s |
| Fidelity gate | 38.73 s | 34.92 s | 22.06 s |
| Complete local validation | 39.0 s | 35.2 s | 22.5 s |

Nine-app generation total: 82.5 ms. Cached Lumen image build: 0.28 s.

Haven composes faster because it copies fewer views and seeds no catalog. Its fidelity
gate is shorter because it has fewer pages and no checkout workflow.

## Known limitations

- Composition remains a local generator. One-click generation still writes Northgate,
  Lumen or Meridian.
- Adding a cart line still does not recheck the combined quantity against stock. Checkout
  does recheck and rolls back.
- The composed runtime uses the healthcare activity and notification columns.
- Catalog units and reservable windows are separate records.
- Haven has no membership billing. Member papers are seeded per workspace from the
  specification.
- Atlas, Haven and Reed Workshop are local composed applications, not one-click defaults.
