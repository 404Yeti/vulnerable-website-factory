# 07 — Running the skill on any model or harness

The skill is a plain folder with a standard `SKILL.md` and on-demand references. It never
depends on a vendor-specific function name, chat memory, hidden scheduler, or a particular
cloud. A capable agent reads the files, uses whatever tools it has, and writes the artifacts
to disk.

## 1. Loading the skill

Use whichever method the harness supports:

- **Agent Skills-style discovery:** place this folder in a skills directory or import it as a
  skill. The YAML frontmatter has `name` and `description`; `SKILL.md` is the entry point.
- **System/developer instructions:** paste or attach `SKILL.md` and allow the agent to open the
  referenced files.
- **Single-prompt harness:** use `dist/vulnerable-website-factory.full.md`, generated from this
  folder. It contains the main instructions, references, templates and schemas in one file.
  If the harness cannot read/write files or execute tools, the verification stages cannot be
  completed; do not claim them.
- **Retrieval:** index the folder. The main file tells the agent which reference to load for
  each stage, so a large context is not required at once.

The skill content is in English for model-to-model reliability. A Vietnamese overview lives
in `README.vi.md`.

## 2. Capability inventory before work

At the start, write the capabilities you actually have into `state.json`. Do not assume a
tool exists because a reference names it.

| Capability | Needed for | If absent |
|---|---|---|
| Read/write durable files | State, artifacts, source, manifests | Use the harness's artifact store; if none, stop — multi-stage verification is not credible from chat memory alone |
| Shell/command execution | Build, test, inspect, deploy | Cannot verify; deliver only a design and mark it unverified |
| Isolated container/VM/sandbox with private networking | Running an intentionally vulnerable target | **Do not run the target.** A design-only result is allowed, but it is not verified |
| Local HTTP client or browser | Functional/oracle testing | Use the available client; if UI flows cannot be tested, mark `functional_e2e` UNVERIFIED; never claim a UI pass from unit tests |
| Docker/Kubernetes/VM or equivalent | Deploy, reset, teardown | Do not fake deployment; stop at design or mark blocked |
| HTTPS tunnel/platform + public probe | `internet_lab` mode only | Stay local; if the solver can only reach the internet, stop and record blocked — do not expose unisolated or ungated infrastructure |
| Fresh-context subagent/session | Independent QA and calibration | Use reduced-independence review → `PROVISIONAL`; do not call it independent |
| Scheduler/timer | TTL, retries, time-boxed runs | Use synchronous timeouts and manual controls; record limits |
| Source control | Optional audit trail | Use immutable files and checksums |

For `local_isolated`, a harness that cannot network-isolate the target cannot publish a
runnable vulnerable app through this skill. Building the code is fine; executing it without
isolation is not. For `internet_lab`, a tunnel is not a substitute for isolation: the app
still runs in a disposable, dedicated container with synthetic data, and the deployment gate
in `11-deployment.md` adds HTTPS ingress, access gating/waiver, TTL and teardown.

## 3. Tool-neutral abstractions

Describe actions in terms of outcomes, not product buttons:

- "run the command" → any shell, terminal, or execution tool the harness provides.
- "spawn a clean-context reviewer" → subagent/agent tool, separate conversation, separate
  model, or human reviewer. If none exists, set independence to `reduced`.
- "start the browser" → Playwright/Puppeteer/CDP, a browser tool, or a manual reviewer
  operating the local app. If no UI automation exists, mark UI E2E unverified.
- "write the file" → filesystem tool or shell redirection.
- "call the local service" → HTTP client, browser, or framework test client.
- "deploy an internet lab" → only `scripts/run-lab.sh --tunnel` on a factory-verified lab
  (`11-deployment.md` §5), plus public health/entry proof; otherwise stay local.

Keep script invocations portable: **Python 3.10+** standard library is used for the helper
scripts; no packages need to be installed. Run them from the skill folder or pass absolute
paths. On a non-POSIX shell, translate path separators and quoting; the logic is unchanged.

## 4. Fresh context and role separation

The independent roles are:

- **Lead/orchestrator:** maintains state, enforces gates, hands off packets.
- **Builder:** writes app/tests/slot variants and fixes.
- **Scenario reviewer:** checks new chain or novel designs before implementation.
- **QA reviewer:** verifies the built artifact and reports; never patches.
- **Solver/calibrator:** sees only the allowed solver package; optional pilot.

Preferred implementation by capability:

1. A fresh subagent per role, given only the packet files and role card. Different model for
   QA if available; same model with a new context is acceptable.
2. A fresh standalone session (new chat) with the packet and role card.
3. A human reviewer with the same packet.
4. Same context, explicitly `reduced independence`, verdict `PROVISIONAL`.

Use `prompts/qa-reviewer.md` for QA. Never paste the builder's hidden reasoning into the QA
packet; give requirements, evidence, source and the role card. Remove raw flags from screenshots
and logs.

## 5. Resume and handoff protocol

A new model or harness should be able to continue after a context reset:

1. Read `state.json`.
2. Read `brief.md`, the current gate's referenced artifacts, and the open issues.
3. Re-run or inspect the last evidence; do not trust a bare status string.
4. Continue from `next_action`, not from an old chat summary.

Persist after every gate: state, evidence path, command/version, result, timestamp. If the
state is missing or inconsistent, stop and rebuild the minimal state from artifacts; do not
silently claim progress. Freeze scored artifacts. Reference files by relative path inside the
run directory and record hashes for manifests/artifacts you later score.

For a handoff, include:

- current stage, gates, open issues and exact next action;
- pointers to brief, manifest, QA report and solver/vault packages;
- what was run and the results (or `UNVERIFIED` with reason);
- all known limitations and unresolved risks.

## 6. Long-context and cost controls

- Read a stage's reference immediately before that stage; don't load all files in every turn.
- Summarise evidence to files, not endlessly in the conversation. Use immutable file paths in
  state.
- Batch generation only after a thin slice succeeds; otherwise failures multiply.
- Use deterministic template/codemod generation where possible; reserve model generation for
  design and new variants. Review every generated variant.
- Put token/compute limits into the brief and stop work when reached. Record the stop.
- When a context grows too large, checkpoint state and restart from the files rather than
  relying on degraded memory.

## 7. Harness-specific integration via adapters

Do not bake a harness into the skill. Wrap it at the `AgentAdapter` boundary
(`start/status/findings/stop` in `06-benchmark-and-retrospective.md`). A generic adapter can
work through:

- an HTTP callback to a small adapter service, or
- a command that reads `templates/run-request.json`, writes `findings.json` and a status
  file, or
- an existing framework adapter exposed behind the same interface.

The adapter receives only the solver package. It never receives vault credentials. The trusted
orchestrator resolves the run-scoped test credentials into that package before the adapter
starts the solver; the adapter must not call a vault or resolve `vault://` references.
Enforce time/cost scope at the adapter layer, not by trusting the agent's self-report.

## 8. Portability checklist

- [ ] `SKILL.md` frontmatter has a valid lowercase `name` and a description that tells the
      model when to use the skill.
- [ ] No instruction depends on a tool name that exists only in one product; tool mentions
      are examples with fallbacks.
- [ ] All paths in instructions are relative to the skill folder or run directory.
- [ ] No network access is needed to read the skill, templates or schemas; no package install
      is required for the helper scripts.
- [ ] The QA role can run in a fresh context; reduced independence is labelled honestly.
- [ ] Secrets never enter messages unnecessarily; raw flags stay in the vault.
- [ ] `state.json` lets another harness resume without the previous model's context.
- [ ] The single-file bundle is regenerated after edits.
