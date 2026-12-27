# 17 — Ecommerce fidelity reference

`scripts/new_lab.py --industry ecommerce` writes one of three shops on the chassis.
`--ecommerce-variant` selects the product. Challenge difficulty stays in `lab.json`.
The application spec is `artifacts/app-spec.json`.

| Variant | Product | Layout | Home | Primary workflow |
|---|---|---|---|---|
| `lumen` | Lumen Atelier | storefront, editorial, comfortable | `/shop` | Variant, wishlist, cart and simulated checkout |
| `keel` | Keel Trade | trade desk, industrial, compact | `/catalog` | Case minimum, bulk price, purchase order |
| `folio` | Folio Market | gallery, library type | `/discover` | License, library and download history |

Lumen opens as a consumer collection, Keel as a trade desk, and Folio as a shelf of licensed
files. The signed-in overview follows the same split: saved pieces, purchase orders, or library
licenses and downloads. Dashboard figures are counted from those stored records.

Each shop has a catalog of 36 synthetic products, search, category filters and pagination.
Cart, orders, profile and reports are stored in SQLite. Report charts are server-rendered SVG.
Bar values come from order lines for that account. Visual assets are original SVG files copied
as text by the generator. The generator still reads overlay files as UTF-8. Locally bundled
WebP photographs are a later enhancement and need a byte-copy path; this slice does not add one.

The flag still lives only in order 1000 of the internal organisation. `GET /dashboard` renders
the signed-in overview. Anonymous `GET /orders/1000` redirects to login. Procurement stays on
the previous scaffold. Healthcare is described in `references/18-healthcare-fidelity.md`.

## Gates

An ecommerce build must pass `check_lab.py`, `verify_lab.py` and `check_fidelity.py`.
`scripts/build_challenge.py` runs the Playwright gate after the dual oracle and does not deploy
if that gate fails. A finished lab's static check reports 0 warnings when the generated
Dockerfile still has its `HEALTHCHECK`.

`scripts/benchmark_ecommerce.py` times chassis, generation, the agent stage when
`FACTORY_AGENT_CMD` is set, both oracles, Playwright and local deployment.
