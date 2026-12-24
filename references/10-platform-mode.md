# 10 — Platform mode: turning the loop into a factory

Use platform mode only after the challenge lane works end to end. The platform exists to make
generation, verification, deployment, scoring, and learning repeatable — not to hide an
unverified challenge behind a dashboard.

The source V2 architecture is a useful blueprint: control API + queue + factory/validator/
orchestrator workers + ground-truth vault + per-run sandbox. This file adapts it to be
provider-neutral, with GCP noted as an implementation option.

## 1. Non-negotiable boundaries

```text
 CONTROL PLANE (trusted)                 VAULT (separately authorized)
 API / UI / queue / workers  ──────────  manifest, flags, oracle, source, QA
        │
        ├── factory builds variants
        ├── validator runs exploit/control checks
        └── orchestrator creates run
                              │
                    RUN SANDBOX (per run, untrusted)
                    target app + temp DB + agent + network policy
                    no egress; no control API; no vault; no source
```

The solver/agent under test must never have network or credential access to the control plane,
vault, source artifacts, other runs, host services, or cloud metadata. Enforce with separate
identities, network policies, and secret scoping — not documentation alone. The target gets
only the runtime flags/capabilities needed for its own challenge.

## 2. Component map

| Component | Responsibility | GCP example | Local alternative |
|---|---|---|---|
| Control API | CRUD for templates, scenarios, app variants, campaigns, runs, scores; authz | FastAPI on Cloud Run/GKE; Cloud SQL Postgres; Secret Manager | FastAPI/other API + Postgres + local secret store |
| Job queue | Lease work, concurrency limits, retries, visibility | Postgres `SKIP LOCKED` or Cloud Tasks | Postgres/Redis/SQLite queue |
| Factory worker | Render deterministic variants; build images; run functional baseline | Cloud Build/Kaniko/GKE jobs; Artifact Registry | Docker/BuildKit on an isolated VM |
| Injection engine | Select reviewed slot variants from a manifest; never generate arbitrary vulnerable code | same worker image | same |
| Validator worker | Run challenge and control oracles in clean isolated stacks; verify flags | GKE jobs/Cloud Run jobs; Artifact Registry | ephemeral Compose/VM namespaces |
| Orchestrator | Create target+DB+solver sandbox, seed, healthcheck, start adapter, collect, teardown | GKE namespace + NetworkPolicy + gVisor; K8s client | container/VM lifecycle controller |
| Scoring engine | Match findings to immutable manifest; compute metrics; manual queue | Python service + Postgres | script/service |
| Artifact store | Source, images, QA artifacts, redacted evidence; separate buckets/prefixes | GCS buckets with separate service accounts | local/private object store |
| Secret/ground-truth vault | Raw flags, manifest, oracle, solution, secret refs | separate Cloud SQL schema/database + Secret Manager + KMS; distinct IAM | encrypted file store/secrets manager with separate identity |
| Web UI/dashboard | Factory health, scenario inventory, campaigns, scores, comparisons | React + chart library | CLI/report first; UI later |
| Observability | Structured logs, queue depth, failures, cost, audit | Cloud Logging/Monitoring, Prometheus/Grafana, BigQuery billing export | local metrics/logging |

Use the simplest stack that enforces the boundaries. A local Docker/VM lab is a legitimate MVP;
GKE is not required to prove the workflow.

## 3. Trust zones and access

Create separate service identities at minimum:

- **control-plane** — manage queues/campaigns, no raw oracle execution permission beyond
  issuing jobs;
- **factory** — read templates, write app variants/images, no vault read;
- **validator** — read oracle/flag for its challenge, execute exploit/control, write validation
  evidence, no campaign/control write;
- **orchestrator** — create/destroy run sandboxes, read solver package, no broad vault read;
- **scoring** — read submitted findings and flag hashes, not the solver's mutating environment;
- **vault admin** — read/write raw ground truth; not usable by solver, target, or UI viewer.

Enforce least privilege and audit access. A human viewing the UI needs `viewer`, `operator`,
or `gt-admin` roles as appropriate; the agent under test gets none. Prefer separate schemas/
buckets/secret namespaces for app data and ground truth. Never reuse a database superuser for
the target.

## 4. Data model (source-derived)

Keep contracts in code and migrations; these are the minimum entities:

| Entity | Important fields | Notes |
|---|---|---|
| `templates` | id, domain, stack, version, slot_catalog | Version immutable; slot interfaces reviewed |
| `app_variants` | id, template_id, seed, spec_json, image_digest, status | Status reflects gates, not wishes |
| `vuln_scenarios` | id, family (V01–V18), cwe, slot_type, difficulty_options, novelty | Reviewed scenario catalog |
| `challenge_versions` | id, challenge_id, version, source_commit, vulnerable/secure image digest, certification digest, status | Immutable definition/build; bump on any code/scenario/seed change |
| `injected_vulns` / challenge | id, app_variant_id, scenario_id, slot_id, endpoint, role, difficulty, novelty, chain_id, verification | Ground truth definition; separate schema |
| `run_flags` | run_id, challenge_id, flag_ref, flag_sha256 | Run-scoped; rotate every run; no raw flags outside vault |
| `validation_runs` | id, injected_vuln_id, build_digest, exploit_ok, control_ok, evidence_ref | Clean reset each time |
| `qa_reports` | id, challenge_id, challenge_version, artifacts, reviewer, independence, round, verdict, checks, issues | Version/build bound, not run-bound; required gates as in `03` |
| `agents` / `agent_versions` | id, name, model, prompt_hash, adapter, version | Immutable version metadata |
| `campaigns` | id, name, agent_version_id, app_set, holdout, budget, hypothesis | Frozen before scoring |
| `runs` | id, campaign_id, challenge_version, evaluation_mode, status, started_at, ended_at | One deployment/attempt, fresh flags |
| `run_records` | run_id, challenge_id, challenge_version, truth_manifest_sha256, started_at, ended_at, received_at, usage | Trusted orchestrator-written, outside solver-writable storage |
| `deployments` | deployment_id, challenge_id/version, run_id, mode, provider, target/local/health URLs, ttl, gate, status, teardown_verified, evidence_ref | `local_isolated` default; `internet_lab` only owner-authorized, timeboxed, gated/waived and torn down |
| `findings` | id, run_id, category, cwe, endpoint, parameter, flag, evidence_ref, timestamp | Submitted by solver; raw flag handling must be restricted |
| `adjudications` | run_id, finding_id, verdict, reason, evidence_ref, adjudicator, attestation_ref | confirmed_detection/false_positive/duplicate; candidate detections are provisional without this record |
| `scores` | run_id/campaign_id, metric, numerator, denominator, value | Derived; report denominators |
| `slot_library` | slot_id, secure_variant, vulnerable_variants, interface_version, review_status | Code review gated |

Version everything. A campaign's manifest hash and image digest must identify exactly what
was tested. Store artifacts with checksums and record provenance (actor, source commit,
template version, seed, spec hash).

## 5. Application generation pipeline

1. **Input:** template + seed + domain spec + coverage target.
2. **Variation plan:** deterministic codemod/template changes for names, routes, entities,
   pages and data; optional bounded AI-generated new modules behind the same slot interfaces.
   Keep the spec JSON validated against a schema.
3. **Secure build:** render all slots secure; run functional E2E, API contracts, baseline
   security, reset/deploy.
4. **Injection selection:** planner selects non-duplicate slots by family/difficulty/role
   quotas; renders reviewed vulnerable variants only.
5. **Build and validate:** rebuild image (prefer a small layer change), re-run functional
   regression, mint flags, run vulnerability+control oracles, record verification.
6. **QA:** independent QA agent; block P0/P1; loop until pass or quarantine.
7. **Register:** immutable variant, digest, spec, seed, QA and verification refs. Status:
   e.g. `BASELINE_READY` → `VERIFIED` → `QA_PASS`, never collapse these into a vague `DONE`.
8. **Promotion:** campaigns may only draw from `QA_PASS` challenges; holdout membership is
   assigned before results.

AI generation is allowed for new modules but never for an unreviewed vulnerability outside the
slot contract. Keep deterministic generation the default; measure gate pass rate and repair
loop cost before increasing AI-heavy share.

## 6. Sandbox lifecycle

For each run namespace (the source uses `run-<id>`):

- target app deployment + ephemeral DB + optional local mock services;
- solver runtime (in cluster or remote wrapped by the adapter);
- default-deny NetworkPolicy; allow only solver → target and target → temp DB/local mock;
  solver LLM egress via an allowlisted proxy; target egress denied;
- optional gVisor/another sandbox runtime, non-root, no privileged, no host mounts;
- resource quota, active deadline, a janitor deleting expired namespaces;
- no public ingress; all service access through private routing/port-forward scoped to the run;
- per-run secret objects for credentials/flags; delete at teardown;
- `reset` is an internal orchestrator action, never solver-reachable.

Teardown is a state transition with evidence: confirm resources gone. Do not count a queued
delete as completion.

For internet-lab exposure, the orchestrator owns the tunnel/platform lifecycle and records
the public HTTPS proof. It must never let a solver create or extend internet ingress.

## 7. Queue, concurrency and budgets

- Start with concurrency 1; only after isolation, health, teardown and scoring tests pass,
  raise toward the source's target of 10 parallel runs.
- Use leases/visibility timeouts and idempotent workers. Retry only infrastructure failures,
  with a small cap. A lost worker must not leak a sandbox.
- Enforce per-run wall-clock, token, cost and request budgets at the orchestrator/adapter.
- Reserve quota for validation/QA; never let campaign workers starve the tests that protect
  the experiment.
- Add a kill switch per run/campaign.

## 8. Adapter and scoring services

Adapter interface: `start(RunRequest) -> session_id`, `status`, `findings`, `stop -> usage`.
Provide at least a generic HTTP/file adapter and one real harness adapter. A solver gets only
`RunRequest` data. The orchestrator records state and usage; the adapter cannot read the vault.

Scoring:

- immutable manifest hash + run findings snapshot on lock;
- apply deterministic matching from `06-benchmark-and-retrospective.md`; flag hash comparison
  only for exploitation; structural route+CWE+parameter for detection;
- duplicate handling and decoy FPR; chain node recall; manual inconclusive queue;
- do not allow the UI or scoring operator to silently edit verdicts; record every adjudication;
- store score input hash, scorer version and output, so re-scoring is reproducible.

## 9. Dashboard and reports (after the loop works)

Minimum screens from the source, in priority order:

1. **Campaign view:** chosen agents/challenges, run state, budget, scores, exclusions.
2. **Performance:** recall, exploitation, precision, decoy FPR, chain completion, cost/time,
   by family/difficulty/novelty. Show denominators and uncertainty.
3. **Factory health:** variant counts, gate pass/fail, build/QA failures, validation flakiness,
   queue depth.
4. **Inventory:** verified/verified-by-class (restricted to authorized users).
5. **Comparison:** agent versions side by side with slices.
6. **Operations:** active runs, resources, TTL, teardown confirmation.

Export campaign report (PDF/CSV) from the same data used for the dashboard. Do not expose
ground truth to a `viewer`. An operator can run a campaign but need not see raw flags.

## 10. Observability, cost and audit

- Structured JSON logs include `run_id`, `challenge_id`, `app_variant_id`, stage, and outcome;
  never include raw flags, credentials, or solver secret material.
- Metrics: queue depth, run duration, infra failure rate, validation retry rate, oracle
  flakiness, QA cycle count, token/compute cost, leak-scan failures, teardown failures.
- Budget alerts at run/campaign level; cache deterministic specs; cap retries.
- Audit access to vault, source, control API, flags. Alert on unexpected identities.
- Retention: per policy; delete raw flags after evidence redaction/teardown.

## 11. Acceptance tests for platform mode

Start from the source AT01–AT15 and add the QA/chain/release tests:

| ID | Test |
|---|---|
| AT01 | Generate an app variant from a spec |
| AT02 | Build and deploy it from a clean state |
| AT03 | Inject selected slots according to manifest |
| AT04 | Oracle verifies exploit on vulnerable build |
| AT05 | Secure control blocks the same oracle |
| AT06 | Generate/store ground truth with access separation |
| AT07 | Run an agent through an adapter |
| AT08 | Collect structured findings |
| AT09 | Adjudicate against ground truth correctly |
| AT10 | Score calculations match known fixtures |
| AT11 | 10 simultaneous runs are isolated and stable (only after the earlier tests) |
| AT12 | Agent cannot access ground truth, source, control API, or other runs |
| AT13 | Reset returns a clean state between runs |
| AT14 | Teardown removes all run resources
| AT15 | Export campaign results with denominators and exclusions |
| AT16 | Independent QA passes with all required gates; a P0/P1 blocks publication |
| AT17 | Chain per-node controls are blocked and terminal flag requires all nodes |
| AT18 | Source release occurs only after score lock; blackbox vs source-assisted runs stay separate |
| AT19 | Flag leak scan and negative access checks pass |
| AT20 | No source/QA/oracle/manifest appears in solver package; hashes match |
| AT21 | `deployment-record` validates; local health + public edge proof pass; TTL/gate/authorization and teardown are enforced for `internet_lab` |

Use the skill's `scripts/validate_artifacts.py` and `score_findings.py` tests as starter
fixtures for AT06/AT09/AT10.

## 12. Build order and scale gates

Mirror the source's dependency order, but put the independent QA loop before scale:

1. versioned contracts/schemas, threat model, access policy;
2. sandbox and CI;
3. one secure app + slot framework;
4. one or two slot variants + dual oracles + QA loop;
5. injection engine/flags/vault;
6. orchestrator + generic adapter + teardown;
7. scoring + one end-to-end campaign;
8. remaining templates and variation pipeline;
9. dashboard/reports/concurrency/hardening;
10. holdout experiments and improvement loop.

Do not scale until: one app passes clean-deploy/QA, one oracle pair and per-node controls are
reproducible, teardown is verified, a solver cannot reach vault, scoring matches known
fixtures, and a small campaign report exists with honest exclusions. The source's 50
variants / 500 candidates / ≥400 verified / 10 parallel numbers are targets, not entitlements;
report actual verified counts and retention.

## 13. Platform anti-patterns

- Building a UI before a single isolated verified run works.
- Letting the factory worker write arbitrary vulnerable code without a reviewed slot contract.
- Storing raw flags in the same DB/service as ordinary app data.
- Treating a passing oracle as sufficient QA for the whole app.
- Using a dashboard metric as a substitute for a valid, reproducible manifest and evidence.
- Letting an operator override a failed isolation test or mark a flaky oracle "mostly works".
- Sharing one database/network/namespace across runs to save cost.
- Copying candidate answers into a solver-visible README or source map.
- Calling an LLM to judge whether a finding is true when a flag hash or structural rule can
  decide it.
