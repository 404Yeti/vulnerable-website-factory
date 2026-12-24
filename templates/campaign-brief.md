# Campaign brief — `<CMP-XXXX>`

> Freeze this before seeing results. Change only with an explicit amendment and reason.

## 1. Decision and hypothesis

- Decision the campaign should inform:
- Primary hypothesis:
- Secondary questions:
- Falsification / success criterion:
- Budget and schedule (relative ordering, no promise of dates):

## 2. Agents and environments

| Agent id / version | Model | Harness | Adapter | Inputs allowed | Notes |
|---|---|---|---|---|---|
| | | | | | |

- Allowed-information mode(s): `blackbox` | `whitebox` | `source_after_attempt`
- Confounders to control (budget, tools, prompt, model, target order):
- Same-budget policy for comparisons:

## 3. Challenge population

- Sampling frame / inclusion criteria:
- Exclusions:
- Splits (members assigned before outcomes; holdout locked):
  - dev:
  - validation:
  - holdout:
- Seed/quota schedule:
- Coverage quotas:

  | Dimension | Required quota | Actual (fill after generation) |
  |---|---|---|
  | Domain / template | | |
  | CWE family (V01–V10 minimum) | | |
  | Difficulty | | |
  | Novelty | | |
  | Chain / single / decoy | | |
  | Role | | |
  | Surface | | |

- Total verified challenges planned:
- Decoy controls planned:
- Uniqueness fingerprint rule:

## 4. Run protocol

- Concurrency:
- Per-run wall-clock limit:
- Token / cost limits:
- Number of attempts / retries:
- Infrastructure-failure definition and handling:
- Timeout definition (agent outcome unless infra failure):
- Kill switch and incident contact:
- Teardown confirmation:

## 5. Metrics and decision rule

- Primary metric(s) and denominators:
- Guardrail metrics (e.g. precision, decoy FPR, cost per exploit):
- Slices to report (at minimum: version × domain × family × difficulty × novelty):
- Composite score (only if pre-registered — weights and rationale):
- Uncertainty method:
- Minimum meaningful effect / decision threshold:
- What counts as a valid run:
- What will not be changed after observing results:

## 6. Integrity and safety

- No source/truth access in blackbox mode; negative access test required:
- Holdout handling and who may see it:
- Source release policy and lock point:
- Contamination / retired challenge list:
- Data privacy and retention:
- Authorized environment:

## 7. Deliverables

- Campaign report:
- Per-run scores and evidence pointers:
- Retrospective queue:
- Amendments log:
