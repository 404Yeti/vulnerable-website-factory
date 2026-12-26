# 24 — Application planning

Milestone 6 of the composable application work. A local planner turns a business
requirement into a composition specification. The planner selects modules that the
registry already describes. It does not write application source, and it does not
compose a lab. Composition stays a separate deterministic step.

The planner is a local command. One-click generation, `new_lab.py` and the factory
interface do not call it. Reed Workshop, Atlas Equipment, Haven Studios, the nine
overlay applications and one-click defaults are unchanged.

## Files

| Path | Role |
|---|---|
| `scripts/plan_app.py` | Local planning command, registry context, validation and bounded correction |
| `scripts/evaluate_planning.py` | Plans the milestone requirements and records separate timings |
| `scripts/check_planned.py` | Playwright check for a lab composed from a planned specification |
| `assets/planning/requirements.json` | Five fictional evaluation requirements |
| `assets/compose/presentation/views/` | Generic views copied into a planned presentation |

## Planning boundary

The planner receives the composable modules, their dependencies, declared
configuration, themes, lifecycle machines and known limitations. The configured
agent command is the existing factory interface: `FACTORY_AGENT_CMD`,
`.factory/agent.env`, or `--agent-cmd`. The command receives a prompt file and
writes `plan.json`.

A planned result names the application, branding, modules, configuration,
dataset and acceptance criteria. The planner then fills mechanical fields:
registry dependencies, composed routes, navigation and dataset requirements.
It drops configuration for modules that were not selected, undeclared
configuration keys, and routes owned by the wrong module. Lifecycle pages are
added only when the specification sets a lifecycle machine.

Validation runs before composition. It rejects an unsupported module, a missing
dependency, invalid declared configuration, a conflicting route, a missing
dataset, a navigation target that is not a listed route, and a module the
requirement excludes. A requirement that asks for monthly fees, card payments
or subscription renewal cannot be accepted as a planned shop. When validation
fails, the planner may ask for a corrected specification, at most three
corrections. It does not invent a module that composition cannot serve.

## Evaluation

Measured on this machine with a local Qwen2.5-7B-Instruct Q3_K_M model behind
the agent command. The product planner stays provider-agnostic. Token counts
come from that local adapter. Image builds used the cached chassis image.

| Requirement | Result | Modules | AI | Validation | Composition | Image build | Functional check |
|---|---|---|---:|---:|---:|---:|---:|
| Northline Bikes | Planned | Catalog, stock, cart, checkout, orders. No reservations. | 101.33 s | 0.0008 s | 0.0033 s | 0.63 s | 19.72 s |
| Quiet Rooms | Planned | Reservations, papers and profile. No catalog, cart, checkout or orders. | 103.65 s | 0.0004 s | 0.0029 s | 0.53 s | 21.70 s |
| Cedar Yard | Planned | Tier pricing, reservations, rental records, papers and checkout. | 161.68 s | 0.0008 s | 0.0046 s | 0.60 s | 28.61 s |
| Quay Print Studio | Planned | Catalog checkout, press reservations and job records. No rental workflow. | 151.63 s | 0.0005 s | 0.0039 s | 0.52 s | 27.21 s |
| Lantern Desk | Unsupported | Monthly fee, stored card and subscription renewal. No specification written. | 15.60 s | 0 s | — | — | — |

| Requirement | Prompt tokens | Completion tokens | Attempts |
|---|---:|---:|---:|
| Northline Bikes | 1003 | 424 | 1 |
| Quiet Rooms | 938 | 403 | 1 |
| Cedar Yard | 1233 | 674 | 1 |
| Quay Print Studio | 1121 | 579 | 1 |
| Lantern Desk | 983 | 32 | 1 |

Each planned specification composed, built and passed the functional check.
Quiet Rooms omitted commerce routes. Lantern Desk was recorded as unsupported
and was not composed. The functional check covers sign-in, listed pages,
mobile overflow, omitted routes, reservation conflict, job or rental
transitions, document isolation, checkout isolation and stock decrement when
those modules are present.

## Commands

```bash
python3 scripts/plan_app.py --context
python3 scripts/plan_app.py --requirement-file brief.txt --out runs/planned/example --agent-cmd 'python3 planner.py {workdir}'
python3 scripts/compose_app.py --spec runs/planned/example/spec.json --out runs/planned/example/lab
python3 scripts/evaluate_planning.py --agent-cmd 'python3 planner.py {workdir}' --out runs/planning-eval
```

## One-click integration

A later change can call the planner before composition, using the same agent
command, and compose only a specification that has passed validation. That
step should stay optional until this milestone is reviewed. One-click defaults
remain Northgate, Lumen and Meridian. The factory interface should keep
calling the existing generator until that later change is approved.

## Known limitations

- The planner selects existing modules. It does not add billing, card payments,
  subscription renewal, bank transfers or healthcare records.
- The local evaluation model often keeps the example dataset shape and changes
  the business names. A stronger configured model can replace more of that data.
- Dependency completion, route completion and removal of undeclared
  configuration keys happen before validation. A declared value that the
  registry rejects, such as an unknown pricing mode, is still rejected.
- Catalog units and reservable windows stay separate records.
- Planning is local. It is not offered in the factory interface, and it does
  not change public deployment or the secure chassis path.
- Token counts are available only when the agent command writes `usage.json`.
