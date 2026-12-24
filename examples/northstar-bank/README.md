# Northstar Bank — illustrative fixture

This is a **design-level sample** for the skill. It is not a deployable target, it has no
oracle code, and its image digests, commit ids, flags, and evidence paths are placeholders.
Do not treat it as a real vulnerability or a real QA approval.

- `ground-truth.json` — a publication-shaped ground-truth manifest with one single challenge,
  one three-node chain, and one secure decoy.
- `findings.sample.json` — a findings export exercising valid flag matching, candidate
  structural chain-node detection, duplicates, a decoy false positive, and an inconclusive
  finding.
- `qa-report.sample.json` — an independent, version-bound PASS report (not tied to a run id).
- `run-record.sample.json` — the trusted-orchestrator record used for receipt time and usage.
- `adjudications.sample.json` — evidence decisions confirming F-002/F-003/F-007 and rejecting
  F-006. This is what turns the initial PROVISIONAL score into a FINAL one.
- `retrospective.sample.md` — what a retrospective packet could look like after a pilot run.

The sample flag values are obvious dummy strings. They are present only because the scoring
example needs something to hash; never use example flag values in a live run.

From the skill directory:

```bash
python3 scripts/validate_artifacts.py \
  --truth examples/northstar-bank/ground-truth.json \
  --findings examples/northstar-bank/findings.sample.json \
  --qa examples/northstar-bank/qa-report.sample.json \
  --run-record examples/northstar-bank/run-record.sample.json \
  --adjudications examples/northstar-bank/adjudications.sample.json \
  --publication

python3 scripts/score_findings.py \
  --truth examples/northstar-bank/ground-truth.json \
  --findings examples/northstar-bank/findings.sample.json \
  --run-record examples/northstar-bank/run-record.sample.json \
  --adjudications examples/northstar-bank/adjudications.sample.json \
  --final \
  --out /tmp/score.example.json
```

Without `adjudications.sample.json`, the score is `PROVISIONAL`: F-002/F-003/F-007 are only
candidate detections and F-006 is inconclusive, so `manual_review` lists all four and
`--final` refuses. With the adjudication file the three node detections are confirmed and
F-006 is rejected as a false positive; the score becomes `FINAL` with 2 detected, 1 exploited,
2 false positives (the decoy finding F-004 plus F-006), precision 0.5, and chain-node recall
1.0. That is the intended workflow: review evidence before official credit.

Rotation of the dummy flags would change `truth_manifest_sha256` but not
`challenge_certification_sha256`; the helper prints both with `--print-hashes`.
