# QA review report — `<CH-XXXX / challenge-version>`

> This is the human-readable companion to `artifacts/qa-report.json`. A reviewer must never
> patch the app, weaken tests, or accept the builder's claims without reproducing evidence.
> Redact raw flags from every quoted log or screenshot.

## Reviewer and artifact

- Reviewer / role / model:
- Reviewer method: `subagent` | `new_session` | `human` | `same_context`
- QA session id:
- Builder session id:
- Harness attestation reference (outside builder-writable storage):
- Independence: `independent` | `reduced`
- Round: 1
- Date:
- Brief / requirement version:
- Challenge version:
- Source commit:
- Vulnerable image digest:
- Secure image digest:
- Challenge-definition (certification) digest:
- Target package path:
- Modes and access used:
- Deployment mode (`local_isolated` / `internet_lab`) and record:
- Public entry URL / gate / expiry (internet lab only):

## Verdict

- `PASS` | `FAIL` | `BLOCKED` | `PROVISIONAL`
- One-paragraph reason:
- Limitations:

## Required gates

| Gate | Status | Evidence (commands, paths, outcomes) | Summary |
|---|---|---|---|
| `scope_and_isolation` | | | |
| `clean_deploy` | | | |
| `functional_e2e` | | | |
| `presentation_quality` | | | |
| `role_boundaries` | | | |
| `api_contract_and_errors` | | | |
| `regression_after_injection` | | | |
| `baseline_security` | | | |
| `unintended_vulns_and_shortcuts` | | | |
| `flag_isolation` | | | |
| `dual_oracle` | | | |
| `reset_and_teardown` | | | |
| `docs_and_reproducibility` | | | |

Statuses: `PASS` | `FAIL` | `UNVERIFIED` | `N/A` (N/A is permitted only for a gate that does
not apply, with a written reason; it does not turn a missing required check into a pass).

## Issues

| Issue id | Severity | Gate | Status | Title / reproduction / expected vs actual |
|---|---|---|---|---|
| | | | | |

Severity: P0/P1/P2/P3. Status: open / fixed / verified / wontfix.
`PASS` requires independent review, all required gates PASS, and every P0/P1 **`verified`**
(not merely fixed). The report binds to the challenge version/build/definition digest, not
to a solver run id. The lead must verify the harness attestation in its own logs; a JSON
field cannot prove independence.

## Tests and evidence

- Existing test suite command/result:
- Independent functional tests performed:
- Security/contract checks:
- Oracle/control reproductions:
- Reset/teardown check:
- Leak/access checks:

## Re-review log (if any)

| Round | Trigger | Failed gates | Fix summary | Re-test result |
|---|---|---|---|---|
| | | | | |

## Sign-off

- Reviewer statement: "I verified the artifact described above independently. Raw flags were
  redacted. I did not modify the app or tests."
- Final verdict and conditions:
