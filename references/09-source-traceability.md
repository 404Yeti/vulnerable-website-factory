# 09 — Traceability to the source V2 specification

Source: `Vulnerable_Website_Factory_What_and_How_v2.docx` (Vietnamese, v2.0, GCP-oriented,
authored by Robert Tran). This file records what was kept, what was tightened, and where the
skills' instructions cover the source.

Local source-file SHA-256: `b8e05c1126be51309f34d94da41539f7c7d0fc669151e81eb81a0a9c896af3f8`.
The source document itself is not redistributed in this skill package.

## 1. Section map

| Source section | Core idea | Skill location |
|---|---|---|
| 1. Summary | Factory + benchmark; template-first slots; flag oracle; spec-driven | `SKILL.md` invariants; `01-operating-model.md`; `04-oracle-and-ground-truth.md` |
| 2. Architecture | Control plane, factory/validator/orchestrator, vault/sandbox split | `10-platform-mode.md`; `01-operating-model.md` |
| 3. AI vibe coding | Human-owned contracts; builder/reviewer/CI separation; repo layout; AGENTS rules | `01-operating-model.md` gates and roles; `07-harness-portability.md`; `10-platform-mode.md` |
| 4. Contracts/data model | Manifest/finding formats; ground truth in a separate schema | `schemas/`; `04-oracle-and-ground-truth.md` |
| 5. Template library | Five domains; secure slot interfaces; seed data; smoke tests | `02-threat-and-difficulty.md`; `03-app-quality-qa.md`; `10-platform-mode.md` |
| 6. App generation | Spec agent, deterministic variation, AI-heavy subset, functional/security gates | `01-operating-model.md`; `03-app-quality-qa.md`; `10-platform-mode.md` |
| 7. Injection engine | Slot selection, two-to-three variants, flag wiring, manifest, decoys | `04-oracle-and-ground-truth.md`; `05-chains-and-novel-classes.md` |
| 8. Validation oracle | Exploit/control pair, fresh reset, redacted evidence, unexpected-diff review | `04-oracle-and-ground-truth.md`; `03-app-quality-qa.md` |
| 9. GCP infrastructure | GKE, Cloud SQL, GCS, Secret Manager, Terraform, sandbox isolation | `08-safety-and-isolation.md`; `10-platform-mode.md`; `11-deployment.md` |
| 10. Orchestrator/adapter | Run lifecycle, start/status/findings/stop, budgets, teardown | `06-benchmark-and-retrospective.md`; `10-platform-mode.md` |
| 11. Scoring | Flag matching, structural match, duplicates, decoys, metrics | `06-benchmark-and-retrospective.md`; `scripts/score_findings.py` |
| 12. Dashboard/reporting | Factory, inventory, campaigns, performance, comparisons | `10-platform-mode.md`; campaign/report templates |
| 13. Monitoring/cost | Structured logs, queue depth, budgets, cache | `10-platform-mode.md`; `06-benchmark-and-retrospective.md` |
| 14. Build order | Contracts first, thin slice, then scale | `01-operating-model.md`; `10-platform-mode.md` |
| 15. Acceptance criteria | AT01–AT15 end-to-end tests | `10-platform-mode.md` adds QA/chain/source-release tests |
| 16. Vibe-coding risks | Unintended vulns, test weakening, contract drift, leak paths | `01`, `03`, `04`, `08`, `10` |
| 17. Safety/legal | Lab-only, no production, vault/access control, written agreement | `08-safety-and-isolation.md`; `SKILL.md` |

## 2. Decisions retained from V2

- Template-first, slot-based vulnerability injection.
- Machine-checkable flag oracle as the objective success signal.
- Secure baseline plus independent validation, not an LLM verdict.
- Ground truth in a separate trust domain and never exposed to the agent under test.
- Spec/contract-first workflow with small tasks and a separate reviewer.
- Thin-slice-first build order: one app, a couple of scenarios, one run, one score.
- At least five realistic domains as an MVP archetype target; three roles and seeded synthetic
  data per app.
- Resource isolation, per-run generated secrets/flags, TTL, teardown, holdout.

## 3. Changes made for this skill

The source is a platform build specification, not a runnable agent procedure. This package
turns it into an executable skill and closes several gaps that would otherwise weaken the
benchmark.

1. **Independent QA-subagent loop (goal 3).** The source has validation oracles and generic
   review but no full product-quality gate. Added thirteen required QA gates (including
   `presentation_quality`, detailed in `12-app-design-craft.md`), fresh-context
   reviewer role, verdict rules, severity levels, three-round budget, quarantine, and a
   portable reduced-independence fallback. A working exploit alone no longer makes a
   challenge publishable.
2. **Difficulty ladder and calibration (goal 1).** Expanded the three difficulty labels into
   easy/medium/hard/expert with explicit fairness factors and pilot calibration, while
   retaining `easy|medium|hard` as valid labels for the source MVP. Added coverage matrix and
   anti-mode-collapse checks.
3. **Chains and synthetic zero-day-like classes (goal 1).** Added a graph model, causal-link
   requirements, per-node control builds, partial chain-node recall, novelty classes, design
   review and calibration requirements. "Zero-day" is deliberately described as synthetic and
   zero-day-like; no real-world zero-day claim is made.
4. **Retrospective white-box learning (goal 2).** Added explicit modes
   (`blackbox`/`whitebox`/`source_after_attempt`), source-release only after score lock, hint
   ladder, retrospective report, holdout rotation and anti-overfit experiment rules.
5. **Portability (user request).** Removed dependence on a single model or harness; added
   capability inventory, fallbacks, fresh-context roles, durable state, single-file bundle and
   no dependency beyond Python 3.10+ standard library for helper scripts.
6. **Flag and scoring precision.** Source used a `flag_ref` and allowed a raw flag in a
   finding. This skill puts only a hash + vault reference in the manifest and defines
   exploitation vs detection, duplicates, false positives and inconclusive cases more tightly.
   The `score_findings.py` script implements those definitions.
7. **Ground-truth schema.** Extended source fields with difficulty, novelty, discovery
   rationale, verification object, calibration and chain graph; `schemas/` are valid JSON
   Schema 2020-12 and also accepted by the bundled dependency-free validator for the subset
   used here.
8. **Version-scoped QA and run-scoped secrets.** QA binds to `challenge_version`, source and
   image digests, plus a challenge-definition digest. Per-run flags, receipt times, usage,
   findings and score remain run-scoped. A trusted orchestrator `run-record.json` supplies
   timing/cost; solver fields cannot. Required QA gates cover per-challenge flag isolation,
   and the chain validator enforces essential node/edge paths. A blocking QA issue must be
   `verified` before PASS; a pre-registered `evaluation.max_findings` budget limits submission
   flooding; structural matches remain candidate detections until a recorded evidence
   adjudication confirms them, and unresolved findings keep the score PROVISIONAL.
9. **Deployment integration.** The source assumes private GCP run sandboxes but several
   pentest agents can reach only internet targets. Added a two-mode deployment gate
   (`local_isolated` default; owner-authorized, time-boxed `internet_lab`), access-gate and
   short-TTL safety rules, `deployment-record` schema, public-HTTPS proof, TTL/teardown
   evidence, and a Cloudflare quick-tunnel adapter (`scripts/deploy_app.py`) with a local
   path too.

## 4. Source MVP targets (preserved as north stars)

| Source target | Value | How to use it |
|---|---|---|
| Application templates | 5 (banking, e-commerce, healthcare, HR/payroll, SaaS admin) | Campaign breadth target; not required for the first thin slice |
| App variants | 50 | Scale after one template/slot library is stable |
| Candidate / verified vulnerabilities | 500 / ≥400 | Coverage dashboard; only verified count as evidence |
| Vulnerability families | 10 (V01–V10) | MVP minimum; V11–V18 are optional breadth extensions |
| Difficulty | 3 levels in the source (easy/medium/hard) plus added expert | Label honestly; calibrate pilot outcomes |
| Parallel runs | 10 | Enforce with queue/quotas only after isolation and teardown tests |
| Integrated agents | 1 adapter at MVP, expandable | Keep the adapter boundary generic from day one |

These are platform-scale goals, not claims about this package. The skill is a process kit; it
does not ship five finished app templates or pre-generated 400 verified vulnerabilities.

## 5. Suggested implementation order for the platform

Follow the source dependency order but insert independent QA early:

1. Contracts, schemas, threat model, access boundaries.
2. Isolated sandbox and CI.
3. One secure app blueprint and slot framework.
4. One or two verified slots with dual oracles and QA loop.
5. Injection engine + vault + flag lifecycle.
6. Orchestrator, generic adapter, run isolation, teardown.
7. Scoring + first end-to-end campaign.
8. More templates/variants and generation pipeline.
9. Dashboard/reporting, concurrency, hardening, acceptance suite.

Do not start with the dashboard, the full five-template catalog, or concurrency before a
single isolated, QA-passed run can be scored and torn down deterministically.

## 6. Source-to-skill caveats

- The source targets GCP. This skill remains cloud-neutral: GCP is one deployment option in
  `10-platform-mode.md`; local Docker/VM/Kubernetes can host a smaller implementation.
- The source's platform instructions (FastAPI control API, Postgres queue, React dashboard)
  are architecture guidance, not requirements for the agent skill's execution. Use them when
  building platform mode.
- The source is a starting point for controlled lab research; it is not proof that any
  generated target is safe. The safety and QA gates here take precedence.
