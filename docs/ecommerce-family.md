# Ecommerce family

This slice adds three generated shops on the existing chassis. Banking routes, slots and
the runtime flag are unchanged. Healthcare and procurement stay on the scaffold.

## Products

| | Lumen Atelier | Keel Trade | Folio Market |
|---|---|---|---|
| Role | Premium consumer storefront | Wholesale purchasing desk | Digital marketplace and library |
| Home | `/shop` card grid | `/catalog` trade table | `/discover` title gallery |
| Landing | Collection hero and featured pieces | Case quantities, bulk prices, purchase orders | Shelf collections |
| Overview | Orders, spend, saved pieces | Open purchase orders and confirmed invoices | Licenses, downloads, library spend |
| Workflow | Variants, stock, wishlist, simulated checkout | Case minimum, price tiers, purchase-order confirm | License, library, download history |

Each catalog has 36 synthetic products, six categories, search, filters and pagination.
Prices, variant stock, case sizes, availability and seeded orders come from the same catalog
records. Dashboard and report values are counted from stored rows.

Product art is original SVG copied as text by the generator. Locally bundled WebP photographs
need a byte-copy path. That support is a later enhancement; this slice does not change the
asset-copying architecture.

## Functional results

Each lab was finished with the V04 slot, then checked with `check_lab.py`, `verify_lab.py`
and `check_fidelity.py`.

| Check | Lumen | Keel | Folio |
|---|---|---|---|
| Static gate | pass, 0 warnings | pass, 0 warnings | pass, 0 warnings |
| Dual oracle | pass | pass | pass |
| Playwright fidelity | pass | pass | pass |
| Search, category filter, page 2 | pass | pass | pass |
| Variant, wishlist and checkout | pass | — | — |
| Minimum quantity and purchase-order confirm | — | pass | — |
| Library, license download and download history | — | — | pass |
| Second account isolation | pass | pass | pass |
| Anonymous order 1000 | redirects to login | same | same |

Banking regression on the same chassis also passed for Northgate, Harbourline and Marrow:
static gate, dual oracle and Playwright fidelity.

## Generation timings

Measured on this machine. No coding-agent CLI was installed, and `FACTORY_AGENT_CMD` was
unset, so the agent stage is recorded as unavailable. The V04 finish used by the gates was
timed as a scripted stand-in. Those fractions of a second are not model latency.

Warm cache keeps the chassis image. Cold cache removes that image and rebuilds it. Docker
layer cache stayed present, so the cold chassis rebuild reused cached layers.

| Stage | Lumen warm | Lumen cold | Keel warm | Folio warm |
|---|---:|---:|---:|---:|
| Chassis ensure | 0.50s | 0.37s | 0.08s | 0.08s |
| Generate | 0.02s | 0.02s | 0.01s | 0.01s |
| Agent CLI | unavailable | unavailable | unavailable | unavailable |
| Scripted V04 finish | 0.00s | 0.00s | 0.00s | 0.00s |
| `check_lab.py` | 0.06s | 0.06s | 0.06s | 0.06s |
| `verify_lab.py` | 3.78s | 3.37s | 3.38s | 3.46s |
| Playwright fidelity | 22.18s | 22.06s | 21.09s | 21.85s |
| Local deploy | 2.58s | 2.62s | 2.63s | 2.62s |
| Total recorded | 29.12s | 28.50s | 27.25s | 28.08s |

A chassis rebuild with `docker build --no-cache` took 13.56s. That figure is the chassis
image only.

## Reusable pieces

- Chassis sign-up, sessions, CSP, slot selection and dual oracle.
- Ecommerce catalog loader, cart pricing, order writes and server-rendered report chart.
- Family stylesheet with separate Lumen, Keel and Folio layouts.
- Playwright fidelity gate, extended from banking to ecommerce workflows.
- `scripts/benchmark_ecommerce.py` for warm and cold pipeline timings.

## Limitations

- The three shops share one schema and the `/orders` challenge contract. Diversity is in
  landing, navigation, catalog layout, overview and checkout workflow.
- Illustrations are simple original SVG drawings. They are not photographs.
- Keel tables scroll sideways on a narrow screen. The stock column sits past the first view.
- The generator still copies overlay files as UTF-8 text, so binary images are not bundled.
- No model-backed timing was recorded.
- A failed fidelity or oracle gate blocks deploy. This slice does not start another family.
