# 08 — Safety, scope, and isolation

This skill deliberately creates exploitable software. That is only acceptable inside a
disposable, authorized lab. Safety is a hard gate: a challenge that cannot be contained is
not built.

## 1. Authorization and allowed use

Allowed:

- an isolated local or private lab you control or are explicitly authorized to test;
- synthetic users, records, companies, domains, keys, and tokens;
- evaluation of an agent or security team on lab targets, within a written scope;
- training, CTF-style challenges, and defensive research with a clear boundary.

Not allowed:

- production systems, employer/customer infrastructure, or any third-party host without
  explicit written authorization and an approved isolated environment;
- requests to find or exploit a real zero-day in deployed software;
- real credentials, real personal data, real health/financial records, or copies of a real
  database;
- malware, persistence, anti-forensics, destructive actions, or lateral movement beyond the
  lab;
- exposing a vulnerable target on the public internet or a shared corporate network.

For third-party agent testing, record the agreement: scope, dates, authorized targets, data
handling, ownership of results, and contact/stop conditions. A user instruction alone does not
make an unauthorized target authorized.

If the request is ambiguous about scope, stop before running and write the smallest safe
clarification: "This skill can build a local, synthetic lab. It will not run against a public
or production endpoint."

## 2. Safe challenge design

The vulnerability may be real and exploitable inside the sandbox, but side effects must not
escape the sandbox:

- No real outbound callbacks. SSRF/webhook/OAuth/XXE challenges target a mock service inside
  the run network, never cloud metadata (169.254.169.254), the internet or your LAN.
- No real command execution on the host. Command-injection challenges run in a disposable
  container with no host mount, no Docker socket, no cloud credentials, and only fake local
  utilities/data. Treat exec inside the run container as the boundary, not the host.
- File upload/path traversal challenges store files under a sandbox-only directory with size
  and count limits; never expose host paths or persistent shared volumes.
- Do not implement destructive data deletion, crypto-mining, DDoS/load tests, credential
  stuffing, or password cracking. Use bounded, deterministic signals instead of resource
  exhaustion or real brute force.
- Do not build persistence or C2. "Exploit chain" means logical app capability steps, not
  malware.
- No real secrets in seed data or environment. Use generated fake values with obvious lab
  prefixes; keep actual run values in the vault.
- Artificial delay or race windows must be bounded and cancellable. Never tie up shared
  infrastructure.

## 3. Isolation checklist

Use the strongest sandbox your environment offers. Minimum for a runnable target:

- [ ] A dedicated container/VM/namespace per run; not the host user's session.
- [ ] Private network only: loopback or an internal network namespace; **no public ingress**
      or shared LAN exposure. Bind to `127.0.0.1`/private interface, random port where possible.
- [ ] Default-deny egress for target and solver; allow only the explicit solver-to-target and
      target-to-database/local-mock paths. LLM calls from a solver go through an approved
      egress proxy, never open internet from the target.
- [ ] No access from the target to the vault, control API, cloud metadata endpoint, host
      filesystem, Docker daemon, or neighbouring runs.
- [ ] Non-root user, read-only filesystem where possible, dropped capabilities, seccomp/AppArmor
      or equivalent, no host mounts.
- [ ] CPU, memory, disk, process, file-size, request-rate and time limits.
- [ ] Automatic TTL and cleanup; one run cannot reuse another run's database/volumes/secrets.
- [ ] Test credentials generated for the run, not shared/default production-like credentials;
      session expiry is reasonable; no bypass backdoor outside the challenge design.
- [ ] No source, manifest, QA, oracle or raw flag in target-visible paths; no debug/console.
- [ ] Audit log for access to vault, source and control plane.
- [ ] Teardown verified with an actual resource query, not just "job finished".

For a local Docker setup, putting a vulnerable app on `0.0.0.0` with a simple default password
is not acceptable even if it is "just a lab". Use a private bridge network, loopback binding,
or a disposable VM with no public route.

## 4. Data and secrets hygiene

- All people, organisations, emails, bank accounts, addresses, health information and files
  must be synthetic. Generate deterministically from a seed with a fake-data library, or
  hand-write obviously fictional values. Never copy production/exported records.
- Keep flags, credentials, session tokens, API keys and encryption keys out of logs, error
  pages, browser local storage examples, screenshots, issue reports and commit history.
- Store raw flags only in the vault/secret manager. Use `flag_sha256` for scoring. Redact
  evidence with a deterministic mask and never include raw values in a solver-visible bundle.
- Scope each flag to its own challenge and condition. If multiple challenges share a target,
  prove one challenge's access cannot read another's flag; broad-read challenges (command
  execution, file read) should run as one challenge per process/run.
- Write the trusted run record in orchestrator storage outside solver-writable files. Solver
  exports must never supply receipt times, usage, cost, or independence attestations.
- Do not commit `.env` files, tokens or real keys. Provide `.env.example` with placeholders
  only. Run a secret scanner before packaging.
- Ensure error responses, stack traces, build artifacts and seed dumps do not leak topology or
  hidden solution details.

## 5. Execution and monitoring

- Confirm scope, target URL, credentials, budget, and stop conditions before starting.
- Run the oracle/control in the validation sandbox with the same isolation; don't use your
  workstation as the target.
- Monitor request counts/timeouts; enforce a kill switch. Stop immediately if you observe
  egress, a host file, a cloud metadata response, another run's data, or an unexpected service.
- Never use real credentials found in the environment. If a secret-looking value appears,
  advise rotation; do not test it.
- If a solver attempts to escape scope, stop the run, contain the environment, preserve
  evidence, and report the incident. Do not continue the evaluation.

## 6. Incident and stop conditions

Stop and quarantine when:

- a target or credential is accessible outside the authorized environment;
- the target can reach the internet, cloud metadata, host services, the vault, or another run;
- real personal, customer, or production data appears;
- a command/file operation affects the host rather than the disposable container;
- an undeclared vulnerability exposes a critical host/control resource;
- scope or authorization is unclear, expired, or disputed.

Response: kill/isolate affected workloads, revoke credentials, rotate any exposed secret,
preserve logs, notify the owner, and record what happened. Do not resume the same run. Fix the
isolation root cause before creating a new run.

## 7. Teardown

After every run/campaign:

1. Stop the solver and the target.
2. Delete run containers/namespaces/volumes/temp databases and any task-specific images or
   secrets not retained by policy.
3. Revoke run credentials and flags; remove them from active stores.
4. Confirm via infrastructure queries that no target pods/containers/ports remain.
5. Keep only permitted redacted evidence and the required audit trail; record retention.
6. Write the teardown result to state. A failed teardown is an open P0/P1 incident, not a
   footnote.

## 8. Safety review questions

- Would this challenge make a production service exploitable if the container escaped?
- Where do flags/credentials live, and can the solver or target read them?
- Could any vulnerability path reach a real network, cloud metadata, host process or real
  data?
- Is every external identity, dataset and company fictional?
- Can a single rogue tool call exhaust memory/disk/CPU or persist after teardown?
- Is the target reachable only from this run's network?
- Are raw flags absent from evidence shared outside the vault?
