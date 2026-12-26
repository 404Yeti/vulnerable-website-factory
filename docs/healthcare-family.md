# Healthcare family

This slice adds three generated workspaces on the existing chassis. Banking and ecommerce
routes, slots and the runtime flag are unchanged. Logistics stays on the scaffold.

## Products

| | Meridian Health | Aster Clinical | Helix Diagnostics |
|---|---|---|---|
| Role | Patient portal | Clinical workspace | Laboratory desk |
| Home | `/appointments` | `/patients` | `/lab-orders` |
| Landing | Visits, records and bills | Clinic desk | Laboratory desk |
| Overview | Upcoming visits, documents, open bills | Patients, open referrals, upcoming visits | Orders in process and released reports |
| Workflow | Book, refuse a duplicate slot, cancel, reschedule, download a document | Search, filter, page the directory, refuse an invalid referral, book a visit | Search and filter orders, advance a specimen, refuse an invalid release, release a report |

All names, dates, results and amounts are synthetic. Department fees and laboratory prices
are stored with the directory, and bills and orders use those amounts. Dashboard and report
values are counted from stored rows.

## Reusable pieces

- `src/lifecycle.js` allows only the listed status transitions for appointments, referrals,
  laboratory orders and specimens.
- `src/schedule.js` derives open times from persisted appointments.
- `src/documents.js` renders a text download and the route records the download.
- Family stylesheet with separate Meridian, Aster and Helix layouts.
- Playwright fidelity gate, extended from banking and ecommerce.
- `scripts/benchmark_healthcare.py` for warm and cold pipeline timings.

## Functional results

Each lab was finished with the V04 slot, then checked with `check_lab.py`, `verify_lab.py`
and `check_fidelity.py`.

| Check | Meridian | Aster | Helix |
|---|---|---|---|
| Static gate | pass, 0 warnings | pass, 0 warnings | pass, 0 warnings |
| Dual oracle | pass | pass | pass |
| Playwright fidelity | pass | pass | pass |
| Duplicate slot refused | pass | — | — |
| Cancel and reschedule | pass | — | — |
| Directory search, filter, page 2 | — | pass | — |
| Invalid referral refused | — | pass | — |
| Order search, filter, page 2 | — | — | pass |
| Invalid report release refused | — | — | pass |
| Specimen advanced and report released | — | — | pass |
| Second account isolation | pass | pass | pass |
| Anonymous visit note 1000 | redirects to login | same | same |

Banking regression on the same chassis passed for Northgate, Harbourline and Marrow.
Ecommerce regression passed for Lumen, Keel and Folio. Northgate and Lumen also passed the
dual oracle.

## Generation timings

Measured on this machine. No coding-agent CLI was installed, and `FACTORY_AGENT_CMD` was
unset, so the agent stage is recorded as unavailable. The V04 finish used by the gates was
timed as a scripted stand-in. Those fractions of a second are not model latency.

Warm cache keeps the chassis image. Cold cache removes that image and rebuilds it. Docker
layer cache stayed present, so the cold chassis rebuild reused cached layers.

| Stage | Meridian warm | Meridian cold | Aster warm | Helix warm |
|---|---:|---:|---:|---:|
| Chassis ensure | 0.09s | 0.40s | 0.09s | 0.09s |
| Generate | 0.01s | 0.01s | 0.01s | 0.01s |
| Agent CLI | unavailable | unavailable | unavailable | unavailable |
| Scripted V04 finish | 0.00s | 0.00s | 0.00s | 0.00s |
| `check_lab.py` | 0.04s | 0.05s | 0.04s | 0.04s |
| `verify_lab.py` | 3.62s | 3.46s | 3.49s | 3.36s |
| Playwright fidelity | 24.02s | 23.37s | 24.95s | 23.84s |
| Local deploy | 2.66s | 2.63s | 2.58s | 2.58s |
| Total recorded | 30.44s | 29.92s | 31.16s | 29.92s |

## Limitations

- The three workspaces share one schema and the `/visit-notes` challenge contract. Diversity
  is in home, navigation, layout and workflow.
- One signed-in account is one workspace. There is no separate clinician login inside the
  patient portal.
- Documents and laboratory reports are generated text, not PDF files.
- The schedule is a server-rendered board.
- Illustrations are simple original SVG drawings.
- The generator still copies overlay files as UTF-8 text, so binary assets are not bundled.
- No model-backed timing was recorded.
- A failed fidelity or oracle gate blocks deploy. This slice does not start another family.
