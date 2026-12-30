# v0.1.0-alpha

## New
- The scheduler generates real applications: compose, build, quality gate, register or quarantine.
- 353 distinct configurations, never repeated; configurable daily target (default off).
- A browser checker for generated non-banking applications.
- Service units for a persistent runner and its port forward.
- Real and mock records are labelled; a `production` command and console section.

## Changed
- The scheduler no longer creates mock workflows. It needs `runner` set.
- `deploy/validate.sh` starts one mock workflow by hand and leaves the schedule alone.

## Contents and pinning
One commit holds the factory (repository root), `orchestrator/` and `evaluation/`. The runner pins that
commit as both `verifier.commit` and `evaluation.commit`.

This is a reviewed snapshot. Internal working history, server-specific runbooks and recorded run evidence
are not published.

Also needed, not stored here: `python:3.12-slim`, `node:20-bookworm-slim`, and the tester image built in
`DEPLOY.md`.

## Verification
- Orchestrator tests pass with a stub Docker; tests that need Docker or unpublished history are skipped.
- Factory composition, generator, checker and package tests pass.
- Not yet run: the generation workflow on a real execution host. See `LIMITATIONS.md`.
