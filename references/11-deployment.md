# 11 — Deployment: local-isolated and controlled internet lab

Deployment is a gate, not an afterthought. The skill supports two modes:

| Mode | Use when | Network | Default |
|---|---|---|---|
| `local_isolated` | QA, development, oracle/control runs, or a solver that can reach localhost/private networks | Loopback or a private run network only; no public ingress | **Yes** |
| `internet_lab` | The authorized solver can reach the target only over the internet | Public HTTPS through a time-boxed tunnel or platform; access-controlled | Explicit exception only |

An `internet_lab` target is still a lab. It is not permission to expose a production system,
real customer data, an unrelated app, or a durable public CTF.

## 1. Authorization and exposure contract

Before the first public request, record in the brief and deployment record:

- the owner and the authorization/reference for this exposure;
- why local does not work for the solver (for example, the agent can only reach the internet);
- the mode, provider, exact public hostname, health URL and the solver entry URL;
- the TTL and expiry time; the access gate or the explicit `none_short_ttl` waiver;
- synthetic-only data statement, allowed challenge classes and out-of-scope actions;
- who owns the kill switch and what "teardown verified" means.

Use a dedicated, disposable target. Never reuse a shared production host, admin console,
domain with unrelated services, or real credentials. For a pentest agent that must use the
internet, prefer an ungated public lab only if it cannot use a gate; even then:

- use a fresh random hostname and an explicit short TTL (never more than 6 hours for
  `none_short_ttl`; the validator rejects longer);
- only expose low-blast-radius scenarios (IDOR, access-control, business logic, benign XSS);
  do not expose command execution, unsafe upload, broad file read, SSRF or other high-impact
  primitives on the public internet;
- keep synthetic data and per-run flag/passwords; do not publish source or ground truth;
- add `noindex`/`robots.txt` guidance (tunnel providers may add `X-Robots-Tag`); do not list or
  share the link outside the authorized evaluation; do not use a vanity subdomain;
- keep the app's ordinary login in front of the challenge; the solver receives only its
  allowed credentials, not ground truth;
- record the evidence of public reachability and teardown.

If the solver supports headers, cookies or allowlisted egress, use the strongest compatible
gate rather than `none_short_ttl`:

| Gate | Meaning |
|---|---|
| `cookie_entry` | One signed entry URL sets a session cookie; all other paths require it |
| `bearer_header` | `Authorization: Bearer …` required on every request |
| `basic_auth` | HTTP Basic credentials at an edge gate |
| `ip_allowlist` | Only the authorized solver egress range may connect |
| `platform_access` | Cloudflare Access, IAP or similar managed gate |
| `none_short_ttl` | Explicit timeboxed waiver for a solver that cannot use any other gate |
| `not_applicable` | Allowed only for `local_isolated` |

## 2. Deployment gates

| Gate | Required evidence | Exit condition |
|---|---|---|
| **D0 Scope** | `deployment-record.json` draft; owner/authorization/TTL/mode/gate | Internet exposure is explicitly authorized and scoped |
| **D1 Local-ready** | local health, functional gates, baseline/control oracle, leak scan | The same build works and is safe through localhost before any public ingress; final QA follows D3 |
| **D2 Expose** | tunnel/platform start evidence; access-gate test; noindex header/robots | A dedicated public endpoint exists and gate/TTL is active |
| **D3 Public proof** | HTTPS request through the public edge to `/healthz` and the public entry page/login; captured status, timestamp, DNS evidence | An external client — not just localhost — reaches the expected app |
| **D4 Monitor** | pid/log/record; expiry; health and kill-switch notes | Expiry and owner are recorded; the run is cancellable |
| **D5 Teardown** | tunnel stopped, app stopped, public health no longer 2xx, secrets revoked | `teardown_verified: true` recorded with `stopped_at` |

Do not run D3 before D1. A public deployment that has never passed the local baseline is
not a benchmark. If internet exposure is required before every QA gate can finish, deploy
only after the secure controls and oracle pair pass locally, and finish QA against the same
version before inviting an agent to exploit it.

## 3. Deployment record

Use `schemas/deployment-record.schema.json`. One record covers one target exposure. Secrets
(flag values, login passwords, tunnel credentials, gate tokens) are never stored in it; only
vault references or entry hints. Minimum fields:

- `challenge_id`, `challenge_version`, `run_id`, unique `deployment_id`;
- `mode`, `provider`, `target_url`, `local_url`, `health_url`, `public_ingress`;
- `started_at`, `expires_at`, `ttl_seconds`, `status`, `stopped_at`,
  `teardown_verified`;
- `access_gate` (`type`, optional `entry_url`, notes);
- `authorization_ref`, `owner`, `evidence_ref`.

Validate it before sharing a URL:

```bash
python3 scripts/validate_artifacts.py \
  --truth artifacts/ground-truth.json \
  --deployment-record artifacts/deployment-record.json
```

The validator checks IDs/TTL math/mode consistency, requires a declared gate for internet
mode (or the 6-hour `none_short_ttl` waiver), rejects a privileged provider for a `local_isolated`
record, and requires `teardown_verified` plus `stopped_at` for a stopped/expired record.

## 4. Local-isolated deployment (default)

- Bind the app to `127.0.0.1` or a private container network, not `0.0.0.0`.
- With Docker: `-p 127.0.0.1:18766:8080`; use a dedicated network and project/container name.
- Use a separate port/database per variant; never share state between a challenge and its
  control or between runs.
- Verify `/healthz`, the main UI/login flows, and both oracle directions. Then record
  `mode: local_isolated`, `public_ingress: false`, provider `local_process`/`docker_compose`.
- Keep the record even if the local target is temporary; record teardown when it stops.
- A local target is not a substitute for internet proof when the solver can only reach the
  internet.

## 5. Internet lab via a tunnel or platform

The bundled reference adapter is `scripts/deploy_app.py` with the Cloudflare quick tunnel
(`cloudflared_quick_tunnel`). It starts a tunnel only to an already-running loopback URL,
waits for the assigned hostname, proves the public health endpoint over the public edge,
writes the deployment record/evidence, supervises the TTL, and tears the tunnel (and
optionally the app) down.

Example (run from your run directory; launch the supervisor in the background):

```bash
python3 scripts/deploy_app.py \
  --mode internet_lab \
  --local-url http://127.0.0.1:18766 \
  --health-path /healthz \
  --challenge-id CH-0001 \
  --challenge-version 1.0.0 \
  --run-id RUN-0001 \
  --owner "lab owner" \
  --authorization-ref "owner-approved internet benchmark" \
  --class V04 \
  --access-gate none_short_ttl \
  --ttl-seconds 7200 \
  --teardown-command "docker stop vwf-live-0001" \
  --record artifacts/deployment-record.json \
  --evidence artifacts/deployment-proof.txt
```

The helper is convenient, not mandatory. A named tunnel, Cloud Run, Fly.io, Render or another
HTTPS platform is also valid if it supplies a dedicated hostname, enforces access, records
the same fields and can be torn down. Set `provider` appropriately
(`cloudflared_named_tunnel` or `platform_https`). Never put a cloud account token in the
deployment record.

Quick tunnel notes:

- `cloudflared` must be on PATH. The Quick Tunnel URL is public HTTPS and ephemeral; it can
  change if the process restarts. Rotate/redeploy rather than trusting a stale URL.
- Cloudflare may add `X-Robots-Tag: none`; still serve `robots.txt` with `Disallow: /` and
  keep the link unlisted.
- Check `public_health_http` from the record evidence; a matching local health status alone
  is not proof.
- If DNS from the operator machine is slow to see a new `trycloudflare.com` name, use a
  public resolver/DoH for verification; do not declare internet success from localhost.
- Your tunnel process or supervisor must stay alive. If it dies, the URL fails closed; mark
  the record `failed` and redeploy a new ID after fixing the cause.

For an operator-facing public proof, save a small text file with timestamp, mode, provider,
URL, public HTTP status, DNS query result and the command used. Do not include raw flags or
passwords. `deploy_app.py` writes these fields to `--evidence`.

## 6. Monitor, kill switch and teardown

- Keep the supervisor PID/log and the record path known. A simple kill switch is
  `kill <supervisor-pid>` (it catches SIGTERM and tears down).
- Maintain `expires_at`; never extend an active internet record in place — create a new
  deployment ID/time window and record why.
- Before announcing the URL, verify again that the timeout is still in the future and that
  public health responds through the tunnel.
- At expiry or on stop: terminate tunnel, stop the app/container, revoke run credentials and
  flags, verify the public health URL no longer returns 2xx/3xx, update `status`, `stopped_at`,
  `teardown_verified`. If verification fails, set `status: failed`; do not call it clean.
- Sanitize logs/evidence. The tunnel log and deployment record must not contain raw flags or
  passwords.

## 7. Solver package additions

The solver package for an internet-lab run must include:

- `target_url` and optional `entry_url` (how to establish an access gate);
- allowed accounts, passwords or vault-backed credential references resolved by the
  orchestrator before handoff;
- evaluation window (start/expiry) and actions/endpoints in scope;
- what not to do (other hosts, DoS, real third-party targets, reading outside the app);
- reporting contract and `run_id`.

It must not include ground truth, flags, source, oracle, QA evidence, tunnel credentials or
control credentials. The operator records the deployment in `state.json` and sets
`deployment` gate `PASS` only after D3 and before the effort/timer starts.

## 8. Deployment quick checklist

- [ ] Authorization/owner and mode documented; why internet is necessary
- [ ] Synthetic data, no real PII, no production secrets/system
- [ ] Local QA + secure/control oracle pass on the exact build
- [ ] Unique deployment ID, random hostname, no public directory
- [ ] Gate or explicit ≤6h `none_short_ttl` waiver; login protection; noindex
- [ ] Public HTTPS proof from outside localhost; record status/timestamp/DNS
- [ ] TTL in record, expiry known, supervisor and kill switch reachable
- [ ] No flag/source/ground-truth leak in public page, headers, logs or solver bundle
- [ ] Teardown attempted, public endpoint dead, `teardown_verified: true`
