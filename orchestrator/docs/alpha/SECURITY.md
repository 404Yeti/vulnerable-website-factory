# Security and isolation

- Generated applications run only on the dedicated execution host, built and started with no network,
  read-only, without capabilities, with memory, CPU and process limits, and no published port.
- The gate proves the isolation before it tests, and fails if a run secret reaches the application log.
- The runner accepts only a clean factory checkout at the pinned commit.
- `lab_execution: false` keeps a machine from ever building or running anything.
- The console listens on loopback only. Use SSH port forwarding. Do not publish it.
- Nothing here deploys or publishes a generated application. Research experiments need a named approval.
- Docker group membership on the execution host is equivalent to root there. Keep nothing else on it.
- The runner's SSH key should allow only the one port forward shown in `DEPLOY.md`.
- Labs produced by the factory engine can be intentionally vulnerable. Never expose one.
- External evaluators and model providers are disabled.
