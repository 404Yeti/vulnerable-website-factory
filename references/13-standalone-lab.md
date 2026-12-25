# 13 — Standalone lab profile: one container, self-register, shared instance

Use this profile when the deliverable is **one runnable vulnerable web lab** that a person
runs on a laptop, or an operator drops onto a single cloud VM for a meetup or small class:
`docker build` + `docker run -e LAB_FLAG=…` is the whole story. It is the challenge lane
(references 01–05) with a fixed, small packaging contract. It does not replace the factory or
benchmark lanes; a lab built this way can later be scored like any other challenge.

The worked example is `examples/ledgerly-idor/`: a runnable Node/Express lab with both slot
variants, a dual oracle, a ground-truth manifest, a lab card and a runbook. Copy its shape.

## 1. When to use it

| Use the standalone lab profile when… | Use the full challenge/factory lane when… |
|---|---|
| One lab, one intended bug, one container | Chains, several challenges, or many variants |
| Humans (or one agent) share one running instance | Each solver gets its own isolated run |
| No scoring service; the flag appearing is the win | Findings are submitted and scored |
| The lab will be reused across sessions or events | Each run is a measured benchmark sample |

The hard rules from `SKILL.md` still apply: one declared slot, a runtime-injected flag, a
verified exploit **and** blocked control, independent QA, vault-only author material.

## 2. The lab card (fill first)

Every lab starts from `templates/lab-card.md`. Its **KEY DETAILS** block is the only part
that changes between labs; everything else is the standing contract in this file.

| Field | Meaning |
|---|---|
| `LAB_NAME` | Kebab-case image/folder name (`idor-invoices`) |
| `VULN_CLASS` / `CWE` / `SCENARIO` | One class, its CWE and the skill's scenario id (V##) |
| `DIFFICULTY` | easy / medium / hard / expert, with a one-line rationale |
| `COMPANY` | Fictional SaaS name and one-line pitch (the camouflage) |
| `SLOT_ID` | The single declared slot carrying the bug (`invoice.read_by_id`) |
| `INTENDED_SOLUTION` | One line, author-only |
| `FLAG_LOCATION` | Where the bootstrapped victim record holds the flag |
| `DECOY` | One secure look-alike surface a solver may suspect |
| `DISCLOSURE_REF` | Optional public report the shape is modelled on (no real target) |

The lab card, the author README and the oracle live in the **vault room**. They never ship
in the image or to players (`.dockerignore` them).

## 3. Container contract

- **One container, one process, one HTTP port** (`APP_PORT`, default 3000). No compose, no
  external database, no queue, no sidecar, no headless-browser bot.
- **Embedded state only.** SQLite (`:memory:` or a container-local file). A restart is a full
  reset; nothing survives teardown and no host volume is mounted.
- **Non-root, minimal image.** `USER` set to an unprivileged account, production dependencies
  only, no build-time secrets, no outbound network needed at runtime, a `HEALTHCHECK` on
  `/healthz`.
- **Variant by build arg, flag by run env.** `--build-arg LAB_VARIANT=vulnerable|secure`
  selects the slot variant and yields two distinct image digests for the manifest. The secure
  image is the oracle control; it is never handed to players. `LAB_FLAG` is read once at
  boot.
- **Self-contained assets.** Vendor client libraries (for example HTMX from npm) and serve
  them from the app's origin; no CDN. This keeps a strict CSP, works offline at a venue, and
  avoids third-party requests that reveal the lab.

## 4. Flags in a static-flag lab

The source spec's "static flag" means *one flag per running instance, no per-user flags and
no checker* — it does not relax the flag rules:

- Treat **each container launch as a run**. The operator mints a fresh value per session:
  `python3 -c "import secrets;print('FLAG{'+secrets.token_urlsafe(24)+'}')"`.
- The value must match `^FLAG\{[A-Za-z0-9_-]{24,}\}$`. Refuse to start on any other shape
  (this catches `flag{REPLACE_ME}` and copy-paste mistakes).
- If `LAB_FLAG` is unset, **mint a random flag** — never fall back to a guessable
  placeholder. Log only a SHA-256 prefix so the operator can confirm which flag is live.
- Write the flag only into the bootstrapped victim record. Never into the image, source,
  seed files, templates, logs, error pages, headers or a served asset. Delete it from
  `process.env` after bootstrap.
- `process.env` deletion does **not** scrub `/proc/1/environ` or `docker inspect`. For any lab
  whose class grants file read or command execution (LFI, path traversal, SSTI, RCE,
  deserialization), the environment is an unintended path: deliver the flag in a root-owned
  file that the entrypoint reads and removes before dropping privileges, or bind the flag to
  the victim record only and use a class where reading process state is out of reach. Record
  the choice in the shortcut review.
- The manifest stores only `flag_ref` and `flag_sha256` of the run's value. Rotating the flag
  for a new session changes the run, not the challenge certification.

## 5. Players, victims and the empty start

- **Self-registration only.** Each player creates an account and gets a fresh, empty tenant.
  No seed login is handed out, documented, or guessable.
- **Bootstrapped victim.** On boot, create the internal tenant/records the bug needs (for
  access-control classes: an object the player does not own). Victim accounts have **no
  usable credentials** — no password, or a random one discarded at boot.
- **Realistic neighbours.** Seed a few plausible victim records around the flag-bearing one
  so it is not an obvious outlier. Advance shared sequences past the victim so new players'
  ids sit nearby (e.g. victim `#1000`, players from `#1042`).
- **Roles.** The skill's "at least three roles" rule is satisfied by the domain model
  (player-owner, internal staff, and any in-tenant role the feature needs). Only roles a
  player can legitimately self-register into are reachable.

## 6. Shared-instance safety

One instance serves everyone, so one player must not be able to spoil it for the rest:

- **Exploits are read-only against the victim.** The intended path reveals the flag; it must
  not let a player modify, delete or hide the victim record. Mutating endpoints on the same
  objects stay correctly scoped (they make good decoys).
- **Bounded resources.** Cap tenants, records per tenant, field lengths, request rate on
  auth endpoints, and session-store size/TTL. An unbounded in-memory session store is a
  memory leak on a long meetup.
- **No cross-player leakage beyond the declared bug.** Players' own data is isolated except
  through the declared slot. If the bug class inherently exposes other players (an IDOR on
  shared ids does), say so in the lab card and keep player data synthetic.
- **Deterministic.** Same input, same result. No timing or race unless the race *is* the bug,
  and then it must still be reproducible.
- **Restart is the reset.** Document it; restart between groups.

## 7. Class fit for a no-bot, single-container lab

| Fits well | Needs care | Does not fit this profile |
|---|---|---|
| IDOR/BOLA, missing function-level auth, mass assignment, tenant confusion via token claims | SQL injection (must not also open other paths to the flag), SSTI/LFI (flag must not be in env or readable files), JWT weaknesses | Stored/reflected XSS needing a victim browser, CSRF needing a victim session, SSRF to external callbacks, anything needing email/OOB infra |
| Business logic (price, quantity, coupon, workflow state) | Race conditions (must be deterministic), file upload | Internet-exposed RCE, unsafe upload, broad file read or SSRF (see `11-deployment.md`) |

If a lab idea needs a victim bot, callback host or second browser, use the full challenge lane
instead.

## 8. Tightness: hunting unintended solutions

A lab is **tight** when the flag is reachable through the intended path and no other. The
oracle must probe, on the vulnerable build, at least:

- every pre-auth page, `/`, `/login`, `/register`, `/healthz`, the 404 page, static and vendor
  assets, `/robots.txt`, `/.env`, `/package.json`, source paths, and HTML comments;
- the flag in raw, inner-token, SHA-256, base64 and hex forms in bodies **and** headers;
- the intended route both as a full page and as its partial (e.g. with `HX-Request: true`);
- the decoy route and every mutating route on the victim object (must be 404/403);
- a second fresh player after the exploit (victim unchanged, instance still healthy);
- malformed ids and error paths (generic pages, no stack, no SQL text);
- the built image and the container logs (`docker save … | grep`, `docker logs … | grep`
  for a flag prefix — never print the flag itself).

Also run a SQL-injection and mass-assignment spot check on every input, and the
`presentation_quality` checks from `12-app-design-craft.md`. An independent QA reviewer
repeats this hunt without trusting the builder's list.

## 9. Laptop and cloud-VM exposure

| Setting | Skill mode | Required |
|---|---|---|
| Laptop, one person | `local_isolated` | Bind `127.0.0.1:PORT`; no public ingress |
| Laptop, classroom LAN | `local_isolated` (private network) | Bind the LAN interface only on a trusted network; restart between groups |
| Cloud VM for a meetup/class | `internet_lab` with `ip_allowlist` | Owner authorization, a public HTTPS endpoint (TLS proxy/tunnel), security group limited to attendee/venue egress IPs (never `0.0.0.0/0`), TTL, deployment record, teardown verified |

The cloud VM case is an `internet_lab` deployment: write `artifacts/deployment-record.json`
with `access_gate.type: ip_allowlist` and `provider: platform_https`, a TTL and owner, prove
reachability from an allowed IP and refusal from a non-allowed one, and terminate the instance
(not just the container) at the end. An IP allowlist does not replace HTTPS: terminate TLS
before the container, bind the app to loopback behind the proxy, and set the session cookie's
`Secure` flag. Only low-blast-radius classes may be exposed this way (`11-deployment.md` §1).

## 10. Definition of done, mapped to the skill's gates

| Lab acceptance item | Skill gate / artifact |
|---|---|
| `docker build` then `docker run -e LAB_FLAG=…` serves the app first try | `clean_deploy` |
| A new player can register and use every legitimate feature | `baseline_functional` |
| The secure build has no path to the flag | `baseline_security` + oracle `control: blocked` |
| Only the declared slot differs between builds | `unintended_diff_review` |
| Intended exploit reveals the flag, reproducibly | oracle `exploit_verified` |
| No unintended or pre-auth path; image and logs clean | `isolation_and_leak_scan` + `shortcut_review` |
| No seed credentials; empty start; non-root; no outbound network | `baseline_security` |
| UI is a coherent, professional product themed to `COMPANY` | `presentation_quality` |
| Fresh-context reviewer confirms all of the above | `qa_independent` |
| Author README, lab card and runbook complete (no `<placeholder>`) | `scripts/check_lab.py` |

Run `python3 scripts/check_lab.py <lab-dir>` for the static half (container contract, slot
layout, flag hygiene, vault/player separation, filled runbook), then the lab's oracle against
both builds for the dynamic half.

## 11. Reconciling the source lab spec with this skill

The single-container lab spec this profile came from is compatible with the skill except for
these points, which the skill overrides:

| Lab spec said | This skill requires | Why |
|---|---|---|
| Default `LAB_FLAG` to a visible placeholder like `flag{REPLACE_ME}` | Mint a random `FLAG{…}` when unset; refuse a malformed value | A guessable default is a pre-auth path to the flag |
| "Comment the vulnerability in code" for reviewers | Author notes go in the vault (lab card, README, slot manifest); shipped code carries no tell-tale comments | Source can be released (`whitebox`, `source_after_attempt`), and comments leak through stack traces and diffs |
| Introduce the bug directly in the endpoint | The bug lives in one declared slot with a secure twin, selected at build time | Enables the dual oracle and the unintended-diff review |
| No scoring, so the flag appearing is enough | Still record a manifest with `flag_sha256`, oracle and control evidence | A lab must be verified, not merely built, and may be benchmarked later |
| Tailwind via CDN; function over polish | Self-hosted assets and the bundled design kit | CDN breaks CSP and offline venues, and a toy UI signals "CTF" (`12-app-design-craft.md`) |
| IP allowlist is "the lab's only access control" | Same, recorded as an `internet_lab` deployment with TTL and teardown | Public exposure is a gate in this skill |
| No seed credentials, so "fewer roles" | Roles still exist in the domain model; only self-registrable ones are reachable | Realism and natural authorization boundaries |
