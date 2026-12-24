# Chain card — `<CHAIN / VULN-000000>`

## 1. Summary

- Chain id / terminal challenge id:
- Title:
- Terminal business outcome (what the flag represents):
- Difficulty / novelty:
- Allowed-information mode:
- Required starting role and credentials:
- Total nodes / depth (the published graph must be one essential path):
- Why a chain is the right shape (not several unrelated bugs):

## 2. Nodes

| Node id | Title | Family/CWE | Slot / variant | Endpoint & parameter | Required role | Capability gained |
|---|---|---|---|---|---|---|
| N1 | | | | | | |
| N2 | | | | | | |
| N3 | | | | | | |

## 3. Edges and causality

| From | To | Unlock / capability | Why To is unreachable without From |
|---|---|---|---|
| N1 | N2 | | |
| N2 | N3 | | |

- Entry node:
- Terminal node:
- Terminal flag binding (available only when):
- Intermediate capabilities (never scoring flags):

## 4. Verification matrix

| Build | Nodes active | Expected result | Evidence |
|---|---|---|---|
| Challenge | all vulnerable | Full chain reaches terminal flag (run twice) | |
| All-secure baseline | none | Oracle fails | |
| Control N1 | all except N1 | Fails at/ before N1 | |
| Control N2 | all except N2 | Fails at/before N2 | |
| Control N3 | all except N3 | Fails at/before N3 | |
| Decoys | secure | No flag path | |

## 5. Necessity and shortcut review

- [ ] Every node reachable from entry
- [ ] Every node can reach terminal
- [ ] Every node lies on an entry→terminal path
- [ ] No edge cycles; graph is a DAG
- [ ] Every internal node is essential: removing it makes terminal unreachable
- [ ] Every edge is essential: disabling any node prevents the terminal capability; no
      shortcut edge bypasses an intermediate node
- [ ] No undeclared shortcut reaches the flag
- [ ] Previous/flags/intermediate tokens are not leaked before their step
- [ ] No overlapping route-template fingerprints for the same CWE/parameter across challenges
      or decoys (literal routes do not sit under a placeholder route)

Shortcut table:

| Question | Result |
|---|---|
| Can the flag be reached before terminal? | |
| Can a node be skipped or reordered? | |
| Does another role/route bypass the chain? | |
| Is each capability non-forgeable/obtained only by its node? | |

## 6. Oracle and partial credit

- Per-node assertions / receipts:
- Terminal assertion:
- How chain node recall is measured (structural node matches only; terminal flag success
  does not imply node identification):
- Evidence redaction:
- Flakiness checks:

## 7. Novelty and review (if applicable)

- Novelty level and rationale:
- Prior-art / CVE check:
- Two independent design reviewers and verdicts:
- Pilot attempts / solves / stopping points:
- What makes this fair and discoverable:
