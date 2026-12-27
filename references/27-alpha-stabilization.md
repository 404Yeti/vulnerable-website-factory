# 27 — Alpha stabilization findings

Investigation only. This document does not change generation, validation, or
deployment. Architectural changes wait for review.

Measured on 2026-12-26 on the factory checkout used for this pass. Times are
wall-clock seconds from one run of each stage, with the chassis image already
current. The operator's approximately 900-second Standard run was not present
in this workspace, so that wall clock is not split here into model time and
gate time.

## 1. Why Standard generation can take about 15 minutes

Standard generation already reuses the reference application library and the
golden chassis. `scripts/new_lab.py` writes a finished banking, ecommerce, or
healthcare product in a few hundredths of a second. The slow path starts after
that assembly.

For a non-expert Standard cell the orchestrator:

1. Selects a coverage cell.
2. Generates the reference chassis lab. Ecommerce defaults to Lumen, banking
   to Northgate, and healthcare to Meridian.
3. Writes `BUILD_PROMPT.txt` and invokes the configured coding agent.
4. Runs `check_lab.py`, then `verify_lab.py`, then the Playwright fidelity
   gate for banking, ecommerce, and healthcare.
5. On a failed gate, sends the agent a fix prompt. The default is two fix
   rounds.
6. Registers the lab and, from the console, deploys it with `run-lab.sh`.

The chassis prompt tells the agent the product is already complete and to keep
its pages, workflows, and design. The remaining agent work is the vulnerable
slot, the matching secure slot, the oracle, and the lab card. The same prompt
also tells the agent to run `check_lab.py`, `verify_lab.py`, and
`check_fidelity.py` until they pass. The factory then runs those gates again.

The generated lab is not finished when the agent starts. A freshly generated
ecommerce V06 lab contains `document-download.secure.js` and no vulnerable
variant. `check_lab.py` fails that lab in 0.061 s. The agent has to add the
missing challenge files before any gate can pass.

The recorded alpha benchmarks do not explain a 900-second Standard run. Those
figures are composed-planner timings. The alpha pass also recorded that a full
Standard build through verify, register, and deploy was not repeated, because
the console had no coding-agent command configured.

On this machine the deterministic Standard stages, measured after a finished
Lumen lab already existed, were:

| Stage | Seconds | Result |
|---|---:|---|
| Select ecommerce / V06 / medium | 0.000 | Selected |
| Generate Lumen chassis lab, 155 files | 0.015 | Written |
| Chassis cache check | 0.090 | `vwf-chassis:1` current |
| Static check of the unfinished generated lab | 0.061 | Failed, vulnerable slot missing |
| Static check of the finished Lumen lab | 0.069 | Passed |
| Dual-oracle verify of the finished Lumen lab | 4.047 | Passed, image builds 0.8 s |
| Playwright fidelity of the finished Lumen lab | 22.476 | Passed |
| Factory verify wrapper, all three gates | 26.167 | Passed |
| Local `run-lab.sh` stand-up with rebuild | 2.625 | Healthy on loopback |
| Cloudflare quick-tunnel URL after stand-up | 7 | URL printed, then torn down |

Those factory stages together are well under one minute when the chassis and
lab images are cached. They cannot account for a 900-second Standard build.
Registration is a registry file update and was not a material cost.

The unmeasured remainder is the coding-agent stage. That conclusion comes from
the stage split, not from a timed Claude run on this machine. Claude was not
installed here, and the operator's build log was not available. The factory
prints `generate` time, `verify` time, and a final `built` total. It does not
print agent seconds, retry count, or the files the agent changed.

Two prompt details can stretch that agent stage, and both are visible in the
code:

- The agent is told to run the same Docker and Playwright gates that the
  factory runs afterward. One factory verify of a finished Lumen lab took
  26.167 s here. Each extra agent-side verify and fidelity pass repeats that
  cost inside the agent wall clock.
- The prompt invokes `python3 scripts/check_fidelity.py`. On this machine
  `python3` has no Playwright, while `.venv/bin/python` does. An agent that
  follows the prompt can fail the fidelity command and spend time installing
  Playwright before the factory gate runs. A previous ecommerce build on the
  operator machine did install Playwright into a temporary environment.

A cold chassis rebuild is a separate first-run cost. This pass found
`vwf-chassis:1` already current, and the cache check took 0.090 s. A cold
rebuild was not remeasured.

The 900-second observation therefore remains open in one respect: the exact
split of that run needs the operator log, including the `build` and `verify`
lines and any fix rounds. The measured evidence already rules out reference
selection, chassis assembly, the cached image check, and a single factory
verify as the source of fifteen minutes.

## 2. Stage timing against the recorded benchmarks

| Stage | This Standard measurement | Previously recorded benchmark |
|---|---|---|
| Reference selection and chassis generation | 0.015 s | Chassis generation was treated as the fast path. No Standard end-to-end timing was recorded. |
| Coding agent | Not timed in this workspace | Not timed for Standard generation. |
| Dual-oracle verify | 4.047 s | Not recorded as a Standard stage time. |
| Fidelity | 22.476 s | Reference fidelity suites passed. No Standard stage time was recorded. |
| Composed functional check | Not rerun | Median 21.87 s, p95 22.00 s on Northline. |
| Composed planner model | Not rerun | Median 107.807 s, p95 135.657 s. |
| Local stand-up | 2.625 s | Deploy tests cover the record, not this timing. |
| Tunnel URL | 7 s | Not recorded. |

Composed planning medians are not a Standard baseline. A Standard build pays
for challenge completion and a second copy of the gates. A composed build pays
for one planner call and one functional check.

## 3. Current architecture and the proposed architecture

Current interface:

| Mode | What the operator chooses | What actually runs |
|---|---|---|
| Standard | Optional industry, class, and difficulty | Coverage-cell selection, deterministic reference assembly, then a coding agent finishes the vulnerability. |
| Reference variant | One existing variant | The same chassis path, pinned to that variant, then the same agent finish. |
| AI composed | A business requirement | Planner, specification validation, generic composer, image build, functional check. |

Standard and variant already assemble the reference application before the
agent runs. They still depend on the agent for the challenge. Composed mode
does not call `new_lab.py` and does not copy banking, ecommerce, or healthcare
views.

Proposed interface, not implemented:

| Mode | Operator input | Assembly |
|---|---|---|
| Standard | Industry and a supported reference variant | Deterministic assembly from the existing reference application, design assets, and synthetic dataset. Challenge slots come from reviewed slot variants, not from an open-ended rewrite of the product. |
| Custom | Natural-language business requirement | Planner writes a specification. Validation stays fail-closed. The composer selects a reference design family and registered modules, then assembles the lab from existing layouts, components, and dataset structure. |

Compatibility: keep `--mode standard`, `--mode variant`, and `--mode composed`
as CLI aliases. The console can show Standard and Custom, without listing
reference example models. Existing callers that omit `--mode` stay on the
current Standard path until that alias is reviewed.

This proposal left Custom public deployment disabled. A later approval deploys
a passing Custom lab locally. A public tunnel requires internet-lab authorization
and a known class that is not local only. Standard deployment uses the same rule.

The composer must not substitute another application when planning or
validation fails.

## 4. Why custom applications look weaker

The composer bypasses the reference design assets.

`scripts/plan_app.py` writes a presentation by copying
`assets/compose/presentation/views`. It does not copy Lumen, Northgate,
Meridian, or the other reference views. `scripts/compose_app.py` then copies
those generic views into the lab.

The generic landing page is a product name, a tagline, one sentence, and sign-in
buttons. It has no hero image and no featured records. The Lumen landing page
uses a logo, a banner, and featured product cards with per-product images.

The generic catalog is a table. It renders no product image. The Lumen shop
page is a card grid, and each card uses `/media/<image>`. The ecommerce
reference tree contains 115 media files. Lumen's catalog contains 36 products
in 6 categories.

The planner prompt requires every product image to be `/mark.svg`, a single
generated letter mark. Validation accepts a catalog with one product. The
accepted Northline Bikes, Cedar Yard, and Quay Print Studio specifications
each contain one product. Quiet Rooms has no catalog.

Custom branding can set a theme and an optional palette. The page structure
stays the generic presentation. Navigation and mobile overflow are checked.
Catalog richness, landing density, and reference imagery are not.

The functional gate therefore accepts a usable custom application that does
not reuse the reference presentation.

## 5. Proposed two-mode interface

Standard:

- Choose industry and reference variant.
- Assemble the existing reference application.
- Apply a reviewed slot variant for the selected challenge class.
- Keep the current static, dual-oracle, and fidelity gates.

Custom:

- Paste a business requirement.
- Plan and validate a specification against registered modules.
- Map the specification onto a reference design family and the shared module
  library.
- Require a dataset and landing structure comparable to the selected
  reference, including more than a single placeholder product when the
  requirement describes a catalog.
- Keep unsupported requirements unsupported. Do not fall back to a shop or a
  studio.

Both modes share the chassis runtime, the module registry, and the reference
design library. Neither mode asks a model to rewrite an application that the
library can already assemble.

## 6. Implementation plan

No code change is included in this findings pass. After review, the work
splits as follows.

| Step | Scope | Relative effort |
|---|---|---|
| Stage timers | Record selection, generation, agent, each gate, fix round, register, and deploy in the build log. | Small. Touches `scripts/build_challenge.py` and the console log. |
| Agent gate command | Point the chassis prompt at the same Playwright interpreter the factory uses. | Small. Touches `scripts/new_lab.py` and prompt tests. |
| Standard assembly | Keep deterministic reference generation. Replace open-ended product edits with reviewed slot variants where those variants already exist. | Medium. Slot coverage differs by class, and missing variants cannot be invented in this milestone. |
| Custom presentation | Make the composer select a reference layout family and reuse its landing, catalog, and media structure. | Medium. Touches planning, presentation generation, and the functional check. |
| Two-mode console | Show Standard and Custom. Keep the old mode names accepted by the CLI and API. | Small to medium. Touches `scripts/factory_web.py` and mode tests. |
| Custom deployment | Deploy a passing Custom lab locally. A public tunnel needs authorization and a known non-local class. | A failed functional check does not deploy. |

Validation stays mandatory. A faster path that skips the dual oracle or the
fidelity gate is out of scope.

## 7. Regression and acceptance plan

Before any architecture change is accepted:

1. Re-run one Standard ecommerce build with the operator's agent and keep the
   full log. Split `built` time into agent time and factory verify time.
2. Confirm a generated reference lab still fails closed before the vulnerable
   slot exists.
3. Confirm `check_lab.py`, `verify_lab.py`, and the fidelity gate still run,
   and that a failed gate does not register or deploy.
4. Confirm Standard defaults remain Northgate, Lumen, and Meridian.
5. Confirm the nine reference fidelity suites still pass.
6. Compose one catalog requirement and one unsupported requirement. The
   unsupported requirement must write no lab.
7. Compare the Custom landing and catalog with the selected reference layout.
   A one-product catalog with only `/mark.svg` is a quality failure for a
   catalog requirement, even if the functional check passes.
8. Confirm a passing Custom build deploys locally, and that a missing, unknown, or local-only class does not open a public tunnel.
9. Confirm existing CLI calls without `--mode` still select Standard.
10. Re-measure the Standard stage table after the change. The deterministic
    stages must stay in the same range, and the agent stage must be visible
    in the log.

## Evidence limits

- The operator's 900-second log was not in this workspace.
- This machine had no Claude command, so the agent stage was not re-timed.
- Stage times are one sample each, not a median or p95.
- The tunnel measurement opened a quick tunnel only long enough to read the
  URL, then removed the lab container.
