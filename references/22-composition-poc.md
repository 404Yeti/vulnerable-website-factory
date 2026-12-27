# 22 — Composition proof of concept

Milestone 4 of the composable application work. A specification-driven composer writes a
local chassis lab from the module registry. Reed Workshop is the reference application for
that composer. The nine overlay applications, one-click defaults and deploy controls stay
unchanged. Composition is not offered in the factory interface.

## Files

| Path | Role |
|---|---|
| `scripts/compose_app.py` | Validates a specification and writes a chassis lab |
| `assets/compose/runtime.js` | Generic routes that call the chassis libraries |
| `assets/compose/app.js` | Lab entry that loads the written specification |
| `assets/applications/reed-workshop/` | Reed Workshop specification, views, styles and synthetic data |
| `scripts/check_composed.py` | Playwright gate for the composed application |

The composer does not name Reed Workshop. The specification path is an argument.

## Validation

`compose_app.validate_spec` rejects an unsupported module, a missing dependency, a
conflicting route and an invalid configuration. A route must be owned by a selected module
and must be one the generic runtime can serve. Configuration is checked against the
registry field types and enums.

```bash
python3 scripts/compose_app.py --spec assets/applications/reed-workshop/spec.json --out runs/reed-workshop
docker build -t reed-workshop runs/reed-workshop
docker run --rm -p 127.0.0.1:3000:3000 reed-workshop
```

The generated lab runs on the chassis image. Rebuild the chassis after `lifecycle.js`,
`schedule.js` or `notifications.js` changes.

## What is reused

| Need | Reused module |
|---|---|
| Registration and sign-in | Chassis auth |
| Supply catalog, search and filters | `catalog.js`, `query.js` |
| Prices | `pricing.js` in variant mode |
| Stock checks and decrements | `inventory.js` in product mode |
| Cart | `cart.js` |
| Simulated checkout | `checkout.place`, including the stock-failure rollback |
| Order history | Workspace `orders` and `order_lines` written by checkout |
| Bench conflicts | `schedule.slotTaken` and `schedule.openSlots`, with reserved as the active status |
| Job states | `lifecycle.js` machine `job` |
| Job sheets | `documents.documentText` |
| Activity and inbox | Healthcare-shaped `activity.js` and `notifications.js` |
| Spend chart | `chart.js` |
| Account settings | Registry settings contract; the write stays in the composed runtime |

Supply stock is shared reference data. Carts, orders, reservations, jobs, activity,
notifications and profiles stay inside one workspace. Checkout still recomputes price and
stock inside one transaction.

## Application-specific code

These pieces could not be composed from an existing module implementation:

- Reed Workshop views, copy, styles and synthetic dataset. The business modules are
  libraries, not pages, and the nine applications keep their own layouts.
- Generic HTTP routes in `assets/compose/runtime.js`. Catalog, cart, checkout, scheduling,
  lifecycle and documents had no shared route pack. Clinic appointment routes and shop
  routes stay in the family overlays.
- Workshop tables for benches, slots, reservations and jobs. Healthcare appointment tables
  include clinic fields the workshop does not use.
- The job sheet download route. The documents library renders text; the family download
  routes stay in the healthcare overlay.
- Inventory is a read of shared stock. Customers cannot edit that stock, because a write
  from one workspace would change every account's cupboard. Checkout remains the write path.

## Fidelity

```bash
python3 scripts/check_composed.py --url http://127.0.0.1:3000 --out artifacts/composed
```

The gate covers a reservation conflict, cancellation, an illegal job transition, a job
sheet download, supply search, stock decrement, checkout rollback and cross-workspace
isolation. `check_fidelity.py` still dispatches only the nine overlay applications.

## Performance

Measured on this machine. Generation and composition times are the median of five in-process runs.

| | Time |
|---|---:|
| Nine-app generation total | 74.0 ms |
| Reed Workshop composition | 3.8 ms |
| Cached Lumen lab image build | 0.25 s |
| Cached Reed Workshop image build | 0.30 s |
| Reed Workshop fidelity gate | 38.9 s |

The nine overlay fidelity suites passed after the chassis rebuild: Northgate, Harbourline,
Marrow, Lumen, Keel, Folio, Meridian, Aster and Helix.

## Known limitations

- Composition is a local generator. One-click generation still writes Northgate, Lumen or
  Meridian.
- Adding a cart line still does not recheck the combined quantity against stock. Checkout
  does recheck and rolls back.
- The composed runtime uses the healthcare activity and notification columns. Banking
  activity columns are unchanged.
- A lab process started outside the chassis image cannot load `/chassis/lib`.
- Reed Workshop is a local proof of concept and is not a tenth one-click application.
