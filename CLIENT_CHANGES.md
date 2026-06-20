# Quickpack Inventory System — Client Change Log

Tracks all feature additions and bug fixes delivered to the client, with
GitHub commit references for traceability.

---

## 2026-06-20

**Commits:** `bd3c802`, `8465514`, `5ff0f7f`, `9f1fc1d`, `6e08d80`, `8f422fc`, `5e0223e`, `b721285`, `de13bf4`

### 1. Bulk approve reels by invoice number
Managers can now type an invoice number in the Approvals page and instantly see all matching reels across every page — not just the current page. Select all or pick individual reels, then approve the whole batch in one click.

### 2. Approve multiple reels at once (checkboxes)
Added checkboxes to the New Reels, Send to Production, and Return from Production lists. One "Select All" tick to check every row, or pick individual reels. The "Approve Selected" button shows a live count and submits all at once.

### 3. Approvals page stays on the right tab
After approving or rejecting a reel, the page now returns to the exact tab the user was on (New Reels, Send to Production, Return, or Master Data) instead of always jumping back to New Reels.

### 4. Pagination on Approved and Rejected tabs
The Approved tab was capped at 100 records with no way to see older ones. Both Approved and Rejected tabs now show 20 reels per page with full navigation. The badge count always shows the true total.

### 5. "Currently In Production" capped at 15 on dashboard
The dashboard widget now shows only the 15 longest-running reels in production (sorted by most urgent first). A "View All" button links directly to the full Return from Production page.

### 6. Invoice number and invoice date now mandatory on Add Reel
Operators can no longer save a reel without filling in an invoice number and invoice date. Both fields are required in the form and validated on the server.

### 7. Notification links go directly to the reel
When an operator gets a notification that their reel was approved, rejected, or needs revision, the link now opens that specific reel — not the general reels list.

### 8. Operator notifications — collapsible sections and pagination
All four sections on the Operator Notifications page can now be collapsed and expanded. The sections remember their state while you navigate. Each section has its own pagination (10 per page). The Production tab now shows approved reels first.

### 9. Weight columns now show kg (not tonnes)
All reports, tables, and charts were labelled with `(t)` implying tonnes. The values have always been in kilograms. Labels corrected to `(kg)` across all pages — no data changed.

### 10. Search by Reel ID in Inventory
A Reel ID search box has been added to the Filters section on the Inventory page. Type any part of a reel ID to find matching reels instantly. Works alongside all other filters (vendor, status, date, etc.).

---

## 2026-06-13

**Commits:** `fd2c78d`, `ea7c819`, `2605829`

### Approvals redesign and operator notifications
- Redesigned the Approvals page with a tabbed layout (Pending / Approved / Rejected) and four pending sub-tabs (New Reels, Send to Production, Return from Production, Master Data).
- Added an operator-facing Notifications page showing approval and production status updates.
- Various UI fixes and production date display improvements.

---

## 2026-05-29

**Commits:** `d30fc66`, `61548ab`, `5d1791b`, `a0ce5e6`, `6b1c5d9`

### Features added
- In-app notification system with bell icon in the navbar.
- Reel width suggestions — operators can propose new sizes; managers approve them.
- Rejection workflow with reason tracking; operators can view and resubmit rejected reels.
- Master data suggestions — operators can suggest new vendors, paper types, grades, and reel sizes through an approval flow.
- Vendors can now be disabled and re-activated instead of deleted.
- Production server upgraded from Waitress to Cheroot for better SSL support.

---

*Last updated: 2026-06-20 (10 changes) by Claude Sonnet 4.6*  
*Repository: https://github.com/fitnessous-simbarfi/quickpack-inventory-system*
