# 19 — Module registry

Milestone 1 of the composable application work. The registry describes modules and the nine
existing applications. It does not generate labs. `new_lab.py`, the one-click panel,
`build_challenge.py`, the validation gates and deploy are unchanged.

## Files

| Path | Role |
|---|---|
| `schemas/module-registry.schema.json` | Registry, module and application shape |
| `assets/modules/registry.json` | Module catalog and the nine application descriptions |
| `scripts/module_registry.py` | Validator used by the unit tests |

## Module contract

Each module declares an id, version, required modules, configuration fields, tables, routes,
views and functional test names. A module may also name the shared implementation file that
holds its helper.

- A table scope is `shared`, `workspace` or `runtime`. A table without one of those scopes is
  rejected.
- A route names its method, path and owning module.
- An application selects modules. A missing required module, two modules claiming the same
  method and path, or a configuration value outside the declared field is rejected.

## Data scope in the current applications

Shared tables are visible to every account in the lab: ecommerce catalog rows, and the clinic
directory, appointment slots and laboratory tests. Workspace tables carry `org_id` and stay
inside one signed-in account. Runtime tables are `orgs` and `users`, owned by the chassis.

Appointment rows are workspace records. The active slot index is still lab-wide, which the
scheduling description records by keeping slots shared.

## Applications

The registry lists Northgate, Harbourline, Marrow, Lumen, Keel, Folio, Meridian, Aster and
Helix. Each description records the family, variant, product, home, layout, selected modules
and challenge route. Ecommerce descriptions also record pricing and inventory modes.
`generation` is `overlay`, which means the current family overlay still writes the lab.

One-click generation still calls `new_lab.generate` with class, industry and difficulty, and
still defaults to Northgate, Lumen and Meridian. The registry sits outside `assets/chassis`.
Shared helper files live in the chassis library, and `references/20-shared-utilities.md`
describes that extraction.

Banking serves notifications for every banking variant, including Marrow. Healthcare
notifications are a Meridian page and have no mark-read route. Document list pages stay
Meridian-only; Helix opens a document from a laboratory result. Variant guards remain in the
current overlays.

## Out of scope

The registry itself does not generate labs, compose Reed Workshop, or start logistics or
another family. Helper extraction is described in `references/20-shared-utilities.md`. Business module
contracts, configuration and data ownership are described in `references/21-business-modules.md`.
