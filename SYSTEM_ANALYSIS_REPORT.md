# Quickpack Inventory System — System Analysis Report

**Date:** 13 June 2026
**Prepared for:** Shady (Quickpack Limited)
**Scope:** Why the 7 requested features "did not show" on the live app, plus a root-cause diagnosis and remediation plan.

---

## 1. Executive Summary

All seven requested features are **already implemented** in the codebase (templates + routes). They did not appear on your live machine because of a **database schema problem, not a code problem**.

The live database is missing two columns the application now expects on the `reel` table:

- `operator_edit_count`
- `rejection_reason`

Because SQLAlchemy lists every mapped column in every `SELECT`, **any query touching the `reel` table fails** with `no such column: reel.operator_edit_count`. The reels list, approvals, send/return-to-production, and the dashboard all query that table, so they hit the global 500 handler and silently redirect — which looks like "the feature isn't there."

The startup routine (`init_db()`, called by `wsgi.py` / `start_server.bat`) only ever patched in `invoice_number` and `invoice_date`; it never added the two newer columns and never runs `flask db upgrade`. So a database created before those migrations stays broken across restarts.

**Fix applied (in this folder):** `init_db()` now self-heals both missing columns on startup, mirroring the existing pattern. After you deploy the updated `app.py` and restart the live server, the columns are added automatically and all seven features become visible.

---

## 2. Root Cause Analysis

### 2.1 How the live server starts

`wsgi.py` → `init_db()` → `db.create_all()` + a couple of manual `ALTER TABLE` statements.

Two important facts about this path:

1. `db.create_all()` **creates missing tables but never alters existing tables.** It cannot add a column to a `reel` table that already exists.
2. `init_db()` does **not** run Alembic migrations (`flask db upgrade`). The Alembic migrations exist in `migrations/versions/`, but they are never executed by the production startup path.

### 2.2 The columns that went missing

| Column | Added by migration | Patched by `init_db()` before fix? |
|---|---|---|
| `invoice_number` | (manual in init_db) | ✅ Yes |
| `invoice_date` | (manual in init_db) | ✅ Yes |
| `operator_edit_count` | `8702ac7e12dd` | ❌ **No** |
| `rejection_reason` | `9f75938dc430` | ❌ **No** |

Your live `instance/inventory.db` predates migrations `8702ac7e12dd` and `9f75938dc430`. Since the server never ran `flask db upgrade`, those two columns were never created on the live database.

### 2.3 Why this breaks *everything*, not just one page

The `Reel` SQLAlchemy model declares `operator_edit_count` and `rejection_reason`. SQLAlchemy emits **all** mapped columns in its generated SQL, e.g.:

```sql
SELECT reel.id, ..., reel.operator_edit_count, reel.rejection_reason FROM reel ...
```

On the live DB this raises `sqlite3.OperationalError: no such column: reel.operator_edit_count`. Every route that reads reels is affected:

- `/reels` (View Reels)
- `/approvals`
- `/production/send`, `/production/return`
- `/dashboard`

The 500 error handler (`internal_error`) catches the exception, flashes "An internal error occurred," and redirects by role. The net effect a user sees: the new column/tab/feature simply isn't there.

### 2.4 Why the pure-template features also "didn't show"

The Reel Size column, multi-select checkboxes, and approval tabs are template-only, so they would normally appear without any restart. They didn't appear because the **pages that render them never finished rendering** — the underlying reel query threw before the template could display.

---

## 3. The Fix

### 3.1 Applied in code (this folder) — `app.py`, `init_db()`

Two `ALTER TABLE` guards were added, matching the existing `invoice_number` / `invoice_date` pattern:

```python
# operator_edit_count is NOT NULL — SQLite requires a DEFAULT when adding it.
if 'operator_edit_count' not in reel_columns:
    conn.execute(sqlalchemy.text(
        'ALTER TABLE reel ADD COLUMN operator_edit_count INTEGER NOT NULL DEFAULT 0'))
    conn.commit()
if 'rejection_reason' not in reel_columns:
    conn.execute(sqlalchemy.text('ALTER TABLE reel ADD COLUMN rejection_reason TEXT'))
    conn.commit()
```

This is idempotent and safe: it only runs when the column is absent, and `operator_edit_count` is added with `DEFAULT 0` (required by SQLite for a `NOT NULL` column).

### 3.2 What you must do on the live machine

You have two equally valid options.

**Option A — Deploy the fixed code (recommended, matches your current setup):**

1. Copy the updated `app.py` to the live machine.
2. **Back up** `instance/inventory.db` first (copy the file somewhere safe).
3. Restart the server (`start_server.bat` / `wsgi.py`). On startup, `init_db()` adds the two columns.
4. Verify: open View Reels, Approvals, Send/Return to Production.

**Option B — Run the migrations directly on the live machine (no code change needed):**

1. Back up `instance/inventory.db`.
2. From the project folder with the virtual environment active:
   ```bash
   flask db upgrade
   ```
3. Restart the server.

> If `flask db upgrade` complains that columns/tables already exist, run `flask db stamp head` once to align Alembic's bookkeeping, then `flask db upgrade`.

---

## 4. Per-Feature Status (all 7)

Each item is already implemented; all become visible once the schema is fixed.

| # | Requested feature | Where it lives | Status |
|---|---|---|---|
| 1 | Reel Size column/filter in View Reels | `reels.html` (Reel Size filter + Width column); `reels()` filters on `reel_width` | ✅ In code |
| 2 | Add Reel returns to the add page (not dashboard) | `add_reel()` redirects to `add_reel` on success | ✅ In code |
| 3 | Multi-select for send & return production | checkboxes + "Select All" in both templates; backend reads `reel_ids` list | ✅ In code |
| 4 | Reel size column when returning from production | `return_from_production.html` has a "Size" column | ✅ In code |
| 5 | Approvals/Rejections tabs + clickable reels | `approvals.html` Pending/Approved/Rejected tabs; reel IDs link to `reel_detail` in Approved & Rejected tabs | ✅ In code |
| 6 | Return uses return weight, carries updated weight | return subtracts `weight_used` from `current_weight` and persists; send-to-production reads `current_weight` | ✅ In code |
| 7 | Approvals search + approve by Invoice/Reel Size | live search (Reel ID / Invoice / Size) + "Bulk Approve by Invoice / Reel Size" → `approve_bulk()` | ✅ In code |

**Minor note on #5:** reels are clickable in the **Approved** and **Rejected** tabs (as requested). They are *not* clickable in the **Pending** tab. If you also want pending rows clickable to the detail view, that's a small follow-up.

---

## 5. Verification Checklist (after deploying the fix)

Run through these on the live machine once restarted:

1. **View Reels** loads; "Reel Size" filter dropdown is present and filters correctly.
2. **Add a reel** → page returns to the Add Reel form (not the dashboard).
3. **Send to Production** → multiple reels selectable; submitting moves all of them.
4. **Return from Production** → "Size" column visible; multi-select works; entered weight is the weight *used*, and remaining weight is saved.
5. **Approvals** → Pending / Approved / Rejected tabs all render; bulk-approve by invoice/size works; search filters the pending list.
6. **Re-send a returned reel** → the weight shown is the updated (reduced) weight, not the original.

---

## 6. Recommendations (longer term)

1. **Make migrations the single source of truth for schema.** The manual `ALTER TABLE` patches inside `init_db()` work, but every new column now has to be remembered in two places (a migration *and* `init_db`). Consider having the startup path run `flask db upgrade` programmatically (e.g., `flask_migrate.upgrade()` inside `init_db()`), then drop the manual `ALTER` patches.
2. **Surface errors instead of silently redirecting.** The 500 handler hides the real cause. In a non-production/debug mode, log the traceback (or write to a log file) so issues like this are diagnosable in minutes, not by code reading.
3. **Add a tiny startup self-check** that logs the resolved DB path and confirms the `reel` table has all expected columns — a fast early warning for schema drift.
4. **Back up `instance/inventory.db` on a schedule.** It holds all live data and is (correctly) excluded from git, so it has no version-control safety net.

---

*Prepared by Claude (Cowork mode). The code fix described in §3.1 has been applied to `app.py` in your project folder; deployment to the live machine is required for it to take effect.*
