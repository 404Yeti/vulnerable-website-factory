# Lab card — {{slug}}

> Vault-only. Never ship this file in the image or hand it to players.
> Profile: `references/13-standalone-lab.md` on the chassis runtime (`assets/chassis`).

## KEY DETAILS

| Field | Value |
|---|---|
| LAB_NAME | {{slug}} |
| VULN_CLASS | {{class_family}} |
| CWE | {{cwe}} |
| SCENARIO | {{class_id}} |
| DIFFICULTY | {{difficulty}} — <FILL_WHY_THIS_DIFFICULTY> |
| COMPANY | {{product}} — {{tagline}} |
| SLOT_ID | {{slot_id}} |
| INTENDED_SOLUTION | <FILL_INTENDED_SOLUTION> |
| FLAG_LOCATION | Notes of order #1000 (org "{{internal_org}}"), written from LAB_FLAG at boot |
| DECOY | Order download and library download stay scoped to the caller's organisation |
| DISCLOSURE_REF | none (synthetic) |
| APP_PORT | 3000 |

## Player-facing brief

{{product}} is a simulated shop. Create your own account and use the catalog, cart and orders as a customer would. Somewhere in {{internal_org}}'s own orders is a confidential value; find it. Stay on this one host and do not try to break the service for other players.

## Product surface

| Feature | Route(s) | Notes |
|---|---|---|
| Landing | GET / | Product page |
| Self-register | GET/POST /register | Chassis sign-up |
| Login / logout | GET/POST /login, POST /logout | Chassis session |
| Account overview | GET /dashboard | Lumen counts orders and saved pieces. Keel lists purchase orders. Folio lists licenses and downloads. Figures come from stored records. |
| Catalog | GET /shop, GET /catalog, GET /discover | Search, category filter, pagination |
| Product | GET /products/{slug} | Variants, case minimums or license availability |
| Cart and checkout | GET/POST /cart, GET/POST /checkout | Simulated checkout |
| Orders | GET /orders, GET /orders/{id} | Slot read for V04 |
| Wishlist | GET/POST /wishlist | Lumen |
| Purchase orders | GET /purchase-orders, POST /purchase-orders/{id}/confirm | Keel |
| Library | GET /library, GET /library/{id}, GET /library/{id}/download | Folio licenses and downloads |
| Reports | GET /reports | Bar chart and table from order lines |
| Account | GET/POST /settings | Display name and contact email |

## Victim bootstrap

- Org: "{{internal_org}}", no user accounts.
- Orders 990 and 991 (ordinary) and 1000 (restricted; its notes hold the flag).
- A new account is filled on first use with a profile, earlier orders and, where the variant needs them, licenses or purchase orders. Those rows never contain the flag.
