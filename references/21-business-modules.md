# 21 — Business modules

Milestone 3 of the composable application work. Catalog lookups, pricing, inventory, carts,
simulated checkout, activity history and notification inboxes now live in the chassis library.
The nine applications still come from the family overlays. Page layouts, challenge slots and
family-specific routes stay in those overlays.

## Files

| Path | Role |
|---|---|
| `assets/chassis/lib/catalog.js` | Product, variant and price-tier lookups on shared catalog tables |
| `assets/chassis/lib/pricing.js` | Variant price deltas, quantity tiers, line totals and cart totals |
| `assets/chassis/lib/inventory.js` | Available quantity and stock decrements |
| `assets/chassis/lib/cart.js` | Quantity checks and workspace-scoped cart reads and writes |
| `assets/chassis/lib/checkout.js` | Simulated checkout in one transaction |
| `assets/chassis/lib/activity.js` | Banking and healthcare activity writes and history reads |
| `assets/chassis/lib/notifications.js` | Banking unread activity and the healthcare notification inbox |

Family overlays load these files through `shared.js`. A generated lab resolves them from
`/chassis/lib` inside the chassis image. Rebuild the chassis after these files change.

## Interfaces

`pricing.unitPrice(product, qty, variant, tiers, mode)` returns cents. Mode `variant` adds
the selected variant delta. Mode `tier` applies the highest quantity break and ignores the
variant delta.

`inventory.available(product, variant, mode)` returns the quantity a cart line may request.
Mode `variant` uses the selected variant when one is present. Mode `product` uses product
stock. Mode `license` returns 1 when the title is available and 0 otherwise.

`cart.acceptQuantity` rejects a missing required variant, a quantity below 1, a Keel case
rule failure, an unavailable Folio title, and a quantity above available stock. `cart.add`
increases an existing line and does not recheck the combined quantity against stock.
`cart.remove` deletes a line only inside the signed-in workspace.

`checkout.place` rechecks case rules and stock, writes the order and its lines, updates stock
or issues licenses, records a Keel purchase order when a purchase-order number is supplied,
and clears that workspace cart. Those writes share one transaction. A failed check leaves
orders, stock and the cart unchanged.

`activity.recordBanking` and `activity.recordHealthcare` append a workspace history row.
`notifications.bankingInbox` reads the latest 20 activity rows for one workspace.
`notifications.markBankingRead` clears unread flags for that workspace only.
`notifications.healthcareInbox` reads the healthcare notification table for one workspace.

## Configuration

The registry records the modes the overlays already apply:

| Application | Pricing mode | Stock mode |
|---|---|---|
| Lumen | `variant` | `variant` |
| Keel | `tier` | `product` |
| Folio | `variant` | `license` |

Keel cart and checkout still require the case minimum and case size. Lumen checkout still
requires a recipient. Keel checkout still requires a purchase-order number. Folio checkout
still issues a license and does not decrement stock. Generation remains `overlay` and does
not read these configuration values yet.

## Data ownership

Shared catalog tables are `categories`, `products`, `variants` and `price_tiers`. Every
account in the lab reads the same catalog rows.

Workspace tables carry `org_id`: ecommerce `carts`, `orders`, `order_lines`, `licenses`,
`downloads` and `purchase_orders`; banking `activity`; healthcare `activity` and
`notifications`. Cart, order, activity and inbox queries filter by the signed-in workspace.

The order detail read stays in the ecommerce overlay because the challenge slot supplies
that statement. Wishlist, library, downloads and purchase-order confirmation stay in the
overlay as family workflows.

## Dependencies

Catalog requires listing. Pricing and inventory require catalog. Cart requires auth, catalog
and inventory. Checkout requires auth, cart, catalog, pricing and inventory. Orders require
auth, listing and checkout. Activity and notifications require auth.

## Performance

Measured on this machine. Generation times are the median of five runs.

| | Before | After |
|---|---:|---:|
| Nine-app generation total | 72.2 ms | 77.6 ms |
| Cached Lumen lab image build | 0.32 s | 0.54 s |

The chassis image rebuild after the library change reused cached dependency layers and
finished in under a second. Lab image builds still copy only `src/` and `public/`.

## Unchanged

One-click generation still defaults to Northgate, Lumen and Meridian. Deploy controls, slots,
flags and the validation gates are unchanged. This milestone does not compose applications,
start Reed Workshop, or add logistics or another family.

## Known limitations

- Lab generation does not assemble an application from the registry.
- Adding a cart line still does not recheck the combined line quantity against stock.
- Banking and healthcare keep separate activity and notification schemas. Ecommerce has no
  activity or notification tables.
- Healthcare notifications remain a Meridian page and still have no mark-read route.
- A lab process started outside the chassis image cannot load `/chassis/lib`.
