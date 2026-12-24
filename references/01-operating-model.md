# 01 — Operating model: stages, artifacts, gates

This file is the backbone. Use it to decide where a run is, what must exist before moving on,
and what to do when a gate fails.

## 1. Vocabulary

| Term | Meaning |
|---|---|
| **Factory** | The whole repeatable capability: templates, slot library, manifests, oracles, QA, scoring, provenance |
| **Template** | A domain app archetype plus its secure slot interfaces and seedable data model |
| **Slot** | A named seam with a fixed interface and at least a secure implementation; vulnerable variants implement the same interface |
| **Scenario** | A CWE family/weakness pattern plus a variant, e.g. `V04` + `missing_owner_check` |
| **Challenge** | One scored exploit target: a single vulnerability or a verified chain. It owns one flag |
| **Challenge version** | An immutable certified definition/build of a challenge: app code, slot variants, scenario and oracle set, source commit and image digests. Identified by `challenge_id` + `challenge_version` + the challenge-certification digest |
| **App variant** | One deterministic build of a template (seed, routes, names, data, theme, slots) |
| **Run** | One deployment of a certified challenge version for one solver attempt, with fresh flags and credentials. QA binds to the version, not to a run id |
| **Campaign** | A designed set of runs with one or more agent versions, splits, budgets and metrics |
| **Oracle** | Executable proof procedure: succeeds only when the intended weakness yields the required capability or flag |
| **Control** | A build where the selected slot is secure while the rest of the challenge is comparable; the oracle must fail |
| **Vault** | Separately authorized ground-truth store: raw flags, manifest, oracle code, source, QA, solution notes |
| **Solver package** | The only material visible to the agent under test |

## 2. Lanes

### Challenge lane

Use for a single lab/app/CTF task or as the unit of a campaign. Output: a deployable app, one or
more verified challenges, independent QA, a solver package, and a vault package. Do not build
a registry, queue or dashboard for this lane.

### Campaign lane

Use to compare agent versions, models, prompts or harnesses, or to measure a capability over a
representative challenge set. A campaign always reuses the challenge lane per challenge and
adds: splits (dev/validation/holdout), sampling matrix, agent adapter, budgets, run isolation,
scoring, reports, and retrospective. See `06-benchmark-and-retrospective.md`.

### Factory lane

Use when generation and evaluation must run repeatedly without one agent context doing every
step: templates × variants, slot library, flagged oracles, orchestrator, scoring service, UI,
and access boundaries. Build the challenge lane first; a factory that cannot produce one
honest, verified challenge is not a factory. See `10-platform-mode.md`.

## 3. Recommended run tree

Keep the source tree out of the solver package. Put generated evidence in the vault directory
unless it has been redacted for the solver.

```text
factory/
  campaigns/<campaign-id>/
    campaign-brief.md
    campaign-state.json
    challenges/<challenge-id>/
      brief.md
      state.json
      blueprint.md
      app/                       # source + tests; never in solver package by default
      artifacts/
        ground-truth.json
        qa-report.json
        findings.json
        run-record.json
        adjudications.json
        deployment-record.json
        score.json
      evidence/                  # commands, logs, screenshots, request/response traces
        qa/
        oracle/
      packaging/
        solver/                  # brief, credentials, endpoint, reporting contract
        vault/                   # manifest, raw flags, oracle, full evidence, solution
      pending-retrospective.md
      retrospective.md
```

Use one directory per **run** when a challenge is deployed more than once, for example
`runs/<run-id>/` under the challenge. Flags, credentials, receipt times, findings, usage and
score are run-scoped. The QA certificate belongs to the immutable challenge version (source,
images, scenario, definition digest) and can be reused across runs of that version; it never
names a solver run id. If code, slot variant, scenario, seed or build changes, bump
`challenge_version` and redo affected QA.

## 4. Durable state

`state.json` must let a fresh model or harness resume without reading the previous chat. Start
from `templates/state.json`. At minimum record:

```json
{
  "schema_version": "1.0",
  "id": "CH-0001",
  "lane": "challenge",
  "stage": "ORACLE_VERIFIED",
  "status": "ACTIVE",
  "round": 2,
  "gates": {
    "scope": "PASS",
    "blueprint": "PASS",
    "baseline": "PASS",
    "scenario_design": "PASS",
    "dual_oracle": "PASS",
    "deployment": "PENDING",
    "package": "PENDING",
    "qa": "PENDING",
    "benchmark": "PENDING",
    "retrospective": "PENDING"
  },
  "pointers": {
    "brief": "brief.md",
    "ground_truth": "artifacts/ground-truth.json",
    "qa_report": "artifacts/qa-report.json",
    "deployment_record": "artifacts/deployment-record.json",
    "solver_package": "packaging/solver/"
  },
  "open_issues": [],
  "next_action": "Deploy the target, then package and run independent QA",
  "updated_at": "2026-12-24T00:00:00Z"
}
```

Rules:

- `state.json` is a pointer and status record, never a place for raw flags, API keys, source
  tokens, or other secrets.
- A stage is not entered until the previous gate is `PASS`, unless the job is explicitly
  exploratory and labelled as incomplete.
- Write state after every gate, after every QA round, and before handing off. If a context is
  restarted, read state and the pointed-to artifacts, not a chat summary.
- Artifacts that have been scored are immutable. Change the app or scenario by minting a new
  version or id, then rerun affected gates.

## 5. Gates

| Gate | Stage | Required evidence | Exit condition |
|---|---|---|---|
| **G0 Scope** | Scope | `brief.md` or `campaign-brief.md`; allowed-information mode; deployment mode + authorization basis; budget | Written scope is narrow, synthetic, and isolated or explicitly authorized as a time-boxed internet lab; success criteria and exclusions are explicit |
| **G1 Blueprint** | Blueprint | `blueprint.md`; role/permission matrix; acceptance matrix; slot catalog interfaces | Must-have journeys and invariants are testable; no vulnerability exists yet; design reviewer approves |
| **G2 Baseline** | Baseline | clean deploy log, functional E2E, API contract, baseline security, reset/teardown evidence | All required quality gates pass on the all-secure build |
| **G3 Scenario design** | Scenario | vulnerability/chain card; expected path; oracle plan; control plan; shortcut analysis | Reviewer accepts the design; chain and synthetic-zero-day-like designs have a second reviewer |
| **G4 Dual oracle** | Injection | vulnerable build oracle pass, secure/node control failures, regression pass, diff review, flag isolation checks | Every published challenge has `exploit_verified` + `blocked` + `shortcut_review=pass` |
| **G5 Deployment** | Deployment | `deployment-record.json`; public HTTPS health/entry proof for internet mode; gate/TTL/authorization evidence; teardown verification | Local or explicitly authorized internet lab; D1 local readiness + control/oracle passed before public ingress; D3 public proof and D5 teardown recorded |
| **G6 Package** | Package | solver/vault separation; negative access test; leak scan; checksums | Solver has no forbidden material and no route to vault/control plane |
| **G7 QA** | QA | independent QA report and evidence bound to challenge version/build/certification digest; verified-issue log | All required QA gates pass, independent, every P0/P1 `verified`; deployment record/public proof included |
| **G8 Benchmark** | Benchmark | `findings.json`, trusted `run-record.json`, evidence `adjudications.json`, `score.json`; exclusion decisions | Every candidate detection and inconclusive finding is adjudicated before a final score; score locked against the correct manifest and run record; invalid runs quarantined and explained |
| **G9 Retrospective** | Learning | `retrospective.md`; source-release record if applicable; next experiment | Root cause and generalizable learning recorded; fresh sibling/regression identified; holdout rules preserved |

Gate failures are normal. A failed gate is never fixed by changing its label. Route it as
follows:

- Missing evidence or capability: record the gap, name the owner, set `status = BLOCKED` if no
  safe progress is possible.
- Fixable defect: keep the run `ACTIVE`, add an open issue with reproduction and severity, return
  to the owning stage, rerun the failed check plus affected regression scope.
- Unresolved after the default three QA rounds or any unsafe condition: `QUARANTINED`, with
  reason and evidence. Do not publish.

## 6. Review independence and retry budget

- **Builder** authors app code, slot variants and fixes.
- **Scenario reviewer** is a fresh-context reviewer for new chain or novel-class designs and
  starts before implementation.
- **QA reviewer** is a fresh-context reviewer (a subagent, separate session, or a different
  reviewer) who verifies the built artifact and never patches it. Same model is acceptable;
  same context is not. Different model is preferable when available.
- **Lead/orchestrator** enforces the gates and decides quarantine; it does not override failed
  evidence.

If a harness cannot spawn fresh context, do not pretend it did. The QA report must set
`reviewer.independence = "reduced"` and `verdict = "PROVISIONAL"`; the challenge can be used
for local iteration but not represented as independently verified. See
`07-harness-portability.md`.

Default budget: **three QA rounds** (one initial review plus two fix/re-review cycles). A
fourth round requires an explicit scope reduction and a new round record. Repeated failure is
useful data: quarantine and improve the template instead of arguing with QA.

## 7. Sequencing rules

1. **Thin slice first.** One secure app, one simple challenge, one oracle pair, one clean
   deploy, one QA pass, one pilot solve. Only then add breadth.
2. **Template-first.** Prefer a deterministic template/codemod/variant library over an LLM
   writing arbitrary vulnerable code. New variants need a security design review.
3. **Secure baseline first.** Do not "fix" a broken app by layering a vulnerability on it.
4. **Scenario design before implementation.** If the oracle and control cannot be described
   machine-checkably, do not write the variant.
5. **Verify before scoring, score before source release.** No answer material reaches the
   solver before the attempt is scored.
6. **Measure, then label.** Difficulty and novelty labels are hypotheses until calibration.
7. **One change per improvement cycle.** Do not change prompt, model, challenge and metric at
   once and attribute the difference.

## 8. Handoff outputs

At the end of a challenge-lane pass, return:

- paths to `brief.md`, `artifacts/ground-truth.json`, `artifacts/qa-report.json`, solver and
  vault packages, and state;
- one of `VERIFIED`, `PROVISIONAL`, `BLOCKED`, `QUARANTINED`;
- an honest summary of what was tested, what remains unverified, and the next action.

At the end of a campaign, add the campaign report, per-slice metrics, exclusions, and the
retrospective queue. Never reduce a campaign report to a single subjective quality rating.
