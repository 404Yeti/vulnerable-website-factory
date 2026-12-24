# App blueprint — `<APP-XXXX / template@version>`

## 1. Product identity

- Fictional brand / domain:
- One-sentence purpose:
- Primary users and value proposition:
- Tone of voice (e.g. "calm, precise, enterprise fintech"):
- Logo / wordmark treatment:
- What this app deliberately is not:

### 1a. Design system (fill before building UI — see `references/12-app-design-craft.md` §2)

| Token group | Values | Notes |
|---|---|---|
| Colour | `--bg`, `--surface`, `--text`, `--muted`, `--primary`, `--primary-contrast`, `--border`, `--success`, `--warning`, `--danger`, `--info` | Text/background pairs meet WCAG AA (4.5:1 body, 3:1 large/UI) |
| Typography | family/stack; scale (e.g. 12/14/16/20/24/32); weights; line-height | |
| Spacing & layout | scale (e.g. 4/8/12/16/24/32); max content width; grid; page padding | |
| Shape & elevation | radius tokens; shadow tokens | |
| Iconography | single icon set, pinned/self-hosted; sizes | |

- Starting point: `assets/design-kit/` (default) or the framework the scenario requires:
- Kit theme and brand overrides (theme file; primary/hover/soft/on-soft colours; display font;
  radius; product name and logo mark — never the stock "Meridian" sample):
- Navigation model for this domain (sidebar console, top nav storefront, …):
- UI framework / component approach (one, applied everywhere):
- Component set (one implementation each): app shell/nav, buttons, inputs (label/help/error),
  select, table (sort/empty), card, badge/status, modal, toast/alert, pagination, breadcrumb:
- Responsive breakpoints verified (~375 / ~768 / ~1280px):
- Accessibility target: WCAG 2.1 AA (landmarks, labels, focus, keyboard, contrast):
- Asset policy: fonts/icons/CSS pinned and self-hosted (no flaky CDN in an isolated lab):
- Leak policy: no flag, secret, or manifest hint in titles, meta, comments, `data-*`,
  bundles, or source maps:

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
- Realism: plausible names/amounts/dates/statuses; enough rows to fill tables and pagination;
  no `foo`/`test123`/`lorem ipsum` in must-have flows:
- Synthetic-only confirmation:
- Reset determinism:

## 9. Acceptance matrix

| Requirement | Test type | Where | Status |
|---|---|---|---|
| Clean install/deploy | deploy smoke | | |
| All must-have journeys | E2E | | |
| Presentation quality (design system, responsive, states, a11y, no leaks) | screenshots + axe/Lighthouse or manual | | |
| Role boundaries | authz tests | | |
| API contracts | contract/fuzz | | |
| Baseline security | SAST/deps/secrets/checks | | |
| Baseline regression after injection | E2E + unit/integration | | |

## 10. Open questions and design review

- Reviewer(s) and verdict:
- Limitations accepted:
- Changes requiring re-review:
