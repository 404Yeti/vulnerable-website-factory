# 25 — Factory integration

Milestone 7 of the composable application work. The factory interface and
`scripts/build_challenge.py` can generate an application in one of three modes.
Standard generation stays the default. Reference-variant and AI-composed
generation run only when selected explicitly.

A composed application is a functional chassis lab. It is not a coverage-matrix
challenge cell. Successful composed runs stay out of `coverage/registry.json`.
A composed build that passes the functional check can be deployed with
`--deploy`. The lab is stood up locally. A public tunnel opens only for an
authorized internet lab with a known class that is not local only.

## Modes

| Mode | How it is selected | What it builds |
|---|---|---|
| Standard | Default. Omit `--mode`, or pass `--mode standard`. | The existing coverage-cell generator. Banking, ecommerce and healthcare defaults stay Northgate, Lumen and Meridian. |
| Reference variant | `--mode variant --variant harbourline` and the matching family. | One existing reference application on the chassis path. |
| AI composed | `--mode composed` with `--requirement` or `--requirement-file`. | A planned specification, then a composed lab, image and functional check. |

Standard mode rejects `--variant` and a business requirement. Variant mode
requires a known variant and rejects a variant from another industry. Composed
mode requires a requirement. `--deploy` runs only after the functional check
passes. A failed plan,
validation, image build or functional check does not register the lab.

The console keeps the same default button. Generation starts on Standard.
Standard shows industry selection and does not list reference example models.
Custom asks for a business requirement, hides the challenge selectors, and
labels the button **Build & deploy**. The activity log prints planning,
specification validation, composition, image building, functional testing and
deployment.

## Fail-closed gates

Every composed specification is validated before composition. The planner may
ask for a bounded correction. A commerce catalog with fewer than four
categories or fewer than 24 products, more than 36 products, repeated product
images, or only the shared mark image, is rejected. Generated product art must
follow the product category. The functional check also rejects a storefront
header whose brand text fails contrast, an empty hero banner, fewer than six
featured products, and a catalog page with fewer than six cards.
A copied demonstration record name is rejected.
An unsupported requirement, including monthly fees, stored cards or subscription
renewal, is recorded as unsupported and is not composed. A planner timeout, an
invalid specification, a failed image build or a failed functional check stops
the run. The run writes `generation.json` with `registered` and `deployed` set
to false. Composition failure does not substitute another application.

```bash
scripts/build_challenge.py --workdir runs --dry-run
scripts/build_challenge.py --workdir runs --mode variant --variant harbourline --industry banking --class V01 --difficulty easy
scripts/build_challenge.py --workdir runs --mode composed --requirement-file brief.txt --agent-cmd 'python3 planner.py {workdir}'
```

Omitting `--mode` keeps the previous command line, including register and deploy
when those flags are passed.

## Planning cost and diversity

The planner prompt no longer pastes a demonstration dataset. It gives field
rules and a placeholder shape whose names are `VALUE`. The planner must invent
product, record and document names from the requirement. A plan that reuses
Harbor Tools, Bench chisel, Hand tools, Quiet study or Practice room is rejected.

Measured on this machine with the local Qwen2.5-7B-Instruct Q3_K_M model behind
the agent command. The product planner stays provider-agnostic. Token counts
are the sum across attempts. Image builds used the cached chassis image.
Validation, composition, image build and the functional check were timed
separately from the model call.

| Requirement | Result | Attempts | AI | Validation | Composition | Image build | Functional check |
|---|---|---:|---:|---:|---:|---:|---:|
| Northline Bikes | Planned, commerce, no reservations | 1 | 114.68 s | 0.0008 s | 0.0030 s | 0.52 s | 21.94 s |
| Quiet Rooms | Planned, reservations, papers and profile, no catalog | 1 | 132.29 s | 0.0008 s | 0.0020 s | 0.53 s | 18.20 s |
| Cedar Yard | Planned, tier pricing, reservations, rentals | 3 | 549.33 s | 0.0022 s | 0.0034 s | 0.55 s | 29.25 s |
| Quay Print Studio | Planned, commerce, press reservations, jobs | 1 | 174.35 s | 0.0019 s | 0.0031 s | 0.51 s | 27.76 s |
| Lantern Desk | Unsupported, no specification written | 1 | 73.16 s | 0.0008 s | — | — | — |

| Requirement | Prompt characters | Prompt tokens | Completion tokens |
|---|---:|---:|---:|
| Northline Bikes | 4918 | 1014 | 447 |
| Quiet Rooms | 4691 | 1003 | 514 |
| Cedar Yard | 5310 | 7364 | 2020 |
| Quay Print Studio | 5078 | 1077 | 720 |
| Lantern Desk | 4820 | 994 | 308 |

Milestone 6 planned Northline Bikes in 101.33 s with 1003 prompt tokens. The
first-attempt prompt is longer because it now carries field rules and a
placeholder shape, and the Northline token count stayed close to that earlier
run. The model call is still the slow stage. Validation stayed under 0.003 s.
Composition stayed under 0.004 s. The cached image build stayed near 0.5 s.
The functional check took 18 to 29 s. Cedar Yard needed two corrections, which
is why its AI time and token count are higher. Validation was not relaxed to
shorten that run.

The four planned applications differ in modules, routes and records, not only
in product name. Quiet Rooms has 7 routes and no catalog. Northline Bikes has
14 routes and catalog checkout. Quay Print Studio adds reservations and jobs.
Cedar Yard adds tier pricing, reservations, rentals and yard papers, for 23
routes. Quiet Rooms records include Practice Room 1 and Membership Agreement.
Northline records include Carbon Fibre Wheels. Cedar Yard records include
Backhoe and Rental Agreement.

## Local checks

Standard dry-run still selects a coverage cell and writes the existing prompt.
Variant mode generated Harbourline. A composed dry-run printed the five stages
and did not deploy. A composed run with a fixed planner response composed,
built and passed the functional check, and stayed unregistered. Unsupported,
invalid, timeout and failed functional cases did not register or deploy.

The nine reference fidelity suites passed on secure builds: Northgate,
Harbourline, Marrow, Lumen, Keel, Folio, Meridian, Aster and Helix.

## Known limitations

- A composed lab is not registered as a challenge. A passing composed lab is
  stood up locally with `--deploy`. A missing, unknown, or local-only class
  cannot open a public tunnel.
- The local evaluation model still needs a placeholder shape. It invents record
  names, and Cedar Yard needed corrections before orders were selected.
- Quiet Rooms, Northline Bikes and Cedar Yard used the layout slug `dashboard`.
  Quay Print Studio used `quay`. Branding variation is narrower than workflow
  variation on this model.
- Composed landing pages still use the generic presentation. The factory console
  change does not redesign those pages. On the Quiet Rooms build, the account
  button used a dark fill and the label was hard to read.
- The planner still cannot add billing, card payments, subscription renewal,
  bank transfers or healthcare records.
- Token counts are available only when the agent command writes `usage.json`.

## Alpha acceptance testing

Do not enable composed deployment during this review. After this milestone is
reviewed, an acceptance pass should:

1. Run standard generation with the existing defaults and confirm Northgate,
   Lumen and Meridian are unchanged.
2. Generate one reference variant from the console and from the command line.
3. Compose one supported requirement with the configured agent command and
   confirm the functional check passes.
4. Submit an unsupported requirement and confirm no lab is registered or
   deployed.
5. Confirm `--deploy` in composed mode runs only after the functional check.
6. Re-run the nine reference fidelity suites.
7. Confirm a local-only class does not open a public tunnel.

The acceptance results are in `references/26-alpha-acceptance.md`. That pass
left composed deployment disabled. A later approval enabled Custom deploy
after the functional check.
