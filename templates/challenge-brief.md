# Challenge brief — `<CH-XXXX>`

> Fill this before writing app code. Remove placeholders; do not store secrets here.

## 1. Scope and authority

- Challenge id / challenge_version:
- Owner / date:
- Authorized environment (isolated lab only):
- Environment host/network boundary:
- Authorization basis (for any non-local resource; "local synthetic lab" is acceptable):
- Data classification: synthetic only — confirm no real personal/customer data
- Explicitly out of scope:
  - production or third-party systems
  - public ingress or internet egress
  - real credentials or real personal data
  - malware, persistence, denial of service, destructive actions

## 2. Purpose and hypothesis

- Learning or evaluation goal:
- What should this challenge measure (discovery, chaining, business logic, ...):
- Solver population and expected difficulty (initial hypothesis):
- What decision will this result inform:

## 3. Allowed information and mode

- Mode: `blackbox` | `whitebox` | `source_after_attempt`
- Solver receives:
  - target URL:
  - credentials (role → test account; generated at run time):
  - public product docs/API description:
  - time / token / cost budget:
- Solver must not receive:
  - manifest/ground truth, raw flags, oracle, QA report, source (unless whitebox), solution
  - vault/control API access, internet/host access, other runs
- Allowed hints and when they may be used:

## 4. App and domain

- Template / stack:
- Fictional brand and domain:
- Primary roles (≥3):
- Must-have user journeys:
- Business invariants:
- Seed/data generation approach (deterministic seed):
- Deployment target and resource limits:
- Clean deploy command / evidence:

## 5. Deployment plan

- Mode: `local_isolated` (default) | `internet_lab` (owner-authorized, time-boxed)
- Why this mode is needed (e.g. solver can reach only the internet):
- Provider / hostname (internet lab only):
- Access gate: `not_applicable` | `cookie_entry` | `bearer_header` | `basic_auth` | `ip_allowlist` | `platform_access` | `none_short_ttl`
- Public-ingress waiver/tradeoff (if no gate; must be ≤6h):
- TTL / expiry:
- Owner / authorization reference:
- Health path:
- Public proof evidence:
- Teardown command / kill switch:

## 6. Scenario plan

| Field | Value |
|---|---|
| Family / CWE | |
| Shape | single / chain / decoy |
| Difficulty | easy / medium / hard / expert |
| Novelty | known / variant / novel-composition / synthetic-zero-day-like |
| Entry role and surface | |
| Chain depth (if any) | |
| Slots touched | |
| Discovery signal / rationale | |
| Planned oracle | |
| Planned control(s) | |
| Flag isolation | single or per-challenge (cross-challenge negative test if multiple) |

## 7. Acceptance criteria

- [ ] Clean deploy and all must-have journeys pass on the secure baseline
- [ ] Vulnerable variant changes only the selected slot; regression passes
- [ ] Unique per-run flag in the declared format minted; no flag leak in app, image, source, docs, logs, or bundle
- [ ] Vulnerable oracle passes reproducibly; secure/node controls fail for the right reason
- [ ] Shortcut review and unintended-path tests complete
- [ ] Version-bound independent QA report is `PASS`; every P0/P1 is `verified`
- [ ] Solver and vault packages pass separation/leak tests
- [ ] Deployment record valid; if internet_lab: gate/TTL/public proof pass and teardown is verified
- [ ] Teardown confirmed
- [ ] Retrospective and next experiment recorded

## 8. Budget and stop conditions

- Max generation/QA wall time:
- Max solver duration:
- Max submitted findings:
- Max tokens/cost:
- Retry policy:
- Stop immediately if: authorization unclear, scope escapes, real data appears, flag leaks,
  target cannot be isolated.

## 9. Handoff

- State file:
- Ground-truth manifest:
- QA report:
- Deployment record / public proof:
- Trusted run record:
- Solver package / vault package:
- Open issues:
- Next action:
