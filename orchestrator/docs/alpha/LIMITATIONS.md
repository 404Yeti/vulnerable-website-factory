# Known limitations

- **Generic applications are not yet proven at run time.** Every blueprint shape passes the factory's static
  validation and composes. Only the banking application has passed the browser gate on real hardware. Some
  generic shapes may be quarantined on first run.
- **Variety is finite**: 353 configurations. Banking has one. Healthcare records, billing, referrals,
  laboratory work, wishlists and purchase orders are not composable and are not substituted with mocks.
- Product names and data come from small built-in lists.
- Screenshots are kept but not compared.
- Evidence and generated folders grow on the execution host and are not pruned.
- The control plane tracks the newest 500 runner artifacts. Older applications show `unconfirmed`.
- One runner, one job at a time.
- Open from earlier milestones: the M1.1 acceptance findings and an independent security review.
- The evaluation harness uses scripted evaluators only.
- A single-server install does not give the runner its own machine; `runner-check` reports it.
