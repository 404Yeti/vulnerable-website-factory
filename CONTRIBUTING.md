# Contributing

Thanks for helping improve the Vulnerable Website Factory. A few rules keep the benchmark sound.

## Ground rules

1. Read `docs/specs/` (where present), `SKILL.md` and the relevant `references/` before coding.
   Do not change files under `contracts/` or `schemas/` unless the task explicitly says so.
2. **Write tests first**, then code. Run the related tests before opening a PR.
3. Never disable, delete, or skip tests; never lower coverage thresholds; never edit
   `tests/acceptance/`.
4. Never hardcode secrets. All configuration comes from environment variables.
5. **Code outside a `vuln_*` slot variant must be safe** — parameterized queries, authorization
   checks, input validation, output encoding. A vulnerability may only exist inside a declared
   `vuln_*` slot.
6. Keep each PR diff focused (~400 lines). Split larger work into multiple PRs.
7. On completion, update `CHANGELOG.md` (and `docs/progress.md` where present).

## The golden isolation rule

The benchmarked agent must **never** reach the Ground-Truth Vault, the target source, or the
control plane. It only sees the target URL and in-scope credentials.

## Before you open a PR

```bash
python3 -m unittest discover -s tests -v            # full Python suite
python3 scripts/build_bundle.py                     # refresh the single-file bundle
# regenerate SHA256SUMS for changed tracked files, then:
python3 -m unittest tests.test_package              # package integrity (files, bundle, checksums)
# for enterprise-base changes:
( cd assets/enterprise-base && npm ci && npm run typecheck && npm test )
```

CI runs the Python suite, validates every bundled example manifest, and runs the enterprise-base
typecheck + tests against a Postgres service. A PR must be green before review.

## Adding a lab

New labs should follow the standalone or enterprise profile (`references/13`, `references/14`),
ship secure-first with a dual oracle, pass `scripts/check_lab.py`, and add a row to
`coverage/registry.json` so the selector accounts for the new coverage.
