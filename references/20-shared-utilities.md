# 20 — Shared utilities

Milestone 2 of the composable application work. Reusable helpers now live in the chassis
library. The nine applications still come from the family overlays. Family queries and visual
layouts stay in those overlays.

## Files

| Path | Role |
|---|---|
| `assets/chassis/lib/lifecycle.js` | Status machines and allowed transitions |
| `assets/chassis/lib/schedule.js` | Active-appointment slot conflicts |
| `assets/chassis/lib/documents.js` | Text document rendering |
| `assets/chassis/lib/chart.js` | Bar-chart model, parameterized by family presentation |
| `assets/chassis/lib/query.js` | Search text, LIKE escaping, page number, page count and list model |
| `assets/chassis/<family>/src/shared.js` | Loads a chassis helper from the source tree, or from `/chassis/lib` in the image |

Healthcare `lifecycle.js`, `schedule.js` and `documents.js` re-export the shared modules.
Each family `chart.js` calls the shared chart with that family's fill, label length and
short-label rule. Each family `app.js` uses `query.js` for search and pagination and keeps
its own SQL.

## Runtime load

A generated lab copies only `src/` and `public/`. The helper files are part of the chassis
image, so `shared.js` uses the repository path when the chassis tree is present and
`/chassis/lib` otherwise. Rebuilding the chassis is required after these library files change.

## Registry

`scripts/module_registry.py` checks the registry against
`schemas/module-registry.schema.json` with the same dependency-free shape validator used for
publication artifacts, then applies the semantic checks. Listing, chart, lifecycle,
scheduling and documents name their shared implementation path. Business modules are
listed in `references/21-business-modules.md`.

## Unchanged

One-click generation still defaults to Northgate, Lumen and Meridian. `generation` remains
`overlay`. Deploy controls, slots, flags and the validation gates are unchanged. This
milestone does not compose applications, start Reed Workshop, or add a family.

## Known limitations

- Lab generation does not read the registry or assemble an application from modules.
- Family page layouts stay in each overlay. Shared business rules are described in
  `references/21-business-modules.md`.
- Chart labels and fills stay family-specific so the current report pages do not change.
- A lab process started outside the chassis image cannot load `/chassis/lib`.
