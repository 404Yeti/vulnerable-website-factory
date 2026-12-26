# 18 — Healthcare fidelity reference

`scripts/new_lab.py --industry healthcare` writes one of three workspaces on the chassis.
`--healthcare-variant` selects the product. Challenge difficulty stays in `lab.json`.
The application spec is `artifacts/app-spec.json`.

| Variant | Product | Layout | Home | Primary workflow |
|---|---|---|---|---|
| `meridian` | Meridian Health | portal, clinical, comfortable | `/appointments` | Book, cancel and reschedule a visit, then download a document |
| `aster` | Aster Clinical | clinic rail, compact, dense | `/patients` | Directory search, referral status and schedule |
| `helix` | Helix Diagnostics | laboratory operations, compact | `/lab-orders` | Specimen status, result and released report |

Meridian opens as a patient portal, Aster as a clinic desk, and Helix as a laboratory board.
Dashboard figures are counted from stored records. Activity lines are written when a workflow
changes those records.

Scheduling availability comes from persisted appointments. A slot with a scheduled or checked-in
visit cannot be booked again. Cancellation and rescheduling release the old slot. Status changes
for appointments, referrals, laboratory orders and specimens go through `src/lifecycle.js`.
A skipped or terminal transition is refused.

The flag still lives only in visit note 1000 of the internal organisation. `GET /dashboard`
renders the signed-in overview. Anonymous `GET /visit-notes/1000` redirects to login.
Logistics stays on the previous scaffold. Documents are generated text files. The generator
still copies overlay files as UTF-8, so binary downloads are a later enhancement.

## Gates

A healthcare build must pass `check_lab.py`, `verify_lab.py` and `check_fidelity.py`.
`scripts/build_challenge.py` runs the Playwright gate after the dual oracle and does not deploy
if that gate fails. A finished lab's static check reports 0 warnings when the generated
Dockerfile still has its `HEALTHCHECK`.

`scripts/benchmark_healthcare.py` times chassis, generation, the agent stage when
`FACTORY_AGENT_CMD` is set, both oracles, Playwright and local deployment.
