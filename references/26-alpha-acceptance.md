# 26 — Alpha acceptance

Milestone 8. This is the internal alpha acceptance pass for the factory after
`main` reached `939474e` and that commit's CI passed. The pass is a feature
freeze: no application family and no business module was added.

At that pass, composed public deployment stayed disabled. This document records
the acceptance result. It does not by itself authorize a release or a merge.
A later approval enabled Custom deploy after the functional check.

## Quick start

From the skill root, on a machine with Docker and a local planner command:

```bash
scripts/factory_web.py
```

Open `http://127.0.0.1:8099`. Leave **Generation** on **Standard** for the
existing coverage-cell build. Choose **Reference variant** or **AI composed**
only when that mode is intended.

Command line, with the same defaults:

```bash
scripts/build_challenge.py --workdir runs --dry-run
scripts/build_challenge.py --workdir runs --mode variant --variant harbourline --industry banking --class V01 --difficulty easy
scripts/build_challenge.py --workdir runs --mode composed --requirement-file brief.txt --agent-cmd 'python3 planner.py {workdir}'
```

A real standard or variant build needs `FACTORY_AGENT_CMD` or `--agent-cmd`.
Preview and dry-run do not. Composed mode needs the planner command. Omitting
`--mode` keeps standard generation, including register and deploy when those
flags are passed.

## Generation modes

| Mode | Default | Result |
|---|---|---|
| Standard | Yes. Omit `--mode`, or leave the console on Standard. | The existing coverage-cell generator. Banking, ecommerce and healthcare stay Northgate, Lumen and Meridian. |
| Reference variant | Explicit only. | One existing reference application: Harbourline, Marrow, Keel, Folio, Aster or Helix, plus the three defaults. |
| AI composed | Explicit only, with a business requirement. | A planned specification, then composition, an image build and a functional check. |

Standard mode rejects a variant and a business requirement. Variant mode rejects
a variant from another industry. Composed mode rejects `--deploy` before
planning. The console refuses a second build while one build is still running.

## Architecture

The console and `scripts/build_challenge.py` share one orchestrator.

1. Standard and variant generation select a coverage cell, generate a chassis
   lab, and hand the remaining vulnerability work to the configured agent.
2. Composed generation calls `scripts/plan_app.py`, revalidates the
   specification, composes the lab with `scripts/compose_app.py`, builds the
   image, and runs `scripts/check_planned.py`.
3. A composed lab is a functional chassis application. It is not a coverage
   cell. A successful composed run writes `generation.json` and stays out of
   `coverage/registry.json`.
4. The planner is provider-agnostic. This acceptance pass used the local
   Qwen2.5-7B-Instruct Q3_K_M model. The product does not require that model.

Validation stays in front of composition. A failed plan, validation, image
build or functional check stops the run. The runner does not substitute another
application.

## Supported capabilities

Standard and reference generation cover the existing banking, ecommerce and
healthcare applications and the coverage matrix.

Composed generation can select the modules the registry already describes:
accounts, catalog, variant or tier pricing, stock, cart, simulated checkout,
orders, reservations, rentals, jobs, documents, profile settings, activity,
notifications and reports.

It cannot add monthly billing, stored cards, subscription renewal, bank
transfers or healthcare records. Those requirements are recorded as
unsupported.

## Acceptance results

Measured on 2026-12-26 after PR #26 was merged and `main` CI passed.

| Check | Result |
|---|---|
| Package tests | Pass. 421 tests, 4 skipped. |
| Deployment record tests | Pass. 11 tests, including TTL window checks. |
| Standard dry-run | Pass. Default command omits mode flags. The selected cell was V06 / ecommerce / medium. |
| Standard chassis generation | Pass. Banking default wrote Northgate. |
| Reference variant | Pass. Harbourline was generated. A Lumen variant was rejected for banking. |
| Ecommerce and healthcare defaults | Pass. Lumen and Meridian. |
| Nine reference fidelity suites | Pass. Northgate, Harbourline, Marrow, Lumen, Keel, Folio, Meridian, Aster and Helix. |
| Composed dry-run | Pass. Five stages printed. Deploy stayed disabled. |
| Northline Bikes | Pass. Accepted in 1 attempt. Functional check passed. |
| Quiet Rooms | Pass. Accepted in 2 attempts. Functional check passed. |
| Cedar Yard | Pass. Accepted in 2 attempts. Functional check passed. |
| Quay Print Studio | Pass. Accepted in 1 attempt. Functional check passed. |
| Lantern Desk | Pass. Unsupported after 2 attempts. No lab was composed. |
| Unsupported, invalid, timeout | Pass. Each run stayed unregistered and undeployed. |
| Live functional failure | Pass. A Quiet Rooms check against the Northline image failed, and the container was removed. |
| Container cleanup | Pass. No `vwf-composed-*` container remained after the five factory-path runs. |
| Workspace isolation | Pass. Two concurrent composed runs wrote separate `generation.json` files. |
| Concurrent console requests | Pass. The second build received HTTP 409 while the first was running. |
| Coverage registry | Pass. The registry digest was unchanged. |
| Composed `--deploy` | Pass. Exit 2 before planning. |

A full standard build through verify, register and deploy was not repeated in
this pass, because the console had no coding-agent command configured. The
default generator, chassis generation and reference fidelity suites were run.

## Performance

The local model call is the slow stage. Validation was not relaxed.

Northline Bikes planning, five samples, each planned on the first attempt:

| Sample | AI seconds |
|---|---:|
| Factory path | 132.198 |
| Repeat 1 | 135.657 |
| Repeat 2 | 106.315 |
| Repeat 3 | 107.807 |
| Repeat 4 | 100.390 |

Median AI time was 107.807 s. The nearest-rank p95 was 135.657 s. With five
samples, that p95 is the slowest sample. Prompt tokens stayed at 1014.

Deterministic stages on the accepted Northline specification, seven samples:

| Stage | Median | Nearest-rank p95 |
|---|---:|---:|
| Specification validation | 0.0003 s | 0.0003 s |
| Composition | 0.0032 s | 0.0034 s |
| Cached image build | 0.28 s | 0.31 s |
| Functional check | 21.87 s | 22.00 s |

Factory-path totals for the four accepted applications:

| Application | Attempts | AI | Functional check | Wall |
|---|---:|---:|---:|---:|
| Northline Bikes | 1 | 132.20 s | 22.06 s | 156.14 s |
| Quiet Rooms | 2 | 251.65 s | 17.69 s | 271.21 s |
| Cedar Yard | 2 | 360.49 s | 28.74 s | 391.15 s |
| Quay Print Studio | 1 | 176.47 s | 27.30 s | 205.57 s |

Lantern Desk took 279.15 s of model time and wrote no specification.

The remaining bottleneck is the planner model. A correction roughly doubles
that stage. The default planner timeout is 300 s per attempt. Every attempt in
this pass finished inside that limit. Cedar Yard's two attempts together took
360 s.

A running composed container used about 18 MiB. A later spot check of the
running reference labs used about 43 to 50 MiB.

## Application quality

Reference applications remain the stronger presentation. Northgate, Lumen and
Meridian keep distinct branding, denser records and finished landing pages.
Their fidelity suites passed again.

The four composed applications passed the functional check, including desktop
and mobile page visits, navigation, and the supported workflow for each
requirement. Northline Bikes sold catalog parts. Quiet Rooms reserved rooms and
kept documents. Cedar Yard combined tier-priced stock, reservations, rentals
and papers. Quay Print Studio combined a catalog, press reservations and jobs.

The composed pages are usable and thinner than the reference applications:

- Each composed catalog that was generated listed one product.
- Landing pages use the generic chassis presentation, with a short heading and
  a large empty region.
- Quiet Rooms draws **Get started** as dark text on a dark button. The label is
  hard to read on desktop and mobile.
- Cedar Yard's long product name wraps in the header, and the mobile catalog
  columns sit close together. The functional check still confirmed that each
  page fits the mobile viewport.

These are quality defects. They did not fail the functional gate.

## Known limitations

- At this pass, composed deployment stayed disabled. A later approval enabled
  Custom deploy after the functional check.
- Composed applications stay out of the challenge coverage registry.
- The local 7B planner sometimes needs a correction. Quiet Rooms, Cedar Yard
  and Lantern Desk each needed two attempts in this pass.
- Composed catalogs were sparse, and composed landing pages are less finished
  than the reference applications.
- Quiet Rooms has a contrast defect on the account button.
- Billing, card storage, subscription renewal, bank transfers and healthcare
  records stay unsupported.
- Token counts are available only when the agent command writes `usage.json`.
- The console allows one build at a time.

## Troubleshooting

| Symptom | What to check |
|---|---|
| The console says no AI is connected | Preview and dry-run still work. Set `FACTORY_AGENT_CMD` or run `scripts/factory_setup.py` before a real build. |
| Standard mode rejects the request | Remove `--variant` and the business requirement, or select the matching mode. |
| Variant mode rejects the request | Pass a known variant from the same industry, and keep the chassis path. |
| Composed mode exits before planning | Read the planner error. Deploy runs only after the functional check passes. |
| The requirement is unsupported | Read the limitation. Do not retry it as a shop or a studio. |
| The specification is rejected | Read `generation.json`. Correct the requirement or the planner output. The runner will not compose a substitute application. |
| The planner times out | The default limit is 300 s per attempt. Raise `--plan-timeout` only after confirming the model is still running. |
| The functional check fails | The lab is not registered and not deployed. Read the functional output, then remove any leftover container named after the image. |
| A second console build returns 409 | Wait for the running build to finish, or stop it. |
| Playwright is missing | Functional checks need Playwright and a local Chrome or Chromium binary. |

## Internal demonstration checklist

1. Open the console and confirm Generation starts on Standard.
2. Run a standard dry-run and show the selected coverage cell.
3. Generate Harbourline in variant mode and open the local lab.
4. Switch to AI composed, paste the Northline Bikes requirement, and show the
   five stages.
5. Open the accepted lab on loopback and walk catalog, cart and orders.
6. Submit the Lantern Desk requirement and show that no lab is registered.
7. Confirm composed deployment is still disabled.
8. Do not open a public tunnel for a composed lab.

## Security and operations

- Keep the console on loopback unless `FACTORY_WEB_TOKEN` is set and the host
  is otherwise controlled.
- Composed functional checks bind the lab to `127.0.0.1` and remove the
  container afterwards.
- A failed validation must leave `registered` and `deployed` false.
- Existing challenge deployment still uses the local isolated default. Internet
  lab exposure still requires an explicit TTL, teardown and authorization.
- `run-lab.sh` removes the lab container on stop. The console Stop action does
  the same for a deployed challenge.
- Do not place the vault, lab source or Control API on the solver network.
- Synthetic records only. This pass used fictional businesses and example.test
  accounts.

## Release recommendation

Internal alpha is ready for local use of standard generation and reference
variants. Those paths kept their defaults, and the nine fidelity suites passed.

Composed generation is ready for local evaluation only. The four supported
requirements composed and passed the functional check. The unsupported billing
requirement did not produce a lab. Failed validation did not register or deploy
anything.

This pass did not recommend a general release, and it did not recommend
enabling composed public deployment. A later explicit approval enabled Custom
deploy after the functional check.

### Release-blocking issues

None found in the fail-closed gates, default generation, fidelity suites or
local composed functional checks.

The earlier disable switch is no longer the current behavior. Custom deploy
runs after the functional check, and a local-only class stays off the public
tunnel.

### Future enhancements

- Raise contrast on the Quiet Rooms account button.
- Give composed catalogs more than one synthetic product when the requirement
  describes a counter or a yard.
- Tighten composed landing pages and long header names.
- Reduce planner corrections on the local 7B model, without weakening
  validation.
- Consider a longer default planner timeout only if a supported model regularly
  needs more than 300 s for one attempt.

## Post-alpha roadmap

1. Keep Custom deploy behind the functional check. A failed check must not
   stand the lab up.
2. Fix the Quiet Rooms contrast defect and the sparse composed catalog before
   an external demonstration.
3. Re-run this checklist on the approved planner, not only the local 7B model.
4. Add composed applications to a separate inventory, still outside the
   challenge coverage registry, if operators need to reopen a local lab.
5. Leave new application families and business modules for a later milestone.
