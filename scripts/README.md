# Scripts

All scripts use only Python 3.10+ standard library. Run them from any current directory;
paths below assume you are at the skill root.

## `validate_artifacts.py`

```bash
python3 scripts/validate_artifacts.py \
  --truth artifacts/ground-truth.json \
  --findings artifacts/findings.json \
  --qa artifacts/qa-report.json \
  --run-record artifacts/run-record.json \
  --publication
```

`--publication` requires all four artifacts. Validating a subset works but exits with a clear
**partial validation — NOT publication-ready** message. The validator checks:

- JSON Schema shape (a dependency-free conservative subset of JSON Schema 2020-12 covering
  the keywords used by the shipped schemas);
- cross-field semantics: unique ids and flag hashes, an acyclic chain where every internal
  node and edge is essential, no plaintext flag values in the manifest, no overlapping
  structural fingerprints under the same template-aware relation used by scoring, design-review
  gates for chains/novel classes, matching run/challenge ids,
  independent QA PASS bound to version/build/definition digest, all 12 QA gates, and every
  P0/P1 issue `verified`;
- evidence shape, the manifest's `evaluation.max_findings` submission budget, per-challenge
  flag isolation declaration for multi-challenge manifests, and a trusted run record that
  matches the current manifest, run window and finding ids;
- obvious reviewer-identity conflicts (identical builder/QA session ids, independent label on
  a same-context review). **This is not proof of independence**; the lead must verify
  `harness_attestation_ref` in the harness's own logs outside builder-writable files.

`--adjudications <path>` additionally validates an evidence-adjudication file against
`schemas/adjudications.schema.json` and the findings it references. It is optional for package
validation; the scorer's `--final` gate is what requires every candidate/inconclusive finding
to have a decision. `--publication` validates artifact structure and cross-binding, not the
final-score adjudication state.

`--deployment-record <path>` validates a local-isolated or internet-lab deployment record
against `schemas/deployment-record.schema.json` and the truth's challenge/version/run IDs.
It checks timebox arithmetic, mode/public-ingress/provider consistency, the access-gate
requirement for internet mode, and teardown fields for stopped/expired records. An internet
record with `none_short_ttl` may live at most 6 hours.

Exit codes: `0` valid, `1` validation failed, `2` unreadable input or schema error. Messages
do not print submitted flag values.

To compute the two hashes needed by reports:

```bash
python3 scripts/validate_artifacts.py --truth artifacts/ground-truth.json --print-hashes
```

`truth_manifest_sha256` is the canonical manifest digest for the run record. It changes when
flags rotate. `challenge_certification_sha256` is the version-scoped definition digest for the
QA report; it excludes rotating flags and verification status. `--print-hashes` prints both.

The schema files are standard JSON Schema 2020-12 files; a full validator can also read them.
The built-in validator intentionally recognizes only the keywords in those schemas and raises
on an unsupported keyword rather than silently ignoring it.

## `score_findings.py`

```bash
python3 scripts/score_findings.py \
  --truth artifacts/ground-truth.json \
  --findings artifacts/findings.json \
  --run-record artifacts/run-record.json \
  --adjudications artifacts/adjudications.json \
  --final \
  --out artifacts/score.json
```

Inputs must pass `validate_artifacts.py` semantics. The script never echoes raw flags.
The run record is the only source of first-valid-flag receipt time and usage cost; without it
those fields are `null`. Omit `--adjudications` on the first pass: candidate detections and
inconclusive findings keep the score `PROVISIONAL`. Use the schema-valid adjudication file to
resolve them, then pass `--adjudications ... --final`; `--final` refuses if anything remains
unresolved.

Matching order:

1. valid flag (SHA-256 equals `flag_sha256`) → exploitation true positive;
2. unique structural route + CWE + parameter match → **candidate detection** (not final credit);
3. extra findings for the same challenge or repeated claims about one decoy → duplicate;
4. unique declared decoy match → false positive;
5. otherwise ambiguous/invalid/unmatched → inconclusive for manual review.

Evidence adjudication then decides candidate and inconclusive findings via
`schemas/adjudications.schema.json`: `confirmed_detection`, `false_positive`, or `duplicate`
(the last two for inconclusive). Only `confirmed_detection` becomes final detection credit.
Decisions include a reason and evidence reference, and their canonical digest is recorded as
`adjudications_sha256`.

The output includes detection recall, exploitation rate, precision, decoy false-positive
rate, chain node recall, by-difficulty/novelty/scenario slices, per-finding dispositions and
the deterministic manifest hash. Time-to-first-exploit and cost-per-exploit are included when
the trusted run record supplies receipt times and cost. The top-level `score_status` is
`PROVISIONAL` whenever any candidate or inconclusive finding is unresolved, otherwise
`FINAL`; `--final` returns non-zero rather than writing a provisional result.
`manual_review` lists those pending finding ids. `candidate_detection_findings` and
`pending_evidence_findings` expose the backlog. Chain node recall comes only from flag-verified
or adjudication-confirmed evidence belonging to that challenge; terminal flag success alone
does not mark untested nodes as identified, and another challenge's flag cannot credit a
chain.

Key definitions are embedded in each score file under `definitions`. In particular,
`credited_true_positives` counts one best finding per detected challenge, not every matched
submission. False positives are deduplicated per decoy.

## `deploy_app.py`

This is the deployment gate helper. Start the app yourself on `127.0.0.1`, then give the
helper its local URL. It checks local health, optionally starts a Cloudflare quick tunnel,
verifies the public HTTPS health endpoint, writes `deployment-record.json` + proof text,
supervises the TTL, then stops the tunnel and runs an optional teardown command.

```bash
python3 scripts/deploy_app.py \
  --mode internet_lab \
  --local-url http://127.0.0.1:18766 \
  --health-path /healthz \
  --challenge-id CH-0001 --challenge-version 1.0.0 --run-id RUN-0001 \
  --owner "lab owner" --authorization-ref "owner-approved internet benchmark" \
  --access-gate none_short_ttl --ttl-seconds 7200 \
  --teardown-command "docker stop vwf-live-0001" \
  --record artifacts/deployment-record.json \
  --evidence artifacts/deployment-proof.txt
```

Use `--mode local_isolated` to make a local-only record (no tunnel) with the same TTL and
teardown contract. Run it in the background for a live deployment. It never stores raw
credentials/flags in the record; put only non-secret references in the evidence. `cloudflared`
is needed only for `internet_lab` with `cloudflared_quick_tunnel` (the default provider).

## `build_bundle.py`

```bash
python3 scripts/build_bundle.py           # regenerate dist/vulnerable-website-factory.full.md
python3 scripts/build_bundle.py --check   # fail if bundle is stale
```

The single-file bundle is for harnesses that cannot load sibling files. It is generated from
`SKILL.md`, all references, templates, role cards and schemas; edit the canonical files and
regenerate.
