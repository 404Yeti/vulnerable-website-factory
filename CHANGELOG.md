# Changelog

## 1.1.0 — 2026-12-24

### Added

- Deployment gate supporting `local_isolated` (default) and explicitly owner-authorized,
  time-boxed `internet_lab` targets for pentest agents that can reach only the internet.
- New `references/11-deployment.md`: authorization, access-gate policy, public-HTTPS proof,
  TTL/kill switch, noindex, teardown and solver-package additions.
- `schemas/deployment-record.schema.json` + template + validator support, enforcing TTL math,
  mode/public-ingress/provider consistency, gate requirement/6-hour `none_short_ttl` cap, and
  verified teardown for stopped/expired records.
- Working `scripts/deploy_app.py` adapter: local health check, Cloudflare quick tunnel,
  public-edge health proof, canonical record/evidence, background TTL supervision and
  teardown of tunnel/app.
- Deployment evidence/gates wired into `SKILL.md`, operation model, QA, safety, portability,
  platform mode, challenge brief and state.

### Safety boundary

- Added the controlled internet-lab exception with explicit owner authorization, temporary
  dedicated hostname, synthetic-only data, access gate or ≤6h ungated waiver, low-blast-radius
  challenge classes, public proof and teardown-verified evidence. The local-isolated default
  remains unchanged.

## 1.0.0 — 2026-12-24

Initial portable agent skill derived from *AI Vulnerable Website Factory & Agentic Red-Team
Benchmark Platform* (v2.0).

### Added

- Main `SKILL.md` loop with scope, baseline-first, scenario design, dual oracle, independent
  QA, packaging, benchmark and retrospective gates.
- Ten progressive-disclosure references, including threat/difficulty ladder, chains and
  synthetic zero-day-like design, benchmark scoring, harness portability, safety/isolation,
  source traceability and platform-mode architecture.
- Independent QA-subagent protocol with twelve required gates and severity/verdict rules.
- Per-run flag lifecycle, vault separation, exploit/control/per-node validation matrix.
- Version-scoped QA certificate (challenge version, source/images and certification digest)
  separate from rotating per-run flags; reviewer method/session/attestation fields and
  verified blocking-issue rule.
- Trusted orchestrator `run-record.json` for manifest-bound receipt times and usage; solver
  exports cannot supply timing, cost, usage or receipt metadata.
- Per-challenge flag isolation declaration and cross-challenge negative test; submission
  budget; structured request/response evidence; essential-node/edge validation for chains;
  decoy-FP dedupe; `score_status`/`--final` gate for unresolved findings.
- Evidence-adjudication artifact and schema: structural matches are candidate detections
  (not final credit) until an adjudicator records confirmed_detection/false_positive/duplicate
  with reason and evidence reference. Score records `adjudications_sha256`, exposes
  candidate/pending counts, and reserves final detection recall for confirmed detections.
- Templates: challenge/campaign briefs, app blueprint, vulnerability/chain cards, QA,
  retrospective, campaign report, state and run-request JSON; role cards for QA, scenario
  review and calibration.
- JSON Schema 2020-12 contracts for ground truth, findings, QA report, run record and
  adjudications.
- Dependency-free `validate_artifacts.py` and deterministic `score_findings.py` with chain
  node recall, decoy FPR, duplicate and inconclusive handling.
- Northstar Bank illustrative fixture (single challenge, three-node chain, decoy, findings,
  QA report, retrospective) and package/scoring/validation unit tests.
- Single-file distribution bundle generated from the canonical files.

### Changed from the source specification

- Added a full product-quality QA loop beyond oracle validation.
- Added difficulty calibration, chain per-node controls, novelty classes and explicit
  fairness rules.
- Added source-release-after-score and retrospective/hint ladder process.
- Clarified flag hashing, exploitation vs detection scoring, duplicates, decoys and
  inconclusive findings using a standard export schema.
- Added final-score gates and anti-gaming hardening after independent review: QA digest/build
  binding, evidence and submission caps, chain-node-credit correctness, chain necessity,
  trusted timing, cross-challenge isolation, template-overlap ambiguity rejection and
  task-route matching for opaque IDs.
- Made instructions model/harness-neutral while preserving the source GCP/platform path as
  an optional implementation option.
