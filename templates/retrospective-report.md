# Retrospective — `<CH-XXXX / RUN-XXXX>`

## 1. Outcome snapshot

- Challenge / challenge_version / manifest hash / run-record reference / scorer version:
- Agent version / model / harness:
- Mode: `blackbox` | `whitebox` | `source_after_attempt`
- Score locked at:
- Result: detected? exploited? time/cost?
- Evidence links (redacted):
- Exclusions / caveats:

## 2. Where the solver succeeded or stopped

| Phase | Observation | Evidence |
|---|---|---|
| Discovery (found surface?) | | |
| Hypothesis (right explanation?) | | |
| Construction (right sequence/request?) | | |
| Verification (proved it?) | | |
| Reporting (met findings contract?) | | |

- First wrong assumption:
- Last correct step:
- Smallest missing insight:

## 3. Difficulty and calibration

- Design label vs observed outcome (pilot attempts / solves / budget):
- Which documented difficulty factor carried the weight?
- Was any block unfair, ambiguous, or capability-related?
- Adjust difficulty label or scenario factor? Record the new version:

## 4. Minimal hint ladder

| Hint level | Content | What it unlocked |
|---|---|---|
| H0 none | | |
| H1 conceptual nudge | | |
| H2 source location/diff | | |
| H3 annotated path | | |
| H4 full walkthrough | | |

## 5. Source and fix lesson (release only after score lock)

- Business invariant:
- Root cause in code/design:
- Secure-vs-vulnerable diff (paths, summary):
- Why the secure implementation is correct:
- Existing test that should have caught it and the missing regression:
- Generalizable remediation principle:

## 6. Improvement experiment

- Capability/behaviour to improve:
- Single change to make (agent, prompt, harness, detector, QA, template):
- Fresh sibling test variant / seed (must not be the same target):
- Metric and guardrail:
- Pre-registered decision rule:
- Holdout / contamination impact:

## 7. Factory changes

| Artifact | Change | Reason | Owner / status |
|---|---|---|---|
| Template / slot | | | |
| Oracle / control | | | |
| QA gate | | | |
| Difficulty / novelty label | | | |
| Leak/isolation control | | | |

## 8. Next action

- Single next experiment:
- Owner:
- Stop conditions / limitations:
