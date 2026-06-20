# Quickpack Inventory System — Client Change Log

Tracks all feature additions and bug fixes delivered to the client, with
GitHub commit references for traceability.

---

## 2026-06-20 (Session 7)

### 1. Reports — all weight columns now show kg instead of tonnes
**Commits:** _(see below)_  
**Files:** `templates/dashboard.html`, `templates/daily_report.html`,
`templates/monthly_report.html`, `templates/production_report.html`,
`templates/reels.html`, `templates/reel_detail.html`,
`templates/upload_inventory.html`

**Problem:** Every report and the dashboard showed weight column headers as
`Weight (t)`, `Before (t)`, `Used (t)`, `After (t)`, etc., implying the values
were in tonnes. The values are in kilograms — only the labels were wrong.

**Fix:** Renamed all weight-related column headers and chart Y-axis labels from
`(t)` to `(kg)` across all seven affected templates. No data or backend changes
— purely a label correction.

---

## 2026-06-20 (Session 6)

### 1. Add Reel form — invoice number and invoice date made mandatory
**Commits:** `5e0223e`  
**Files:** `app.py`, `templates/add_reel.html`

**Problem:** Operators could submit a reel without an invoice number or invoice
date, leaving those fields as NULL in the database with no traceability.

**Fix:**
- Both fields now have `required` in HTML (browser blocks empty submissions)
  and a red asterisk on the label to signal they are mandatory.
- Server-side validation added in the `add_reel()` POST handler: if either
  field is empty after stripping whitespace, the form is rejected with a clear
  flash error message and the operator is returned to the form. This prevents
  bypass via browser dev tools or direct HTTP calls.

---

## 2026-06-20 (Session 5)

### 1. Approvals page — pagination for Approved and Rejected tabs
**Commits:** `8f422fc`  
**Files:** `app.py`, `templates/approvals.html`

**Problem:** The Approved tab showed a hard-capped 100 records with no
pagination, and the Rejected tab showed all rejected reels in one endless list.

**Fix:**
- Approved tab now paginates at 20 per page (`?app_page=`). The previous
  `.limit(100)` cap on the audit log query was removed — all approved reels
  are now visible across pages.
- Rejected tab paginates at 20 per page (`?rej_page=`).
- Both tab nav badges and card-header badges now show the true total count
  rather than the count of the current page slice.
- Added `?main_tab=approved` / `?main_tab=rejected` to pagination links so
  clicking next/prev keeps the user on the correct main tab after reload.
- `DOMContentLoaded` updated to restore both the main tab and the pending
  sub-tab from URL params.

---

## 2026-06-20 (Session 4)

### 1. Dashboard — "Currently In Production" capped at 15 + View All button
**Commits:** `6e08d80`  
**Files:** `app.py`, `templates/dashboard.html`

**Problem:** The "Currently In Production" panel showed every reel in production
with no limit, making the widget unwieldy on busy days.

**Fix:**
- Backend (`app.py`): after sorting by longest elapsed time (most urgent first),
  the list is sliced to 15 entries before being passed to the template.
- Template (`dashboard.html`): the section heading now includes a "View All"
  button that links directly to `/production/return` so users can see the full
  list and process returns without leaving the dashboard flow.

---

## 2026-06-20 (Session 3)

### 1. Bug fix — "Approve Selected" throwing Bad Request (CSRF token missing)
**Commits:** `9f1fc1d`  
**Files:** `templates/approvals.html`

**Problem:** Clicking "Approve Selected" after filtering by invoice number
returned a Flask "Bad Request: The CSRF token is missing" error. The
`submitSelected()` function builds a `<form>` dynamically at click time, after
the page's `DOMContentLoaded` event has already fired. The base.html CSRF
auto-inject script runs only once on `DOMContentLoaded`, so it never sees
forms created later — leaving the POST request without a token.

**Fix:** Added three lines inside `submitSelected()` to manually read the CSRF
token from the `<meta name="csrf-token">` tag already present on every page
(rendered by `base.html`) and append it as a hidden field before the form is
submitted. No backend changes needed.

---

## 2026-06-20 (Session 2)

### 1. Approvals — invoice filter: cross-page search across all pending reels
**Commits:** `5ff0f7f`  
**Files:** `app.py`, `templates/approvals.html`

**Problem:** The "Bulk Approve by Invoice" card only filtered rows visible on
the current page (10 at a time). Reels on other pages were never shown, making
the filter useless for large batches.

**Fix:**
- Flask `approvals` route now reads `?invoice_filter=` from the URL, filters
  the full `pending_new_all` list before pagination, and when a filter is active
  bypasses pagination entirely — returning all matching reels in one list.
- Filter status bar (server-rendered) shows match count and active invoice badge
  with a "Clear filter" link that returns to the normal paginated view.

---

### 2. Approvals — removed reel-size dropdown from Bulk Approve card
**Commits:** `5ff0f7f`  
**Files:** `templates/approvals.html`, `app.py`

**Problem:** The reel-size dropdown added complexity without being needed.
The bulk approval workflow only requires invoice-number matching.

**Fix:** Removed the dropdown, its `applySizeFilter()` JS function, and the
`size_filter` backend logic. Card renamed from "Bulk Approve by Invoice /
Reel Size" to "Bulk Approve by Invoice".

---

### 3. Approvals — invoice filter UX: no page reload while typing
**Commits:** `5ff0f7f`  
**Files:** `templates/approvals.html`

**Problem:** The filter triggered a full page reload on every keystroke
(debounced at 500ms), causing three bugs:
1. Input focus was lost after each reload — the user couldn't type continuously.
2. Partial invoice strings matched nothing, flashing "All Clear / No new reels"
   between every keystroke.
3. The Bulk Approve card collapsed on every reload.

**Fix:**
- Replaced `oninput` debounce with `onkeydown` (Enter) + `onblur` triggers.
  The page only reloads once, when the user commits the full invoice number.
- Added a no-op guard in `applyInvoiceFilter()`: if the value hasn't changed
  from the active filter, blur does not reload the page.
- After a filter redirect, `DOMContentLoaded` focuses the invoice input and
  places the cursor at the end so the user can continue editing immediately.
- Bulk Approve card's collapse toggle and chevron removed — card is always
  expanded, no more collapsing on any action.

---

## 2026-06-20 (Session 1)

### 4. Approvals page — preserve active sub-tab after approve/reject actions  
**Commits:** `bd3c802`  
**Files:** `app.py`, `templates/approvals.html`

**Problem:** After approving or rejecting a reel the page reloaded on the
first sub-tab ("New Reels") regardless of which sub-tab the approver was
working in.

**Fix:**
- Added a hidden `<input name="tab">` to every action form in the three
  pending sub-tabs (New Reels, Send to Production, Return from Production).
- All six action routes (`approve_reel`, `reject_reel`, `revisit_reel`,
  `approve_bulk`, `approve_master_data`, `reject_master_data`) now read
  `tab` from the POST body and include it in their redirect URL
  (`?tab=new`, `?tab=prod`, `?tab=return`, `?tab=md`).
- The existing JavaScript that restores the active sub-tab from `?tab=`
  handles the rest — no new JS was needed.

---

### 5. Notifications — direct link to approved reel
**Commits:** `bd3c802`  
**Files:** `templates/notifications.html`, `templates/reel_detail.html`

**Problem:** When an operator received a "Reel Approved / Rejected / Needs
Revision" notification, the "View reels →" link went to the generic reels
list, forcing the operator to search for their reel.

**Fix:**
- Changed the link in `notifications.html` to use `url_for('reel_detail',
  reel_id=n.related_id, ref='notifications')` for all reel-type
  notification events.  The `related_id` field (reel PK) was already stored
  on every notification — no model changes needed.
- Added a `ref='notifications'` case to the back-button block in
  `reel_detail.html` so "Back to Notifications" returns to `/notifications`.

---

### 6. Operator notifications — collapsible sections, reorder, pagination
**Commits:** `bd3c802`  
**Files:** `app.py` (`my_notifications` route), `templates/operator_notifications.html`

**Problem:**
- All four sections were always fully expanded with no way to collapse them.
- In the Production tab, "Approved — Currently In Production" was below
  "Sent to Production — Pending Approval" (counter-intuitive order).
- No pagination; long lists had no way to navigate.

**Fix:**
- Made all four sections collapsible using Bootstrap collapse with a rotating
  chevron; collapsed/expanded state is persisted in `sessionStorage`.
- Reordered the Production tab: Approved section now appears first.
- Added independent pagination (10 items/page) to all four sections via
  `pr_page`, `pm_page`, `ip_page`, `pp_page` query params.  Pagination
  links include a `?tab=` param so clicking next/prev stays on the correct
  main tab (Approvals / Production).

---

### 7. Approvals page — multi-select checkbox bulk approval
**Commits:** `8465514`  
**Files:** `app.py`, `templates/approvals.html`

**Problem:** Approvers had to click Approve one reel at a time when processing
batches of pending items.

**Fix:**
- Added a checkbox column to each of the three pending reel sub-tabs (New
  Reels, Send to Production, Return from Production).
- A "Select All" header checkbox toggles all rows; individual row checkboxes
  update an "Approve Selected (N)" count button in real time.  Partial
  selection shows an indeterminate state on the header checkbox.
- New Flask route `POST /reels/approve-selected` (`approve_selected` in
  `app.py`) accepts a list of `reel_ids` and a `tab` param.  It loops
  through each reel, applies the correct approval logic based on the reel's
  current status, writes an audit log entry and sends an operator
  notification per reel, then commits once.
- All three pending statuses are supported: `PENDING_APPROVAL`,
  `pending_production`, and `PENDING_RETURN`.

---

## 2026-06-13

### 5. Approvals redesign & operator notifications
**Commits:** `fd2c78d`, `ea7c819`, `2605829`  
**Files:** `app.py`, multiple templates

- Redesigned the Approvals page with tabbed layout (Pending / Approved /
  Rejected) and four pending sub-tabs (New Reels, Send to Production, Return
  from Production, Master Data).
- Added operator-facing Notifications page (`/my/notifications`) with
  Approvals and Production tracking tabs.
- Various UI fixes and production date display improvements.

---

## 2026-05-29

### 6. Notifications, reel widths, rejections, master-data suggestions, operator role
**Commits:** `d30fc66`, `61548ab`  
**Files:** `app.py`, models, templates

- Added in-app notification system (`Notification` model, bell icon in
  navbar, `/notifications` page).
- Added `ReelWidth` model and approval flow for reel width suggestions.
- Added rejection workflow with reason tracking.
- Added `PendingMasterData` model for operator-submitted master data
  suggestions (vendors, material types, grades, reel sizes).
- Fixed `reel_width` approval not persisting to the `ReelWidth` table.

### 7. Rejected reels workflow + vendor disable/activate
**Commits:** `5d1791b`

- Operators can view and resubmit rejected reels.
- Admins can disable or re-activate vendors instead of deleting them.

### 8. Suggest new reel size
**Commits:** `a0ce5e6`

- Operators can suggest a new reel width from the reel entry form; suggestion
  goes through the master-data approval flow.

### 9. Production server switch — Waitress → Cheroot (optional SSL)
**Commits:** `6b1c5d9`

- Swapped WSGI server from Waitress to Cheroot for better SSL support.
- `start_server.bat` and `wsgi.py` updated.

---

*Last updated: 2026-06-20 (Session 6) by Claude Sonnet 4.6*  
*Repository: https://github.com/fitnessous-simbarfi/quickpack-inventory-system*
