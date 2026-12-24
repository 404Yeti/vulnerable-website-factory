# Independent QA review summary — v1.0.0

This is a record of read-only reviews of the **skill package**, not of a live vulnerable
target. The kit ships no deployable app, so deployment, network isolation, oracle execution,
and the QA-subagent loop are validated only through instructions, schemas and fixtures.
Human security review is still required before using this process on a real lab platform.

## Reviewers

Two fresh-context AI reviewers examined the package independently and ran it read-only:

- **QA reviewer** — checked requirements coverage, model/harness portability, artifact
  contracts, QA gate sufficiency and package consistency.
- **Safety/scoring auditor** — probed trust boundaries, safety language, scoring integrity,
  validation loopholes and adversarial mutations.

Their findings were fixed by the builder, then re-checked by the same reviewers over multiple
rounds. Final verdicts on the shipped snapshot: **QA reviewer PASS**, **safety/scoring auditor
PASS**.

## Final checks recorded

- `python3 -m unittest discover -s tests -v` → 54/54 pass.
- `python3 scripts/build_bundle.py --check` → bundle up to date.
- Five-artifact fixture validation with `--publication` → all valid.
- Fixture scoring without adjudications → `PROVISIONAL`; `--final` refuses.
- Fixture scoring with `adjudications.sample.json` → `FINAL` with detection recall 1.0,
  exploitation 0.5, precision 0.5, chain-node recall 1.0.
- Adversarial probes: QA/version/build binding, rotated flags/run ids, template-overlap
  rejection, timezone errors, candidate/inconclusive adjudication, cross-challenge chain-node
  credit, per-decoy false positive dedupe and flag-hash leak scanning.

## Accepted residual risks (non-blocking)

- Reviewer/adjudicator independence and harness attestations cannot be proven by the JSON
  validator. The lead must verify `harness_attestation_ref` and the adjudicator's attestation
  in harness logs outside builder-writable storage. The docs state this explicitly.
- The validator treats a few adjudication applicability errors as fail-safe: the scorer
  rejects an inapplicable decision (for example `confirmed_detection` for an exploited
  finding) rather than the standalone validator doing so. A final score cannot be produced
  from such an input.
- No deployed vulnerable target is included, so no live end-to-end attack/solve was performed.
  The V2 source document is referenced by name and digest but is not redistributed.
- The security and quality of any generated challenge still depends on the reviewing
  humans/agents following the gates; tooling cannot prove that a design is fair.
