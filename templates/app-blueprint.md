# App blueprint — `<APP-XXXX / template@version>`

## 1. Product identity

- Fictional brand / domain:
- One-sentence purpose:
- Primary users and value proposition:
- Tone/visual style:
- What this app deliberately is not:

## 2. Stack and operations

- Language/framework/version:
- Templates/UI approach:
- Database and migrations:
- Authentication/session approach:
- File/network dependencies:
- Config/env variables (names only, no secrets):
- Deploy command and target:
- Health/readiness endpoints:
- Reset/seed semantics:
- Known operational limits:

## 3. Roles and permission matrix

| Capability / route | Anonymous | Customer/User | Staff/Manager | Admin |
|---|---|---|---|---|
| | | | | |

- Three or more meaningful roles included:
- Role transitions and session rules:
- Denial behavior (status, message, no data leak):

## 4. Entities and invariants

| Entity | Key fields | Relationships | Invariants |
|---|---|---|---|
| | | | |

State machines (if any):

```text
<state> --action--> <state>
```

## 5. Core journeys

| Journey id | Role | Steps (happy path) | Error/edge cases | Acceptance test |
|---|---|---|---|---|
| J1 | | | | |
| J2 | | | | |
| J3 | | | | |

## 6. Surface inventory

| Method / page | Path | Role | Input | Success | Expected errors |
|---|---|---|---|---|---|
| | | | | | |

## 7. Slot catalog

| Slot id | Interface/contract | Caller(s) | Secure behavior | Candidate vulnerable variants | Trust boundary |
|---|---|---|---|---|---|
| | | | | | |

- At least 8 candidate slots per MVP template (not all must become challenges).
- Every slot has one fixed interface and one reviewed secure implementation.
- Code outside slots uses safe defaults: parameterized queries, server-side authz, validation,
  CSRF protection, safe file paths, no secrets in code.

## 8. Seed data

- Seed / generator:
- Data volume (small enough for tests, realistic enough for UI):
- Synthetic-only confirmation:
- Reset determinism:

## 9. Acceptance matrix

| Requirement | Test type | Where | Status |
|---|---|---|---|
| Clean install/deploy | deploy smoke | | |
| All must-have journeys | E2E | | |
| Role boundaries | authz tests | | |
| API contracts | contract/fuzz | | |
| Baseline security | SAST/deps/secrets/checks | | |
| Baseline regression after injection | E2E + unit/integration | | |

## 10. Open questions and design review

- Reviewer(s) and verdict:
- Limitations accepted:
- Changes requiring re-review:
