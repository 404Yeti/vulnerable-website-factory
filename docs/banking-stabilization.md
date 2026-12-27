# Banking stabilization comparison

This slice keeps the banking chassis and the existing challenge contract. It adds a mandatory
Playwright gate, local report charts, and three banking products generated from that chassis.
Other design families were not started.

Review containers from this run, left up for inspection:

- Northgate: http://127.0.0.1:3020
- Harbourline: http://127.0.0.1:3021
- Marrow Commercial: http://127.0.0.1:3022

## What differs

| | Northgate | Harbourline | Marrow Commercial |
|---|---|---|---|
| Layout | Left rail | Top navigation | Dark masthead |
| Type | Institutional serif headings | Grotesk sans | Ledger figures in monospace |
| Density | Compact | Comfortable | Dense |
| Personality | Reserved teal | Open green | Formal brown and ink |
| Home | `/overview` | `/payments` | `/facilities` |
| Report | Account balances | Settled payments by supplier | Facility utilisation |
| Extra workflow | Treasury overview | Payment receipts | Facility drawdown |

All three still expose `GET /dashboard` and `GET /statements/:id`. The flag remains only in
statement 1000 of the internal organisation, injected at runtime.

## Functional results

Each lab was finished with the V04 slot, then checked with `check_lab.py`, `verify_lab.py`
and `check_fidelity.py`.

| Check | Northgate | Harbourline | Marrow |
|---|---|---|---|
| Static gate | pass | pass | pass |
| Vulnerable oracle | pass, 21 checks | pass, 21 checks | pass, 21 checks |
| Secure oracle | pass, reserved statement hidden | pass | pass |
| Container logs flag-free | yes | yes | yes |
| Playwright fidelity | pass | pass | pass |
| Report chart from workspace data | account balances | settled supplier payments | facility drawn balances |
| Second workspace isolation | new payee not visible | same | same |
| Anonymous statement 1000 | redirects to login | same | same |

Playwright walks sign-in, the variant pages, search, filter, pagination, payee creation,
transfer settlement, settings, the report chart, and desktop plus mobile screenshots.
Harbourline also opens a receipt. Marrow also draws down a facility.

## Generation timings

Measured on this machine with Docker layer cache present unless noted. No coding-agent CLI
was installed, and `FACTORY_AGENT_CMD` was unset, so the agent stage was not executed. The
V04 finish used by the dual-oracle tests was timed separately as a scripted stand-in. Those
fractions of a second are not model latency.

Northgate, full path through local deploy:

| Stage | Warm cache | Cold chassis image, layer cache kept |
|---|---:|---:|
| Chassis ensure | 0.06s | 5.78s |
| Generate | 0.00s | 0.00s |
| Agent CLI | unavailable | unavailable |
| Scripted V04 finish | 0.00s | 0.00s |
| `check_lab.py` | 0.04s | 0.04s |
| `verify_lab.py` | 9.12s | 12.21s |
| Playwright fidelity | 27.87s | 28.04s |
| Local deploy | 5.68s | 5.76s |
| Total recorded | 42.77s | 51.83s |

A chassis rebuild with `docker build --no-cache` took 63.26s. That figure is the chassis
image only. It is the cold-cache cost before generate, gates and deploy.

The earlier user-observed agent build was about two minutes. This run cannot confirm that
number, because the agent CLI was not available here. The deterministic path after the lab
exists is dominated by Playwright, at about 28 seconds, plus the dual oracle and deploy.

## Remaining limitations

- The three products share one banking schema and one set of core pages. Diversity is in
  layout, navigation, type, density, home workflow and report series, not in three separate
  codebases.
- Chart labels use a short SVG caption. The table beside the chart keeps the full name and
  the same value.
- Mobile tables still rely on a compact column set. Wide account tables scroll inside the
  table on a narrow screen.
- Playwright is now required for a banking `build_challenge.py` verify. A machine without
  Playwright or Chromium fails closed.
- CI installs Playwright for the chassis job. The package-test jobs still run unit tests only.
- No model-backed timing was recorded.

## Architectural recommendations

- Keep challenge difficulty, the slot contract and the runtime flag outside the application
  spec. Variants should change product structure, not the oracle routes.
- Add the next design family only after this banking gate is the default for banking builds.
  Each family needs its own home workflow, not only a stylesheet.
- Render charts on the server from the same queries as the report table. Do not add a chart
  script or inline styles while the chassis CSP stays `script-src 'self'; style-src 'self'`.
- Keep Playwright inside `build_challenge.py` verify, after the dual oracle, so a failed
  functional check cannot deploy.
- Record agent time only when a real agent command runs. A scripted slot finish is useful for
  regression timing and should stay labelled as such.
- The next performance work is the Playwright gate and the duplicate image builds in verify,
  fidelity and deploy. The chassis image itself is already a small part of a warm build.
