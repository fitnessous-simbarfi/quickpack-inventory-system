# Quickpack Inventory System — Client Change Log

Tracks all feature additions and bug fixes delivered to the client, with
GitHub commit references for traceability.

---

## 2026-06-20

### 1. Approvals page — preserve active sub-tab after approve/reject actions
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

### 2. Notifications — direct link to approved reel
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

### 3. Operator notifications — collapsible sections, reorder, pagination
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

### 4. Approvals page — multi-select checkbox bulk approval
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

*Last updated: 2026-06-20 by Claude Sonnet 4.6*  
*Repository: https://github.com/fitnessous-simbarfi/quickpack-inventory-system*
