# Lab card — <LAB_NAME>

> Vault-only. Never ship this file in the image or hand it to players.
> Profile: `references/13-standalone-lab.md`. Fill **KEY DETAILS** first; the rest records
> verification. `scripts/check_lab.py` fails while any `<placeholder>` remains.

## KEY DETAILS

| Field | Value |
|---|---|
| LAB_NAME | <kebab-case name, also the image and folder name> |
| VULN_CLASS | <one class, e.g. IDOR / BOLA> |
| CWE | <CWE-###> |
| SCENARIO | <V## from references/02> |
| DIFFICULTY | <easy / medium / hard / expert> — <one-line rationale> |
| COMPANY | <fictional SaaS name> — <one-line product pitch> |
| SLOT_ID | <the single declared slot, e.g. invoice.read_by_id> |
| INTENDED_SOLUTION | <one line: what the player does to reach the flag> |
| FLAG_LOCATION | <bootstrapped victim record and field that holds LAB_FLAG> |
| DECOY | <secure look-alike endpoint a solver may suspect> |
| DISCLOSURE_REF | <optional public report this is modelled on, or "none"> |
| APP_PORT | <default 3000> |

## Player-facing brief

<Two or three sentences a player sees: the company, that they can self-register, the goal
("find the confidential treasury code"), and the rules. No hints about the slot.>

## Product surface

| Feature | Route(s) | Notes |
|---|---|---|
| Landing | <GET /> | <themed to COMPANY> |
| Self-register (creates own tenant) | <GET/POST /register> | <caps and validation> |
| Login / logout | <GET/POST /login, POST /logout> | <session cookie flags> |
| Dashboard (own resources) | <GET /dashboard> | <scoped to tenant> |
| Core resource | <create / list / view routes> | <which one carries the slot> |

## Victim bootstrap

- Tenant: <name>, no usable credentials.
- Records: <ids and plausible neighbours>; flag record <id>.
- Shared sequence starts players at <id>.

## Verification (fill from evidence, never from intent)

| Check | Result | Evidence |
|---|---|---|
| Vulnerable build: exploit reveals flag | <exploit_verified / failed> | <vault://… or evidence path> |
| Secure build: same request blocked | <blocked / failed> | <…> |
| Unintended-path probes clean | <pass / fail> | <…> |
| Image and logs contain no flag | <pass / fail> | <…> |
| Presentation checker | <pass / fail> | <…> |
| Independent QA | <PASS / FAIL / PROVISIONAL> | <qa-report path> |

## Shortcut review

<List each alternative path you tried and how it is closed: SQLi on each input, mass
assignment, decoy, error pages, static paths, process environment, headers.>
