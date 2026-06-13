# Approvals & Operator Notifications — Design Review + UAT

**Date:** 13 June 2026
**Author:** Engineering (Claude, Cowork mode)
**Status:** Implemented, verified by smoke test, ready for UAT
**Scope:** Operator "Notifications" page (2 tabs) + Admin "back to Approvals" navigation, plus an architecture/tech-debt review of the Approvals area.

---

## 1. Summary of Changes

| # | Change | Role | Files |
|---|---|---|---|
| 1 | New **Notifications** page for operators with two tabs (Approvals / Production) | Operator | `app.py` (`my_notifications`), `templates/operator_notifications.html`, `templates/base.html` (nav) |
| 2 | Context-aware **Back** button on reel detail (returns to Approvals or Notifications instead of always Reels) | Admin / Manager / Operator | `templates/reel_detail.html`, `templates/approvals.html`, `templates/operator_notifications.html` |
| 3 | Nav badge showing the operator's count of own pending items | Operator | `app.py` (`inject_my_pending_count` context processor), `templates/base.html` |
| 4 | Reel detail page now renders **all** status badges (pending/return/revision/rejected) | All | `templates/reel_detail.html` |

These build on the earlier Approvals work (tabs for Pending/Approved/Rejected, clickable reels, bulk-approve by invoice/size, live search) and the schema self-heal fix in `init_db()`.

---

## 2. Requirements

### 2.1 Functional

**FR-1 — Operator Notifications page.** Operators get a new top-nav "Notifications" item leading to a page with two tabs:

- **Tab 1 — Approvals:** the operator's own items awaiting an approval decision — reels they added (`pending_approval`, `needs_revision`) and master-data suggestions they submitted (`pending`).
- **Tab 2 — Production:** reels the operator sent to production that are still **pending approval** (`pending_production`), and reels they sent that are **approved and now in production** (`in_production`).

**FR-2 — Admin Approvals back-navigation.** When an admin opens a pending item's detail from the Approvals page, the detail page's Back button returns them to **Approvals** (not the generic Reels list).

### 2.2 Non-functional

- **Consistency:** reuse the existing Bootstrap-5 tab/card/table patterns already used in `approvals.html`.
- **Security:** role enforcement unchanged; operators only ever see **their own** items (filtered by `received_by` / `submitted_by` / movement `performed_by`).
- **No schema change:** implemented entirely with existing columns and relationships.
- **Performance:** page is per-operator and bounded by their own submissions (small N); queries are indexed on `reel.status` and `reel_movement` FK/type.

### 2.3 Constraints

- Server-rendered Flask + Jinja2 + Bootstrap 5 only (no JS framework) — per `CLAUDE.md`.
- Business/data logic stays in Python; presentation in templates.

---

## 3. Architecture / Design Review

### 3.1 Component & data flow

```
Operator nav "Notifications"
        │  GET /my/notifications   (@role_required admin|manager|operator)
        ▼
  my_notifications()  ── queries (scoped to session user_id) ──┐
        │                                                       │
        │  Tab 1: Reel(received_by=uid, status in              │
        │          [pending_approval, needs_revision])         │
        │         PendingMasterData(submitted_by=uid,          ▼
        │          status='pending')                      SQLite (reel,
        │  Tab 2: Reel(status='pending_production' where    reel_movement,
        │          a pending_send_production movement       pending_master_data)
        │          was performed_by=uid)                       ▲
        │         Reel(status='in_production' where a          │
        │          sent_to_production movement                 │
        │          performed_by=uid)  ─────────────────────────┘
        ▼
  operator_notifications.html  → 2 Bootstrap tabs, cards + tables

Admin Approvals  ── reel id link ?ref=approvals ──►  reel_detail
                                                         │  reads request.args.ref
                                                         ▼  Back → approvals | my_notifications | reels
```

### 3.2 Key design decisions & trade-offs

| Decision | Alternatives considered | Why chosen |
|---|---|---|
| Use a `ref` query param to drive the Back button | HTTP `Referer` header; per-source duplicate routes; session "last list" | `Referer` is unreliable/spoofable and breaks on refresh; param is explicit, stateless, bookmarkable, and zero schema/route cost. Named `ref` because `from` is reserved in both Python and Jinja. |
| "Production sent by me" = reels with a movement `performed_by = uid` | Track via `reel.received_by`; add a `sent_by` column | `received_by` is who *added* the reel, not who sent it; a new column is schema churn. The movement log already records `performed_by`, so it is the correct, zero-migration source of truth. |
| Separate operator page rather than overloading `/approvals` | Reuse `approvals.html` with role branches | `/approvals` is an approver (admin/manager) tool — *deciding* on items. The operator page is a *tracker* of their own submissions. Different intent, audience, and actions → separate page keeps each simple. |
| Counts via a context processor | Compute in each view; AJAX poll | Badge must appear on every page; a context processor is the established pattern here (mirrors `inject_rejected_count`). |
| No new columns / migrations | — | All data already exists; lower risk, instantly deployable alongside the `init_db` self-heal fix. |

### 3.3 Architecture review outcome — **APPROVED**

Checklist against the project's conventions (`CLAUDE.md`) and the `frontend-developer` agent rules:

- ✅ Server-rendered; no JS framework introduced.
- ✅ Routes carry docstrings stating purpose, method, and required role.
- ✅ Role checks present on the new route (`@role_required`); operator data strictly scoped to the session user.
- ✅ Templates extend `base.html`, use `url_for()`, reuse existing UI primitives.
- ✅ No business logic in templates; queries live in the view.
- ✅ No schema change; relies on indexed columns.
- ✅ Audit trail untouched (this is a read-only view; no data mutations).

**Conditions / follow-ups (non-blocking):** see Tech-Debt §4.

---

## 4. Tech-Debt Review (Approvals area)

| Item | Severity | Note / Recommendation |
|---|---|---|
| `'pending_production'` / `'pending_send_production'` are **bare strings** | Medium | These two states are not in the `ReelStatus` / `MovementType` constant classes, unlike everything else. Promote them to constants to prevent typos and make the state machine self-documenting. |
| Two parallel "pending" surfaces (`/approvals` vs `/my/notifications`) share query logic | Low | The "what is pending for X" filters are now expressed in two places. If a third surface appears, extract a small helper (e.g. `pending_reels_for(user)` / `production_items_for(user)`). |
| Manual schema patching in `init_db()` duplicates Alembic migrations | Medium | Tracked separately in the System Analysis report. Long-term: run `flask_migrate.upgrade()` on startup and retire the manual `ALTER` block. |
| `reel_detail` "Quick Actions" only handle `in_inventory` / `in_production` | Low | Pending items now reach this page; actions for pending states are intentionally absent (approval happens on `/approvals`). Acceptable, but worth a note in the page. |
| 500 handler swallows tracebacks | Medium | Carried over from System Analysis report — makes runtime faults hard to diagnose. Add file logging in non-prod. |

None of these block the current change.

---

## 5. UAT Test Scenarios

Legend: **Pre** = preconditions, **Steps**, **Expected**. Run as the stated role.

### 5.1 Operator Notifications — Approvals tab

**UAT-01 — Nav item visible to operators only**
- Pre: logged in as Operator.
- Steps: look at the top navigation bar.
- Expected: a "Notifications" item with a bell icon is present. Logged in as Admin or Manager, the item is **not** shown in the operator position (admins keep their own bell/feed).

**UAT-02 — Pending reel appears in Approvals tab**
- Pre: Operator; add a new reel (operator submissions go to `pending_approval`).
- Steps: open Notifications → Approvals tab.
- Expected: the just-added reel is listed under "Reels Awaiting Approval" with status badge **Pending Approval**, correct vendor/material/GSM/width/invoice/weight, and submission date.

**UAT-03 — Needs-revision reel shows correct badge**
- Pre: Operator has a reel that an admin sent back for revision (`needs_revision`).
- Steps: Notifications → Approvals tab.
- Expected: reel appears with badge **Needs Revision**.

**UAT-04 — Pending master-data suggestion appears**
- Pre: Operator submits a new Vendor/Material/GSM suggestion.
- Steps: Notifications → Approvals tab → "Master Data Awaiting Approval".
- Expected: suggestion listed with correct type badge, name, GSM (if grade), description, date.

**UAT-05 — Approval count badge accuracy**
- Pre: Operator with N pending reels + M pending suggestions.
- Steps: observe the nav "Notifications" badge and the Approvals tab badge.
- Expected: both show **N + M**. After an admin approves/rejects one item, the count drops by one on next page load.

**UAT-06 — Empty states**
- Pre: Operator with no pending items.
- Steps: open each tab/section.
- Expected: friendly "No reels awaiting approval." / "No master data awaiting approval." messages; no errors.

**UAT-07 — Isolation between operators**
- Pre: Operator A has pending items; log in as Operator B.
- Steps: Operator B opens Notifications.
- Expected: Operator B sees only **their own** items, never Operator A's.

### 5.2 Operator Notifications — Production tab

**UAT-08 — Pending production request appears**
- Pre: Operator selects an in-inventory reel and "Sends to Production" (operator action → `pending_production`).
- Steps: Notifications → Production tab → "Sent to Production — Pending Approval".
- Expected: the reel is listed with current weight and request date.

**UAT-09 — Approved request moves to "In Production"**
- Pre: continue UAT-08; an admin approves the send-to-production request.
- Steps: Operator reloads Notifications → Production tab.
- Expected: reel no longer in "Pending Approval"; now under "Approved — Currently In Production" with the assigned machine (or "—").

**UAT-10 — Rejected send request disappears from Production tab**
- Pre: continue UAT-08; admin rejects the request (reel returns to inventory).
- Steps: Operator reloads Production tab.
- Expected: reel is gone from both Production sections (it is back in inventory, not a production item).

**UAT-11 — Only the operator's own sends show**
- Pre: Admin/Manager sends some reels to production directly; Operator sent others.
- Steps: Operator opens Production tab.
- Expected: only reels the operator personally sent are listed (driven by movement `performed_by`).

**UAT-12 — Production count badge**
- Pre: operator with P pending + Q in-production sends.
- Steps: observe Production tab badge.
- Expected: shows **P + Q**.

### 5.3 Admin Approvals — back navigation (FR-2)

**UAT-13 — Click pending item → detail → back to Approvals**
- Pre: Admin; at least one pending item on `/approvals`.
- Steps: Approvals → Pending tab → click a Reel ID → on the detail page click **Back to Approvals**.
- Expected: detail page opens (URL has `?ref=approvals`); Back button reads **"Back to Approvals"** and returns to `/approvals`.

**UAT-14 — Approved/Rejected tabs back navigation**
- Pre: Admin; items in Approved and Rejected tabs.
- Steps: click a Reel ID in each tab; check the Back button.
- Expected: both carry `?ref=approvals`; Back returns to Approvals.

**UAT-15 — Operator detail back navigation**
- Pre: Operator; item in Notifications.
- Steps: Notifications → click a Reel ID → click Back.
- Expected: Back button reads **"Back to Notifications"** and returns to `/my/notifications`.

**UAT-16 — Direct/Reels detail still defaults to Reels**
- Pre: any role; open a reel detail from the Reels list or by direct URL with no `ref`.
- Steps: view the detail page.
- Expected: Back button reads **"Back to Reels"** and returns to `/reels`.

**UAT-17 — Detail renders all statuses**
- Pre: reels in pending_approval, pending_production, pending_return, needs_revision, rejected, in_inventory, in_production, consumed.
- Steps: open each reel's detail.
- Expected: the Current Status panel shows a correct, human-readable badge for every status (no blank panel).

### 5.4 Regression / security

**UAT-18 — Approver workflow unchanged**
- Pre: Admin/Manager.
- Steps: on `/approvals`, approve, reject, revisit, and bulk-approve by invoice/size; use live search.
- Expected: all behave as before; no regressions from the link changes.

**UAT-19 — Direct-URL access control**
- Pre: not logged in / logged in as a role without rights.
- Steps: hit `/my/notifications` directly.
- Expected: unauthenticated → redirected to login; logged-in allowed roles → page; no data leakage.

**UAT-20 — CSRF unaffected**
- Pre: any POST action (approve/reject/send/return).
- Steps: perform the action normally through the UI.
- Expected: succeeds (CSRF token auto-injected); no console/CSRF errors.

---

## 6. Verification Already Performed

A scripted smoke test on a fresh database confirmed:

- App imports and `init_db()` runs; startup reports "Schema OK — reel table has all 19 expected columns."
- `GET /my/notifications` (operator) → **200**, renders the two-tab layout.
- `GET /reels/<id>?ref=my_notifications` → **200**, Back button = "Back to Notifications".
- `GET /reels/<id>?ref=approvals` → **200**, Back button = "Back to Approvals".
- `GET /reels/<id>` (no ref) → **200**, Back button = "Back to Reels".
- `GET /approvals` (admin) → **200**, reel links include `ref=approvals`.
- All four touched templates pass Jinja parse; `app.py` / `wsgi.py` pass `py_compile`.

UAT-01 through UAT-20 above are for human sign-off on the live machine after deployment.

---

## 7. Deployment Notes

These changes are pure code/templates — **no migration required**. Deploy alongside the `init_db()` schema self-heal from the System Analysis report: copy the updated `app.py`, `templates/base.html`, `templates/reel_detail.html`, `templates/approvals.html`, and the new `templates/operator_notifications.html` to the live machine, then restart the server.

---

*Reviewed against `CLAUDE.md` conventions and the `frontend-developer` agent rules. Architecture: Approved. Tech-debt items logged are non-blocking.*
