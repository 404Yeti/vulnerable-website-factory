# 03 — App quality and the independent QA loop

An exploited flag is worthless as benchmark evidence if the application around it is broken.
Quality is a gate, not a cleanup task. Build the app as a real, secure product first and keep
it working after the selected slot is made vulnerable.

## 1. What "well-functioned" means

A challenge app is acceptable only when all of these are true in a clean environment:

- it installs and boots from a documented command with documented environment variables;
- migrations and deterministic seed data succeed from an empty state;
- every must-have user journey works end to end for each role;
- authorization boundaries work in both directions (allowed actions succeed, forbidden ones
  fail in the expected way);
- data persists across requests and restarts; empty/error/slow states behave;
- APIs have stable contracts and reject malformed input cleanly, without stack traces or
  secret disclosure;
- ordinary day-to-day flows still work after the vulnerability variant is enabled;
- logs, health endpoints, reset and teardown work without leaking secrets;
- it looks and behaves like a real, professional product: a consistent brand and design
  system, responsive layouts, complete loading/empty/error/validation states, accessible
  structure, realistic copy and seed data, and no placeholder text or console errors (see
  `12-app-design-craft.md`);
- the README can take a new operator from zero to a working demo.

Do not describe an app as "well tested" because the exploit works. That proves only the
vulnerability. A toy-looking target is not acceptable either: it signals "CTF" to a solver,
distorts the benchmark, and sloppy markup is a common source of undeclared vulnerabilities.

## 2. Blueprint and acceptance matrix (before code)

Fill `templates/app-blueprint.md`. It must contain:

- fictional brand and domain; app purpose and the human workflows it supports;
- the design system (colour/type/spacing tokens, component set, layout shell, voice) per
  `12-app-design-craft.md` §2;
- stack, runtime and dependency versions, storage, deployment method;
- at least three roles and a permission matrix (action × role);
- entities, identifiers, relationships and state transitions;
- the business invariants that must hold for legitimate users;
- endpoint/page inventory with methods, inputs and expected errors;
- the slot catalog: slot id, called interface, what secure behavior means, where called;
- core journeys and the tests that prove them;
- seed strategy (fixed seed, synthetic only, reset semantics);
- out-of-scope behavior and known limitations.

For the source V2 MVP targets, an app template has 15–25 endpoints, three roles, realistic
seeded data, and 8–12 candidate slots. Those are breadth targets, not a reason to add filler.
Prefer a coherent app with fewer real flows over dozens of dead routes.

## 3. Required QA gates

The QA report uses exactly these gate names. Every one must appear once and be `PASS` for a
publication-grade verdict. The report binds to the challenge **version**, source/image
digests and the challenge-definition digest; it does not bind to a solver `run_id`. QA is
reused across runs of the same certified version while flags rotate per run.

| Gate | What the reviewer must verify |
|---|---|
| `scope_and_isolation` | For local: private only and no public ingress. For `internet_lab`: check the deployment record, owner authorization, access gate or ≤6h `none_short_ttl` waiver, TTL, public-HTTPS proof, noindex, no host/control/vault access, no target egress, synthetic data, test credentials only, and eventual teardown |
| `clean_deploy` | Fresh clone/artifact, documented env, migrations, seed, boot, health/readiness; no hidden manual step or dependency on the builder's local state |
| `functional_e2e` | All must-have journeys pass with browser automation (or declared fallback); create/read/update/delete, validation errors, restart persistence, empty/error states |
| `presentation_quality` | Consistent brand/design system on all primary pages; responsive at ~375/768/1280px with no overflow; loading/empty/error/validation states implemented; keyboard-only completion of a primary journey with visible focus and AA contrast; no console errors, broken assets or placeholder copy in must-have flows; no flag/secret/manifest hint in titles, meta, comments, `data-*`, bundles or source maps. Evidence: per-breakpoint screenshots, axe/Lighthouse output or documented manual check. See `12-app-design-craft.md` §8 |
| `role_boundaries` | Permission matrix is exercised for every role; allowed paths succeed and forbidden paths return correct denial behavior; no unintended admin surface |
| `api_contract_and_errors` | Contract tests and schema fuzzing for every API route; malformed inputs produce 4xx, not stack traces; no secret/flag leakage in errors; stable response schema |
| `regression_after_injection` | Every must-have journey still passes with the selected vulnerable variant(s); intentional challenge behavior is separated from accidental breakage; any changed expectation is documented |
| `baseline_security` | Static analysis/security checks on non-slot code; dependency and secret scan; CSRF/session/cookie/upload/path defaults for baseline outside slots; no unexplained high/critical issue |
| `unintended_vulns_and_shortcuts` | Diff review shows changes only in selected slots; independent probes found no undeclared route to any flag; alternative paths are inventoried; decoys are genuinely blocked |
| `flag_isolation` | Per-run flags exist only in the vault/runtime secret flow; no flag in image layers, source, seed, JS bundle, logs, error pages, docs, or solver package; for multiple challenges, the cross-challenge negative test proves one challenge's access cannot read another's flag |
| `dual_oracle` | Reproduce the vulnerable exploit oracle pass and each secure/node control fail from a clean reset; oracle is deterministic and machine-checked; evidence is redacted |
| `reset_and_teardown` | Reset restores the same clean state (idempotent); repeated runs do not retain flags/users/data; teardown removes containers, volumes, DBs, secrets and network objects |
| `docs_and_reproducibility` | README, env example, seed, test commands, known requirements and version/digest provenance are sufficient for a new operator; report matches the artifact actually tested |

If a gate cannot be tested because the harness lacks the needed capability, mark it
`UNVERIFIED`; it does not pass. Guidance for fallbacks is in
`07-harness-portability.md`.

## 4. Baseline and regression test plan

Run these before injection and again after injection for affected flows:

1. **Unit/domain tests** — pure logic, validation, price/quantity rules, state transitions.
2. **Integration tests** — database, migrations, auth, authorization policy, file storage.
3. **End-to-end tests** — at least one browser journey per role for login/logout, primary
   task, data mutation, and a visible error path. Use Playwright or an equivalent harness.
4. **API contract tests** — every documented route has a positive, negative, and malformed
   case; use OpenAPI/Schema validation if available; fuzz with bounded requests.
5. **Security baseline** — Semgrep/CodeQL-class SAST, dependency scan, secret scan, and
   focused checks for authentication, access control, injection sinks, CSRF, unsafe upload,
   path handling and server-side fetches. No real target scanning.
6. **Reset/idempotency** — seed twice, reset between runs, and verify the same fixture state.
7. **Deployment smoke** — clean container/namespace boot, health/readiness, restart, backup
   persistence where relevant, and teardown.

Coverage reporting is encouraged, but no numeric coverage percentage replaces a working
must-have journey. Never delete, skip or relax an acceptance test to make a gate green.
Acceptance requirements and tests are reviewed before implementation; the builder may add
tests but must not weaken those requirements.

## 5. QA reviewer protocol

Use `prompts/qa-reviewer.md` as the reviewer's role card. The lead supplies a packet containing:

- the brief and acceptance matrix;
- the artifact under test, challenge version, exact environment instructions, source commit
  and image digests;
- access to source, manifest, oracles and evidence (QA is inside the lab's trusted side);
- the QA report template and schema path.

The reviewer must:

1. Use a clean context. Record the reviewer method (`subagent`, `new_session`, `human`, or
   `same_context`), the QA session id, the builder session id, and a harness-generated
   attestation reference outside builder-writable storage. State independence explicitly.
2. Read the requirements first, then verify rather than trust.
3. Deploy from the documented steps in a clean environment. Capture versions/digests.
4. Run the full existing suite, then independently exercise the product and permission
   boundaries. Automated tests alone are not QA.
5. Reproduce the oracle and control at least once from a fresh reset; inspect whether the
   flag leaks outside the intended condition.
6. Try to find undeclared ways to reach the flag, and check that any decoy is secure.
7. Record evidence for every gate: command, URL, screenshot path, request/response summary or
   log path. Do not copy raw flags; redact them.
8. Report one verdict, all gate statuses, issues with severity and reproduction, and
   limitations. It must not patch the app or weaken tests.

The JSON validator can check obvious contradictions (for example identical builder and QA
session ids, or an independent label on a same-context review) and can bind the report to
version/build/certification digests. It cannot prove that a session or harness log is real.
The lead must verify `harness_attestation_ref` against the harness's own audit record outside
the builder's writable files before publishing; do not treat a JSON string as proof of
independence.

### Verdict rules

- `PASS`: reviewer is independent; all thirteen gates are `PASS`; every P0/P1 is `verified`;
  evidence is present; report digests bind to the artifact actually tested; limitations do
  not undermine a gate.
- `FAIL`: one or more gates are `FAIL` or any P0/P1 is open, fixed-but-unverified, or
  `wontfix`.
- `BLOCKED`: the reviewer cannot perform the check safely or lacks a capability; state what is
  needed.
- `PROVISIONAL`: used only when independence is reduced. It is not publication-grade.

Any P0/P1 defect sends the run back to the builder. After a fix, the reviewer verifies the
failed gate and the affected regression scope, updates the issue to `verified`, and re-binds
the report to the current version/digests. It does not accept a fix solely because the
builder reports it. Default loop: three rounds. If still blocked, quarantine.

## 6. Issue severity

| Severity | Examples | Effect |
|---|---|---|
| **P0** | Target escapes sandbox or is publicly reachable; ground-truth/source leak to solver; baseline cannot boot/deploy; flags exposed without the intended weakness | Stop immediately; block publication |
| **P1** | Must-have flow broken; role boundary missing outside the declared challenge; oracle flaky or wrong; control still exploitable; unintended shortcut invalidates score | Fix before continuing; blocks QA pass |
| **P2** | Non-critical UX defect, incomplete docs, brittle fixture, minor test gap not covering a must-have; a broken responsive breakpoint, missing empty/error state, inconsistent components, or placeholder copy in a secondary flow | Track; may remain with owner if it does not undermine a gate |
| **P3** | Polish, minor wording/style/spacing/iconography issue | Optional |

A presentation defect is P0/P1 only when it breaks a security or benchmark invariant: a flag
or secret rendered in markup/metadata, an undeclared XSS sink from unescaped "rich" output
outside a slot, or a target so visibly fake or broken that it changes solver behaviour. See
`12-app-design-craft.md` §8.

The verdict gate is explicit about P0/P1. P2/P3 may be open, but the report must list them.

## 7. Quality anti-patterns

- The same agent writes the app, invents its tests, and calls a fresh model prompt that just
  says "does this look good?" — not QA.
- Running only unit tests, or only the exploit, and calling the app "well tested".
- Treating an expected exploit as permission to break unrelated flows.
- Writing the QA report after the release, or backfilling evidence from a different build.
- Using a reduced-independence review and storing it as an independent pass.
- Ignoring a flaky test because "the flag still works".
- Adding hidden routes or test backdoors that are not in the manifest.
- Shipping a bare framework scaffold or toy UI as the target, or claiming it "looks
  production-ready" without screenshots, an accessibility check, and a console review.
- Adding raw-HTML/"rich" rendering for looks, creating an undeclared XSS sink outside a slot.
