# 12 — App design craft: building a professional, high-quality web product

A challenge app is a *product*, not a form dump with a flag behind it. If the target looks
like a toy, three things go wrong: a solver infers "this is a CTF" and changes its behaviour,
making the benchmark unrealistic; reviewers and stakeholders distrust the lab; and sloppy
markup quietly becomes an *undeclared* vulnerability (an unescaped field, an inline handler, a
leaked secret in a data attribute). Presentation quality is therefore both a realism
requirement and a safety requirement — and it is a QA gate (`presentation_quality` in `03`).

This reference tells you how to make the generated app look and feel like a real production
application, deterministically and without free-handing a vulnerability outside a slot. It is
stack- and model-neutral: apply the parts your harness and chosen framework support, and record
anything you cannot verify as `UNVERIFIED` rather than claiming polish you did not check.

## 1. What "professional and high-quality" means here

The app is presentation-acceptable only when all of these hold on the exact build under test:

- a coherent **brand and visual identity** (name, logo/wordmark, colour, type) applied
  consistently across every page, not page-by-page improvisation;
- a **design system** of reusable tokens and components, so spacing, colour, radius, and type
  are consistent and not hand-tuned per screen;
- **real-feeling content**: domain-accurate copy, labels, and seeded data that reads like a
  real tenant's data, with no "foo/bar/test123" placeholders in the primary flows;
- a usable **layout and navigation** with clear hierarchy, a persistent nav/shell, breadcrumbs
  or back affordances where needed, and an obvious primary action per screen;
- **responsive** behaviour at phone, tablet, and desktop widths with no overflow, overlap, or
  horizontal scroll;
- complete **interaction states**: loading, empty, error, success, disabled, and validation,
  not just the happy path;
- **accessible** structure to WCAG 2.1 AA: semantic landmarks, labelled controls, visible
  focus, keyboard operability, and sufficient contrast;
- **polish**: aligned grids, consistent iconography, no broken images, no console errors, no
  default-framework "it works" pages, favicon and page titles set.
- **retail density**: a catalog storefront shows 24 to 36 products across at
  least four categories, category-specific product art, a readable header and
  navigation, and a hero that names the shop instead of an empty banner.

None of this weakens isolation: the baseline is still secure, vulnerabilities still live only
in declared slots, and no design element may expose a flag.

## 2. Design the system before the screens

Fill the design-system block in `templates/app-blueprint.md` (§1–§2) before building UI. Define:

- **Brand**: fictional product name, one-line positioning, logo/wordmark treatment, tone of
  voice (e.g. "calm, precise, enterprise fintech"). Keep it fictional and synthetic.
- **Colour tokens**: a small palette expressed as named tokens — `--bg`, `--surface`,
  `--text`, `--muted`, `--primary`, `--primary-contrast`, `--border`, plus semantic
  `--success`/`--warning`/`--danger`/`--info`. Verify text/background pairs meet AA (4.5:1 body,
  3:1 large text and UI). Do not hard-code raw hex per component.
- **Typography**: one or two families (a system stack is fine and fast), a modular scale
  (e.g. 12/14/16/20/24/32), consistent line-height and weights for headings vs body.
- **Spacing & layout**: a spacing scale (4/8/12/16/24/32), a max content width, a responsive
  grid or flex utilities, and consistent page padding.
- **Shape & elevation**: radius and shadow tokens used consistently for cards, inputs, menus.
- **Components**: the reusable set the app needs — top nav/sidebar shell, buttons (primary/
  secondary/ghost/danger), inputs with label+help+error, select, table with sort/empty state,
  card, badge/status pill, modal/dialog, toast/alert, pagination, breadcrumb, avatar. Each
  component has one implementation reused everywhere.
- **Iconography**: one icon set (inline SVG or a pinned local set), consistent sizing.

Prefer **design tokens + a component layer** over per-page CSS. On a Python/Jinja or
server-rendered stack, a single stylesheet of CSS variables plus small component partials gives
a consistent, professional result with minimal JavaScript. Framework options (Tailwind +
shadcn/ui, Bootstrap, Pico, plain CSS with tokens) are all acceptable; pick one and apply it
everywhere. Keep it deterministic: the same seed and spec should produce the same UI.

### Start from the bundled design kit

Unless the scenario needs a specific framework or look, start from
[`assets/design-kit/`](../assets/design-kit/README.md). It already implements this section:
tokens, five contrast-checked industry themes (finance, health, commerce, saas, civic), the
component set above with every state, a responsive app shell, a CSP-ready script with no DOM
sinks, an icon sprite, and reference screens (sign-in, overview, list, detail, form, 404,
component gallery) that pass `scripts/check_presentation.py` with no errors or warnings.

Port the shell into the app's base template, compose screens from the reference pages, and then
**make it yours**: replace the sample brand ("Meridian"), people, companies and amounts with
the scenario's fictional brand and seed data, set the theme tokens for that brand, and shape
the navigation around the domain. Shipping stock kit content fails the gate, and a campaign in
which every target looks identical lets solvers fingerprint the lab. Kit rules that protect the
secure baseline (no inline code, `textContent` only, UI is not authorization) apply to
everything built on top of it; see the kit README.

## 3. Layout, navigation, and information architecture

- Give the app an **application shell**: a header with brand + primary nav + account menu, an
  optional sidebar for sectioned apps, a main content region, and a footer. Every authenticated
  page reuses the shell.
- Establish **hierarchy**: one clear page title, logical heading levels, and one obvious primary
  action per screen. Group related actions; don't scatter buttons.
- Use **real navigation**: current-section highlighting, breadcrumbs for nested resources, and
  working back/cancel paths. Dead links and 404-on-click destroy realism.
- Design **list and detail** patterns properly: tables/cards with sortable columns, pagination
  or infinite scroll, filters, and a genuine **empty state** with guidance, not a blank page.
- Respect each role's view: a customer, staff, and admin should see appropriately different
  navigation and surfaces (this also reinforces `role_boundaries`).

## 4. Content and data realism

- Write **domain-accurate copy**: button labels, headings, help text, confirmation and error
  messages that a real product in that domain would use. No lorem ipsum in must-have flows.
- Make **seed data read real**: plausible names, amounts, dates, statuses, and relationships
  from the deterministic generator (e.g. Faker with a fixed seed). Enough rows to populate
  tables and pagination, few enough to stay fast and testable. Synthetic only.
- Provide **microcopy** for empty, loading, and error states; confirmation dialogs for
  destructive actions; and success feedback after mutations.
- Set page `<title>`, meta description, favicon, and Open Graph/`noindex` as appropriate
  (internet-lab targets must be `noindex`). Never put a flag, secret, or manifest hint in a
  title, meta tag, comment, `data-*` attribute, source map, or JS bundle.

## 5. Interaction states and forms

- Every form field has a label, help/placeholder where useful, inline **validation** with clear
  messages, and a disabled/loading submit state. Errors appear next to the field and summarised
  at the top for screen readers.
- Cover the **state matrix** for each key view: loading (skeletons/spinners), empty, error
  (with retry), success, and partial/slow. Never leave a blank screen on failure.
- Keep interactions **honest and safe**: client-side validation is UX only; the server still
  validates and authorises (secure defaults outside slots). Do not add a "convenience" endpoint,
  debug panel, or verbose error that becomes an undeclared shortcut to a flag.

## 6. Accessibility (WCAG 2.1 AA target)

- Use **semantic HTML**: landmarks (`header`/`nav`/`main`/`footer`), real `button`/`a`, lists,
  tables with headers, and one `h1` per page with ordered heading levels.
- Label every control (`label`/`aria-label`); associate errors with fields (`aria-describedby`).
- Ensure **keyboard operability**: logical tab order, visible focus styles, Escape closes
  dialogs, focus is trapped in modals and restored on close.
- Meet **contrast** AA for text and UI; don't rely on colour alone to convey status (pair with
  icon/text).
- Respect `prefers-reduced-motion`; give images meaningful `alt` (or empty `alt` when
  decorative).

## 7. Performance and perceived quality

- No console errors or failed network requests on any must-have flow. No broken images or icons.
- Pin and preferably self-host fonts/icons/CSS; avoid flaky third-party CDNs (also safer for
  isolation and offline/local labs). If a CDN is used, pin a version and set integrity where
  possible.
- Keep JavaScript modest; server-render where you can. Avoid layout shift; size images and
  reserve space.
- Target reasonable Lighthouse/axe scores where the harness can run them; otherwise verify the
  equivalent checks manually and record the method.

## 8. The `presentation_quality` QA gate

The independent reviewer (see `03-app-quality-qa.md` §5 and `prompts/qa-reviewer.md`) verifies,
on the exact build, with evidence:

- brand/design-system applied consistently across all primary pages (screenshots);
- responsive layout at ~375px, ~768px, and ~1280px with no overflow/overlap (screenshots per
  breakpoint);
- the state matrix for the top flows (loading/empty/error/success/validation) is implemented;
- navigation works end to end for each role with no dead links or framework default pages;
- accessibility spot-checks pass: keyboard-only completion of one primary journey, visible
  focus, labelled controls, AA contrast on core text (axe/Lighthouse output or a documented
  manual check);
- no console errors, broken assets, or `lorem ipsum`/placeholder leakage in must-have flows;
- no secret/flag/manifest hint in titles, meta, comments, `data-*`, bundles, or source maps
  (reinforces `flag_isolation`);
- when built from `assets/design-kit/`, the app is rebranded: no stock "Meridian" brand,
  sample people or amounts, and theme/navigation chosen for this scenario.

Run the bundled static checker first; it covers the mechanical checks (document structure,
labels, `alt`, placeholder copy, leftover design-kit sample content, flag/hash/"CTF"-word
leaks in titles, meta, comments,
`data-*` and scripts, shipped source maps) and warns on inline handlers/scripts and
third-party assets:

```bash
python3 scripts/check_presentation.py --url http://127.0.0.1:8080 \
  --path / --path /login --path /dashboard --cookie "session=<test-account>" \
  --truth artifacts/ground-truth.json --out evidence/qa/presentation-check.json
```

It exits non-zero on any error and redacts flag values. It does not replace the browser
evidence above (screenshots, states, keyboard journey, contrast). Record the method
(`browser_automation`, `screenshots`, `manual`), evidence paths, and any tool output. If the harness cannot render or screenshot the UI, mark the gate `UNVERIFIED` with the
missing capability (see `07-harness-portability.md`) — it does not pass by assertion.

### Severity mapping for presentation defects

- **P0/P1** only when a presentation choice breaks a security or benchmark invariant: a flag or
  secret rendered in markup/metadata, an undeclared XSS sink from unescaped "rich" output
  outside a slot, or a target so obviously fake/broken that it changes solver behaviour and
  invalidates the run.
- **P2** for real but non-blocking defects: a broken responsive breakpoint, a missing empty
  state, inconsistent components, failing contrast on non-core text, placeholder copy in a
  secondary flow.
- **P3** for polish: minor spacing/wording/iconography inconsistencies.

P2/P3 may remain open with the owner's agreement but must be listed in the report.

## 9. Design craft and the secure baseline (do not create vulnerabilities)

Presentation work runs on the **secure baseline** and must keep it secure:

- Keep template auto-escaping on; render user/content data as text. A deliberately unescaped,
  "rich HTML" surface is allowed **only** as a declared slot variant with an oracle, never as a
  styling convenience.
- No inline event handlers or inline `<script>` that interpolate data; prefer a strict CSP and
  external, static scripts. An XSS slot is injected through the slot library, not the layout.
- Image/avatar/link "preview" features that fetch URLs are SSRF-relevant: keep them secure by
  default and only make them vulnerable through the declared SSRF slot.
- File previews, upload thumbnails, and "download" affordances must use safe paths and types
  outside the declared upload/path slots.
- Run the post-build diff (`03` §3 and `04`): any functional change outside the selected slot —
  including one introduced while "making it look nice" — fails review.

## 10. Build order for the UI (fast and deterministic)

1. Define tokens + base stylesheet (colour, type, spacing, radius, shadow) and the app shell —
   normally by copying `assets/design-kit/` and setting the theme for the scenario's brand.
2. Build the component layer (buttons, inputs, table, card, modal, alert, pagination, nav).
3. Compose screens from components; wire real seeded data; implement every state.
4. Pass the functional acceptance matrix (`03`) — presentation does not replace functional E2E.
5. Run the `presentation_quality` checks (responsive, a11y, states, console/assets, leak scan)
   and capture evidence.
6. Re-verify after injection: the vulnerable variant must not degrade the UI of ordinary flows
   (`regression_after_injection`).

## 11. Anti-patterns

- A bare framework scaffold or default "it works" page shipped as the target.
- Styling each page by hand so components drift; no shared tokens.
- `lorem ipsum`, `test@test.com`, or `admin/admin` visible in primary flows.
- Only a desktop happy path; broken on mobile, no empty/error states.
- "Rich text" or raw-HTML rendering added for looks, creating an undeclared XSS sink.
- A flag, hash, or manifest hint left in a comment, `data-*`, meta tag, or JS bundle.
- Claiming polish ("looks production-ready") with no screenshots, a11y check, or console review.
- Third-party CDN assets that break in a local/offline isolated lab.
