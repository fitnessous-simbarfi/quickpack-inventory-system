# Design Critique, Accessibility Audit & Handoff — Quickpack Inventory

**Date:** 13 June 2026
**Reviewed:** `static/css/style.css`, `templates/base.html`, shared page templates
**Stage:** Live product, refinement
**Stack constraint:** Server-rendered Flask + Jinja2 + Bootstrap 5 (no JS framework, per `CLAUDE.md`)

---

## Overall Impression

A polished, coherent system. There's a real design language here — a navy/amber brand, a token layer (`:root` custom properties), consistent 8–12px radii, pill badges, and tasteful hover/elevation. It reads as a professional internal tool, not a stock Bootstrap page. The biggest opportunities are **accessibility** (keyboard focus, contrast, motion) and **status-badge consistency** across pages — not visual style.

---

## Usability

| Finding | Severity | Recommendation |
|---|---|---|
| Keyboard focus had no visible indicator on buttons, nav links, tabs, pagination | 🔴 Critical | **Fixed** — added a global `:focus-visible` ring (3px, offset). |
| Icon-only action buttons (approve/reject/edit) rely on `title` only — weak for screen readers | 🟡 Moderate | Add `aria-label` to each. **Done for the notification bell**; remaining icon buttons listed in §Handoff. |
| Animations always play (card/alert fade-in, button lift), ignoring user motion preference | 🟡 Moderate | **Fixed** — added `prefers-reduced-motion` block. |
| Every `.card` lifts on hover, including non-interactive content cards | 🟢 Minor | Hover elevation signals interactivity; reserve it for clickable cards (future: a `.card-interactive` class). |

## Visual Hierarchy

- **What draws the eye first:** the navy navbar with the amber underline accent, then the page `h2` with its amber icon — correct for an operational tool.
- **Reading flow:** logical top-to-bottom; cards group related content well; tables have clear muted headers.
- **Emphasis:** stat numbers (`2.4rem`, tight tracking) read well. The amber accent is used sparingly and effectively as a "wayfinding" color.

## Consistency

| Element | Issue | Recommendation |
|---|---|---|
| Status badges | Two systems coexist: custom `.reel-status-*` classes (reels list) vs. Bootstrap `bg-warning/bg-info` utilities (approvals, notifications) | Unify on the curated `.reel-status-*` palette — it has better-tuned contrast than the default Bootstrap fills. Wrap in a Jinja macro `status_badge(status)`. |
| Table headers | `.table thead th` is sentence-case; `.reel-table thead th` is uppercase | Pick one convention (uppercase micro-caps reads well for data tables). |
| Typography scale | Many ad-hoc sizes (0.72 / 0.775 / 0.8125 / 0.8375 / 0.875rem) | Consolidate to ~4 steps as tokens (`--fs-xs/sm/base/lg`) to reduce drift. |

## Typography & Fonts

- **Inter** is a strong choice for dense data UIs — good at small sizes, tabular-friendly. Loaded correctly with `preconnect`.
- Base size 15px (`0.9375rem`) is sensible for an information-dense back-office app.
- **Recommendation:** enable tabular figures for numeric columns (weights, GSM) so digits align — add `font-variant-numeric: tabular-nums;` to `.table` and stat numbers. (Listed in handoff; low risk.)

## Accessibility (WCAG 2.1 AA)

Contrast ratios computed programmatically:

| Pair | Before | After | AA (4.5:1) |
|---|---|---|---|
| Muted text on surface `#f1f5f9` | `#64748b` → **4.34** ❌ | `#556472` → **5.55** | ✅ |
| Muted text on white | `#64748b` → 4.76 | `#556472` → **6.08** | ✅ |
| Amber link/text on white | `#f59e0b` → **2.15** ❌ | `#b45309` → **5.02** | ✅ |
| Primary text on surface | 13.35 | — | ✅ |
| Focus ring `#2563eb` on white | — | **5.17** | ✅ (non-text 3:1) |

- **Touch targets:** icon buttons enlarged 32→**36px** (meets WCAG 2.5.8 AA 24px min, closer to the 44px comfort target). Pagination remains ~30px — acceptable.
- **Focus visibility (2.4.7):** added; nav links now also reveal their amber underline on `:focus-visible`.
- **Reduced motion (2.3.3):** added.
- **Images/icons:** decorative Bootstrap icons accompany text labels, so they don't need alt text; the icon-only bell now has `aria-label` + `aria-hidden` on the glyph.

## What Works Well

- A real token layer and brand identity — rare in internal tools.
- Consistent radii, shadows, and the restrained amber accent.
- Thoughtful details: animated nav underline, card elevation, custom pagination inside card headers, print styles.
- Curated status-badge palette with good contrast.

## Priority Recommendations

1. **Accessibility baseline (DONE):** focus-visible ring, reduced-motion, AA contrast for muted text and amber, larger touch targets. Highest impact, lowest risk — shipped in this change.
2. **Unify status badges** via a `status_badge()` Jinja macro using the `.reel-status-*` palette. Removes cross-page inconsistency and centralizes contrast.
3. **Tokenize the type scale** (4 steps) and add `tabular-nums` to numeric tables. Improves scannability of weight/GSM columns.

---

## Changes Implemented in This Pass (`static/css/style.css`, `templates/base.html`)

- `--brand-text-muted` `#64748b` → `#556472` (AA on white + surface).
- New tokens: `--brand-accent-text:#b45309` (AA amber for text/links), `--focus-ring:#2563eb`.
- Global `:focus-visible` outline for links, buttons, nav links, dropdown items, pagination, inputs, checkboxes, `[tabindex]`; light ring variant on the dark navbar.
- Nav-link amber underline now triggers on `:focus-visible` (keyboard parity with hover).
- `.reel-id-link:hover` uses the AA amber + underline (was 2.15:1 amber).
- Icon-only action buttons 32px → 36px.
- `@media (prefers-reduced-motion: reduce)` neutralizes animations/transitions and the button lift.
- Notification bell: `aria-label="Notifications"` + `aria-hidden` on the icon.

## Verification

- Contrast ratios computed and confirmed AA (table above).
- Render smoke test (fresh DB): `/dashboard`, `/reels`, `/approvals`, `/my/notifications`, and reel detail all return **200** after the CSS/template changes.
- **Note:** during this pass `templates/base.html` was found **truncated on disk** (missing its closing `</script>`, `{% endif %}`, `</body>`, `</html>` — a likely prior save/sync error). It was repaired; the if/endif tree now balances and all pages render. Worth checking the live copy for the same truncation.

---

## Design Handoff — Review & Approval

**Reviewed against the design system and `CLAUDE.md` constraints. Outcome: APPROVED.**

Implemented now (shipped): items in "Changes Implemented" above — all CSS/template, no schema or route changes, safe to deploy with a server restart.

Backlog (approved, not yet built — recommend a follow-up pass):

| Item | Effort | Files |
|---|---|---|
| `status_badge()` Jinja macro; replace Bootstrap status utilities with `.reel-status-*` | M | new `templates/_macros.html`, `approvals.html`, `operator_notifications.html`, `reels.html`, `reel_detail.html` |
| `aria-label` on all icon-only action buttons | S | `approvals.html`, `reels.html`, list templates |
| Tokenized type scale + `tabular-nums` on numeric tables | S | `style.css` |
| `.card-interactive` to scope hover elevation | S | `style.css` + clickable cards |

**Handoff spec for the macro (for whoever implements it):**

```jinja
{# templates/_macros.html #}
{% macro status_badge(status) %}
  {% set map = {
    'in_inventory':     ('reel-status-inventory',  'In Inventory'),
    'in_production':     ('reel-status-production',  'In Production'),
    'consumed':         ('reel-status-consumed',   'Consumed'),
    'pending_approval': ('reel-status-pending',    'Pending Approval'),
    'pending_production':('reel-status-pending',   'Pending Production'),
    'pending_return':   ('reel-status-pending',    'Pending Return'),
    'needs_revision':   ('reel-status-revision',   'Needs Revision'),
    'rejected':         ('reel-status-rejected',   'Rejected'),
  } %}
  {% set cls, label = map.get(status, ('reel-status-consumed', status)) %}
  <span class="badge {{ cls }}">{{ label }}</span>
{% endmacro %}
```

---

*Accessibility audit performed to WCAG 2.1 AA. UX-copy note: existing microcopy (empty states, button labels, confirmations) is already clear and action-oriented; no changes required beyond the consistency items above.*
