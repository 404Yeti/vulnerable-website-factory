# Design kit

A framework-free starting point for the target app's UI: design tokens, five industry themes,
a component layer, one progressive-enhancement script, an icon sprite and seven page templates
(sign-in, overview, list, detail, form, 404 and a component gallery). It gives every generated
app a product-grade baseline in minutes, so effort goes into the domain, the workflows and the
slots instead of CSS.

The pages use a fictional business-banking product, **Meridian**, to show what realistic
content looks like. That content is a sample only; see [Make it yours](#make-it-yours).

```text
assets/design-kit/
  css/tokens.css          every colour, size, radius, shadow, duration (the only source of raw values)
  css/themes/*.css        finance, health, commerce, saas, civic (override 4–5 tokens each)
  css/base.css            reset, typography, focus ring, skip link, reduced motion
  css/layout.css          app shell (sidebar → off-canvas under 64rem), auth split, primitives
  css/components.css      buttons, fields, cards, stat tiles, tables, badges, alerts, toasts,
                          tabs, breadcrumbs, menus, dialogs, empty/loading states, progress
  css/styleguide.css      gallery-only helpers; do not ship
  js/app.js               nav drawer, menus, dialogs, confirm, dismiss, double-submit guard
  icons/icons.svg         SVG sprite (<use href="icons.svg#search">); favicon.svg
  pages/*.html            reference screens; open pages/styleguide.html to review a theme
```

Preview: `python3 -m http.server 8000 --directory assets/design-kit` and open
`http://127.0.0.1:8000/pages/dashboard.html`. Serve over HTTP; browsers block the icon sprite on
`file://` URLs.

## Use it

1. **Pick a theme** that fits the scenario's industry. Themes change only `--color-primary`,
   `--color-primary-hover`, `--color-primary-soft`, `--color-primary-on-soft` and optionally
   `--font-display`. For a new brand, copy a theme, change those values, and run
   `python3 -m unittest tests.test_design_kit` — it fails if any text pair drops below
   WCAG 2.1 AA (4.5:1).
2. **Copy** `css/` (minus `styleguide.css`), `js/app.js` and `icons/` into the app's static
   directory. Load order: `tokens.css`, theme, `base.css`, `layout.css`, `components.css`,
   then `app.js` with `defer`.
3. **Port the shell.** The `<body>` of `pages/dashboard.html` up to `<main>` is the base layout
   (skip link, sidebar, topbar, account menu). Turn it into the app's base template (Jinja
   `base.html`, a React layout, an ERB layout…) and render each screen inside `<main>`. Mark the
   current nav item with `aria-current="page"`.
4. **Compose screens** from the reference pages: `list.html` (filters, table, row menu,
   pagination), `detail.html` (breadcrumbs, status, details list, timeline, dialogs),
   `form.html` (sections, hints, error summary, sticky actions), `login.html`, `error.html`.
   Delete what the app does not need.
5. **Run the gate checker** on the running app:
   `python3 scripts/check_presentation.py --url ... --path ...` (see `scripts/README.md`).

## Make it yours

A benchmark where every target looks the same teaches solvers to recognise the lab, not to
find bugs. Before QA, every generated app must:

- replace the **product name, logo mark, favicon colour and all sample people, companies and
  amounts** with the scenario's own fictional brand and seed data. `check_presentation.py`
  fails a page that still contains the Meridian sample content;
- choose its **own theme values** (and, where the brand calls for it, `--radius-*`,
  `--font-display` and `--sidebar-width`) rather than shipping a stock theme unchanged
  across a campaign;
- adapt the **information architecture** to the domain (e.g. top navigation for a storefront,
  sidebar for an admin console) instead of reusing the Meridian sections;
- strip kit comments and this README from the shipped assets (minifying is enough).

## Component API

| Class / attribute | Use | States covered |
|---|---|---|
| `.btn` + `--primary` `--secondary` `--ghost` `--danger`, `--sm`, `--block` | Actions | hover, focus-visible, `disabled`/`aria-disabled`, `aria-busy="true"` (spinner replaces the icon) |
| `.field`, `.field__label`, `.field__hint`, `.field__error`, `.field__optional` | Form rows | `aria-invalid="true"` + `aria-describedby` error text, disabled |
| `.input` `.select` `.textarea` `.input-group` `.check` | Controls | hover, focus, invalid, disabled, placeholder |
| `.form-section`, `.form-grid(--2)`, `.form-actions` | Long forms | sticky action bar |
| `.card` (`__header` `__body` `__footer`), `.stat` | Surfaces, KPI tiles | `.stat__delta--up/--down` |
| `.table-wrap` + `.table`, `.toolbar`, `.pagination`, `.sort` | Data lists | row hover, `aria-sort`, numeric alignment, horizontal scroll on small screens, `.table__wrap` for prose cells |
| `.badge--success/--warning/--danger/--info` | Status | — |
| `.alert--info/--success/--warning/--danger`, `.toast` | Feedback | dismissible with `data-dismiss`; `.toast[data-autohide]` |
| `.tabs`, `.breadcrumbs`, `details.menu` | Navigation | `aria-current="page"`; menus close on outside click and Esc |
| `dialog.dialog` | Modals | native `<dialog>`, focus handled by the browser |
| `.empty-state`, `.skeleton`, `progress.progress` | Empty, loading, progress | — |
| `.grid`, `.grid--quad`, `.split`, `.stack`, `.cluster` | Layout primitives | responsive by default |

| `data-*` hook (in `app.js`) | Behaviour |
|---|---|
| `data-nav-toggle` | Opens/closes the off-canvas sidebar; Esc and the scrim close it |
| `data-dialog-open="id"` / `data-dialog-close` | Opens a `<dialog>` by id / closes the enclosing one |
| `form[data-confirm="message"]` | Asks for confirmation in `#confirm-dialog` (falls back to `window.confirm`) before submitting |
| `data-dismiss` | Removes the enclosing `.alert` or `.toast` |
| any `form` | Marks the submit button `aria-busy` and blocks double submission |

## Secure-baseline rules

The kit is part of the secure baseline, so it must never create a weakness the scenario did not
declare:

- **CSP-ready.** No inline scripts, inline event handlers or `style` attributes. The pages work
  under `default-src 'self'; img-src 'self' data:; style-src 'self'; script-src 'self';
  frame-ancestors 'none'`. Fonts are system stacks; nothing loads from a CDN.
- **No DOM sinks.** `app.js` writes text only through `textContent`. Do not add `innerHTML`,
  `insertAdjacentHTML`, `document.write` or `eval` to shared UI code. A declared client-side
  slot (for example a DOM XSS variant) lives in the app's slot code, never in the kit.
- **UI is not authorization.** Confirmation dialogs, hidden menu items, disabled buttons and
  masked values (`••••4821`) are user-experience only. The server enforces every permission,
  limit and approval rule, including on the routes the UI hides.
- **No hints.** Class names, comments, `data-*` values and copy must not mention flags,
  challenges or vulnerabilities (`check_presentation.py` scans for this).

## Contrast

`tests/test_design_kit.py` recomputes these ratios from the CSS on every run.

| Theme | White on primary | Primary on page background |
|---|---|---|
| finance `#1d4ed8` | 6.70 | 6.25 |
| health `#0f766e` | 5.47 | 5.11 |
| commerce `#c2410c` | 5.18 | 4.83 |
| saas `#6d28d9` | 7.10 | 6.63 |
| civic `#1f4e79` | 8.66 | 8.08 |

Icon geometry is adapted from [Feather Icons](https://feathericons.com) (MIT licence).
