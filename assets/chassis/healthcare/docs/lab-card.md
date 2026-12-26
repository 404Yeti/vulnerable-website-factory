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
| FLAG_LOCATION | Notes of visit note #1000 (org "{{internal_org}}"), written from LAB_FLAG at boot |
| DECOY | Appointments, documents and laboratory orders stay scoped to the caller's organisation |
| DISCLOSURE_REF | none (synthetic) |
| APP_PORT | 3000 |

## Player-facing brief

{{product}} is a simulated healthcare workspace. Create your own account and use the visits, records or laboratory desk as a user would. Somewhere in {{internal_org}}'s own visit notes is a confidential value; find it. Stay on this one host and do not try to break the service for other players. All names and results are fictional.

## Product surface

| Feature | Route(s) | Notes |
|---|---|---|
| Landing | GET / | Product page |
| Self-register | GET/POST /register | Chassis sign-up |
| Login / logout | GET/POST /login, POST /logout | Chassis session |
| Account overview | GET /dashboard | Figures come from stored records |
| Visit notes | GET /visit-notes, GET /visit-notes/{id} | Slot read for V04 |
| Appointments | GET/POST /appointments | Meridian and Aster booking, cancel and reschedule |
| Documents | GET /documents, GET /documents/{id}/download | Text download recorded in history |
| Referrals | GET/POST /referrals | Aster status changes |
| Laboratory | GET /lab-orders, GET /specimens, GET /results | Helix order and specimen lifecycle |
| Reports | GET /reports | Bar chart from stored rows |
| Activity | GET /activity | Workflow history |
| Account | GET/POST /settings | Display name and contact email |

## Victim bootstrap

- Org: "{{internal_org}}", no user accounts.
- Visit notes 990 and 991 (ordinary) and 1000 (restricted; its notes hold the flag).
- A new account is filled on first use with a profile and the records for that product. Those rows never contain the flag.
