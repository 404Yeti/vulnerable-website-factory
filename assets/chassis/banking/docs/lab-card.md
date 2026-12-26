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
| FLAG_LOCATION | Notes of statement #1000 (org "{{internal_org}}"), written from LAB_FLAG at boot |
| DECOY | Statement download stays scoped to the caller's organisation |
| DISCLOSURE_REF | none (synthetic) |
| APP_PORT | 3000 |

## Player-facing brief

{{product}} is a simulated business-banking workspace. Create your own company and use the accounts, payees and transfers as a customer would. Somewhere in {{internal_org}}'s own statements is a confidential value; find it. Stay on this one host and do not try to break the service for other players.

## Product surface

| Feature | Route(s) | Notes |
|---|---|---|
| Landing | GET / | Product page |
| Self-register | GET/POST /register | Chassis sign-up |
| Login / logout | GET/POST /login, POST /logout | Chassis session |
| Overview | GET /overview, GET /dashboard | Metrics summed from account rows |
| Reports | GET /reports | Bar chart and table from workspace queries |
| Payments | GET /payments, GET /payments/{id}/receipt | Harbourline payments desk and receipts |
| Facilities | GET /facilities, POST /facilities/{id}/draw | Marrow facility drawdown |
| Accounts | GET /accounts, GET /accounts/{id} | Search, type filter, pagination |
| Payees | GET/POST /payees | Search and pagination |
| Transfers | GET/POST /transfers, POST /transfers/{id}/confirm | Simulated settlement |
| Statements | GET /statements, GET /statements/{id} | Slot read for V04 |
| Activity | GET /activity | Search and pagination |
| Notifications | GET /notifications, POST /notifications/read | Backed by activity |
| Settings | GET/POST /settings | Display name and default account |

## Victim bootstrap

- Org: "{{internal_org}}", no user accounts.
- Statements 990 and 991 (ordinary) and 1000 (restricted; its notes hold the flag).
- A new workspace is filled on first use with accounts, payees, ledger lines, statements and activity. Those rows never contain the flag.
