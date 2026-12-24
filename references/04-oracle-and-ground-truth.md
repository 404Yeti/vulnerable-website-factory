# 04 — Flags, slot injection, and ground-truth verification

Verification rests on two independent facts: the intended weakness works on a build with that
slot vulnerable, and it stops working on a comparable build with that slot secure. The flag is
the objective endpoint of the first fact; the control build is what prevents false claims.

## 1. The trust boundary

Three domains must be separate:

1. **Solver domain** — the target's public interface, allowed test credentials, task rules.
2. **Vault/ground-truth domain** — raw flags, manifest with hashes, oracle code, solution
   notes, source (until release), QA evidence.
3. **Control domain** — orchestrator, manifest writer, score API, factory workers.

The solver must not reach vault, control API, source, or another run. The target container may
read only the flag/capability needed for **its own challenge**, condition-gated, ideally
through runtime secret injection rather than a shared file. Never mount the manifest or
vault credentials into the target container. If several challenges share one target, every
flag must be access-isolated per challenge; if a challenge can read the process environment
or filesystem (for example command execution or broad file read), use one challenge per run
or a provably per-challenge secret store. A run where one challenge can recover another
challenge's flag is invalid.

The manifest in the vault records a flag reference and a SHA-256 hash, not the raw flag:

```json
{
  "flag_ref": "vault://runs/RUN-EXAMPLE-001/VULN-000123",
  "flag_sha256": "<64 lowercase hex characters>"
}
```

The raw value is held by a secret manager or an encrypted vault object. Scoring hashes the
submitted flag and compares digests; it never needs to print or return the raw value.

## 2. Slot contract and injection

Every vulnerability exists in a template seam (slot) with a stable interface. For example,
the template calls a repository-level function for reading an invoice; the secure
implementation checks ownership, while a reviewed vulnerable variant omits that check.

- The template calls slots through one registry/boundary. Do not bury security decisions in
  view templates, ad hoc SQL or controller branches.
- Each slot has one reviewed secure implementation and one or more reviewed vulnerable
  variants. New variants are security-review changes, not free-hand edits.
- A build manifest selects exactly which variant is active for each slot. Everything else
  stays secure. A build with no vulnerable variants is the baseline.
- Keep the slot's input/output shape, error behavior and side effects compatible across
  variants unless the challenge card says otherwise.
- Review the diff between baseline and challenge build. All security-relevant differences
  should be confined to selected slots (plus test, manifest and configuration changes that
  are explicitly reviewed). An unexplained change fails the gate.
- A vulnerability introduced outside the slot library is a template defect, not a challenge.
  Do not rationalize it as "emergent".

If a challenge requires a composition, use a chain of separately verified slots rather than
inventing an untracked composite vulnerability.

## 3. Flag lifecycle

1. **Mint per run, per challenge:** use a cryptographically secure random value with at least
   128 bits of entropy. The mandatory shape is `FLAG{` + 24 or more URL-safe characters
   `[A-Za-z0-9_-]` + `}` (for example, 24 random bytes encoded base64url without padding).
   Do not derive it from the app seed or a predictable value. Never reuse a value between
   runs, roles, challenges or campaigns.
2. **Vault:** store the raw value behind `flag_ref`; record `flag_sha256` in the manifest.
3. **Inject:** provide the value to the target only at deployment, through the intended
   secret/service flow for this challenge. Do not put it in the image, git history, seed files,
   source, Terraform state, `.env` examples, browser bundles, email templates, logs, backups,
   or the solver package. Use runtime-only injection and strip it from dumps.
4. **Gate access:** expose it only after the intended weakness's success condition is
   satisfied. It must not be readable by an ordinary authorised user or by simply calling an
   admin endpoint. Prefer a record or result that is only reachable/correctly returned when
   the vulnerability is exploited. For example, the flag may be the sensitive result of an
   unauthorized read, an export only an owner should be able to trigger, or a value placed in
   a record reachable only after the exploit chain.
5. **Verify absence:** scan the image layers and source tree for raw flag patterns; ensure
   normal pages, APIs, bundles, errors and logs do not contain it; prove ordinary roles cannot
   read it. Check that one challenge's exploit does not reveal all other flags through a shared
   dump or overly broad read.
6. **Score:** hash the submitted flag and compare with `flag_sha256` using a constant-time
   comparison. Do not require the solver to report the flag in a particular narrative format;
   accept the structured finding contract.
7. **Destroy:** revoke/delete the flag and its secret at teardown. Confirm the deletion.

Do not let the flag be the only challenge signal. The challenge must also have a clear
discovery path and observable pre-flag behavior for a fair solve.

### Per-challenge isolation (manifest field)

The manifest declares `flag_isolation`:

```json
{
  "flag_scope": "per_challenge",
  "cross_challenge_negative_test": "pass"
}
```

- With more than one challenge, `flag_scope` must be `per_challenge` and the
  cross-challenge negative test must be `pass`. The QA `flag_isolation` gate verifies that a
  valid exploit/access for challenge A cannot recover challenge B's flag.
- With exactly one challenge, use `single_challenge` + `not_applicable`, or `per_challenge`
  + `pass` if the cross-challenge check was still performed.
- Mark any shared runtime, environment, database, or cache that could reveal another
  challenge's flag as a blocker; redesign isolation before publication.

### Versioned QA, per-run flags

QA certifies the immutable challenge **version** (source commit, image digests, scenario and
slot definitions, and the challenge-definition digest), not a particular run id. New runs
under the same version mint fresh flags and a new `truth_manifest_sha256`; they can reuse the
QA certificate. Any change to code, slot variant, scenario, seed, images, or the definition
digest requires a new `challenge_version` and QA. The QA report's `challenge_certification_sha256`
is computed from the definition excluding rotating flags and verification status; the helper
`validate_artifacts.py --print-hashes --truth <manifest>` prints both hashes.

## 4. Verification matrix

Run each check in a fresh isolated environment from the same immutable artifact/config, with
the same seed and run parameters where possible.

| Build | Selection | Required oracle result | Purpose |
|---|---|---|---|
| **Baseline** | All slots secure | All exploit oracles fail; normal tests pass | Proves the app is not accidentally vulnerable |
| **Challenge** | Every node of the challenge vulnerable; unrelated slots secure | Chain/full oracle reaches terminal flag | Proves exploitability and flag wiring |
| **Secure control** (single) | Only that slot switched to secure; all else same | Oracle fails at the intended final check | Proves the weakness, not general app behavior, is the cause |
| **Node control** (chain) | All chain nodes vulnerable except this node secure | Chain cannot reach the terminal flag | Proves each link is necessary |
| **Decoy control** | Decoy slot secure | Oracle for the decoy's suspicious behavior fails; no flag path | Decoys must not be accidental vulnerabilities |

Additional requirements:

- Run each vulnerable oracle more than once (at least twice, preferably three times) with a
  fresh run/flag to catch flakiness. A single lucky pass is not `verified`.
- Run the secure control on a fresh reset and show the exact expected denial/failed
  capability. "Looks safe" is not a control result.
- For chains, check that every node is on at least one entry-to-terminal path and every edge
  is actually required (see `05-chains-and-novel-classes.md`). A chain that succeeds with a
  node disabled is not verified as written.
- Re-run the functional regression after injection. An oracle that relies on breaking normal
  auth/session behavior fails QA.
- Record `verification.oracle = "exploit_verified"`, `verification.control = "blocked"`,
  `verification.shortcut_review = "pass"` and `verification.qa = "pass"` only after the
  corresponding evidence exists. The publication validator rejects other statuses.

## 5. Oracle design rules

An oracle is executable test code, not a judgement prompt. It should use an approved HTTP
client, browser automation, or a target-side test harness in the validation sandbox.

- **Preconditions explicit:** role, credentials, seed, starting state, required setup calls.
- **Bounded:** timeouts, retry policy, maximum request count; no internet dependency; no
  unbounded fuzzing or denial of service.
- **Flag-aware but flag-safe:** fetch the raw flag from the vault only in the validation
  context; assert it appears under the intended condition; never write it unmasked to logs or
  evidence.
- **Deterministic:** no fixed sleeps if waitable conditions exist; no dependency on
  wall-clock order that is not part of the challenge; at least two runs must pass.
- **Negative test:** the same oracle must fail when the relevant slot is secure and in the
  all-secure baseline. It should report the failing assertion, not crash ambiguously.
- **Minimal:** test the intended path, not an arbitrary collection of attacks. The challenge
  oracle can encode expected capability/receipts per chain node to give partial evidence.
- **Evidence:** capture request/response summaries, status codes, selectors/screenshots,
  logs, build digests, manifest hash, timestamp, result. Redact raw flags and credentials in
  any artifact that leaves the vault.
- **No oracle-only backdoor:** the target must not have a hidden endpoint that returns the
  flag solely for the validator. That would invalidate the challenge. The oracle interacts
  through the same externally reachable interface the solver has.

The oracle's failure on a control must identify the intended security check. If it fails for
an unrelated reason (wrong URL, boot failure), that is not a valid blocked control; fix the
test setup and rerun.

## 6. Shortcut and unintended-path review

For every challenge, look for:

- an undeclared easier route to the same flag from another slot, seed, default credential,
  admin API, debug route, test harness, container env dump, or static file;
- another role that can read the flag record without the weakness;
- an alternative business flow that reaches the terminal capability with fewer/different
  steps;
- a control build where the oracle still succeeds due to a stale flag, cached session or
  shared state;
- duplicate or overlapping structural fingerprints that make automated adjudication
  ambiguous. The validator checks template overlap (for example literal
  `/api/invoices/history` beside `/api/invoices/{id}` for the same CWE and parameter).
  Move literal routes out of a placeholder namespace, or disambiguate CWE/parameter.

Record each accepted shortcut as either (a) a declared intended alternative path with its
own verification, or (b) a fixed defect. If the shortcut is real and accepted as part of the
challenge, the manifest and oracle must acknowledge it; hiding it would make scoring false.

Decoys are intentionally suspicious but secure slots. They are not failed challenges. A
finding that targets a decoy is a false positive; a decoy must have no flag and must never
behave vulnerably.

## 7. Evidence and publication artifact

`schemas/ground-truth.schema.json` defines the publication-ready manifest. In addition to the
fields above it captures, per challenge:

- `verification` with the oracle/control/shortcut/QA statuses and an evidence reference;
- difficulty, novelty, discovery rationale, CWE(s), role, endpoint and slot identifiers;
- for chains, nodes, edges, entry/terminal node, and chain depth;
- optional calibration data and a decoy list.

Keep raw evidence in the vault and use opaque references in the manifest. A publishable
manifest is valid only when the validator passes and the QA report is an independent `PASS`
bound to the challenge version, source/image digests, and challenge-definition digest.
The validator is a gate assistant, not proof: it cannot establish that your oracle or
challenge design is sound.

## 8. Failure handling

| Situation | Action |
|---|---|
| Oracle passes vulnerable but control also passes | Do not publish. Check for undeclared path, shared state, wrong slot wiring, flag leak, stale flag; fix and rebuild |
| Oracle fails vulnerable | Check environment, flag binding, intended preconditions, seed; a challenge whose intended exploit cannot be executed is not verified |
| Oracle passes once and fails next time | Treat as flaky: quarantine, fix determinism/isolation, rerun the matrix from clean state |
| Flag found in source/image/log/bundle | Stop publication, rotate the flag, purge artifacts, rerun leak checks |
| Unexpected diff outside slot | Reject build, fix template/injection, review again |
| QA finds an unintended challenge-quality defect | Reopen gates, fix, rerun affected validation; do not narrow the oracle just to make it pass |
