# Quickpack Inventory System — Client Change Log

Tracks all feature additions and bug fixes delivered to the client, with
GitHub commit references for traceability.

---

## 2026-12-10

**Commits:** `367e80f`, `7e18894`, `01f3905`, `1082f01`, `c3ec648`

### 5. GSM filter added to Reel Inventory
The Filters panel on the Reels page now has a GSM dropdown (next to Reel Size), so you can filter the inventory list down to a specific paper grade directly, instead of scrolling to find it.

### 3. Delete User option — User Management (Admin only)
The User Management page now has a "Delete" button next to each user, alongside Edit. Administrators can permanently remove a user account, with the following safeguards:

- You cannot delete your own account.
- You cannot delete the last remaining Administrator account.
- A user cannot be deleted if they have existing activity on record (material entries, reel receipts, reel movements, approval submissions, or audit history) — this protects the audit trail. Deactivate that user's account from Edit instead.
- Every successful deletion is confirmed before submitting and recorded in the audit trail.

### 4. User Management — Active / Inactive tabs and activity log
Since users with existing activity can't be deleted (by design — see above), the User Management page now splits accounts into two tabs:

- **Active:** the same list as before, with Edit and Delete.
- **Inactive:** deactivated accounts, with three actions:
  - **View Log** — opens a full activity timeline for that user (material entries, reel receipts, reel movements, master-data approvals, and audit history), newest first.
  - **Reactivate** — restores the account's access immediately, logged in the audit trail.
  - **Delete** — still available, but blocked the same way as on the Active tab if the user has activity on record.

### 1. Live summary sidebar on Send to Production
The static "Instructions" box on the Send to Production page has been replaced with a live Summary card. As you check reels, change the machine, or change the date, the sidebar now updates instantly to show the exact reels selected (ID, GSM, width, weight), the running total weight, the chosen machine, and the production date — so you can double-check the batch before submitting.

### 2. My Profile page — self-service password reset and contact info
Every user (Administrator, Manager, Operator, Viewer) now has a "My Profile" page, reachable from the user menu in the top-right corner.

- **Account Details:** Shows your full name, username, and role (role is set by an administrator and cannot be changed from here).
- **Contact Information:** Update your own email address at any time.
- **Reset Password:** Change your own password by entering your current password plus a new one (minimum 6 characters, with confirmation).

Both actions are recorded in the audit trail, same as changes made by an administrator.

---

## 2026-09-12

### Filter by weight added — Inventory and Send to Production
- **View All Reels:** The Filters panel now has "Weight Min (kg)" and "Weight Max (kg)" fields, so you can narrow the reel list to a specific weight range alongside the existing status/vendor/type/size/date filters.
- **Send to Production:** The reel-selection filter panel now has the same Weight Min/Max (kg) fields, filtering the live reel list instantly like the other filters on that page.

---

## 2026-08-18

### Data correction: reel vendor updated
Reels **107400** and **107404** were recorded under the wrong vendor (PPM). Corrected to **JUJA PULP**. This was a direct database correction (not a code change), logged in the system's audit trail under the admin account.

---

## 2026-07-11

**Commits:** `b122184`

### Approvals pagination no longer overflows on long histories
The Approved and Rejected tabs on the Approvals page could grow to dozens or hundreds of pages, which used to render every page number in a row and break the layout. The pagination bar now shows a condensed set of page numbers (first page, last page, and a small window around the current page, with "…" for the gaps).

---

## 2026-07-04

**Commits:** `529e26d`, `c42db19`, `8956a92`, `22d562b`

### 1. Mark notifications as read — all user levels
Every user (Administrator, Manager, Operator, Viewer) can now mark notifications as read in two ways:

- **Bell dropdown (navbar):** Clicking the bell icon opens a live panel showing your latest unread notifications. Each one has a tick button to mark it read instantly — no page reload. A "Mark all read" button at the top of the panel clears all at once.
- **Notifications page:** Each unread notification row now has a "Mark read" button on the right. The "Mark all as read" button at the top only appears when you actually have unread notifications.

Marking a notification read removes its blue dot and bold styling immediately.

### 2. "Consumed reels hidden" notice no longer disappears
On the Inventory page, the notice telling you how many consumed reels are hidden used to fade away after 5 seconds like a regular alert. It now stays on screen (highlighted in red) until you use the "Show consumed" button or navigate away.

### 2. Master Data buttons no longer squashed
The Edit, Disable/Activate, and Delete buttons on the Master Data pages (Vendors, Material Types, GSM/Grades, Reel Widths) — plus Edit buttons on the Users, Machines, Materials, and Rejected Reels pages and the View button on the Audit Report — were being crushed into small squares by a styling rule meant only for icon buttons. Text buttons now display at their proper size, while the icon-only buttons on the Inventory and Approvals tables keep their large 44px touch targets. As a bonus, the Approve and "Send for revision" icon buttons on Approvals now match the Reject button's size instead of being smaller.

### 3. Vendor Report table now scrolls on narrow screens
The reel-width breakdown table on the Vendor Report could overflow the screen on phones and tablets. It now scrolls horizontally within its own box instead of breaking the page layout.

## 2026-07-03

**Commits:** `0892c49`

### 1. Duplicate menu items removed for Operators
Operators saw "Rejected Reels" and "Suggest Data" twice in the navigation bar. Each now appears once.

### 2. Report weight labels corrected to kg
The Daily and Monthly reports still labelled two summary figures as tonnes ("t total", "t used in production"). The values were always kilograms — labels now say kg. This completes the kg/tonnes label fix from 2026-06-20.

### 3. Dashboard summary cards restyled for readability
The four coloured stat cards (and matching cards on the Daily/Monthly reports) now use white cards with a coloured accent and dark text. The old yellow and light-blue cards had white text that was hard to read.

### 4. Dashboard charts show a friendly message when empty
Charts no longer render as blank boxes when there is no data — they now explain what will appear there and when.

### 5. Tables now fit on phones and tablets
The Inventory, Materials, and Approvals tables hide less-important columns on small screens (vendor, invoice, dates, width). Key columns — Reel ID, GSM, weight, status, and action buttons — always stay visible. Action buttons are also bigger for easier tapping.

### 6. Consistent date format across pages
Dates now display as "03 Jul 2026" everywhere (dashboard, daily and monthly reports), matching the Inventory and Approvals pages, instead of a mix of formats.

### 7. Monthly report can be bookmarked and shared
The month selection is now part of the page address, so a generated monthly report can be bookmarked, shared, or refreshed without the browser asking to resubmit the form.

### 8. Add Reel form protected against double entries
Clicking Save twice (or on a slow connection) could create the same reel twice. The Save button now disables and shows "Saving…" while the reel is being saved. The Clear button also asks for confirmation before wiping the form.

### 9. Bulk approve shows how many reels will be approved
The confirmation message on "Approve All Matching" now states the exact number of reels it will approve, instead of a generic warning.

### 10. Better feedback and accessibility touches
Dashboard filters show a loading state while applying; empty lists across the dashboard and Materials page now show clear icons, explanations, and action buttons; screen-reader support improved for notifications and approval checkboxes.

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

*Last updated: 2026-09-12*  
*Repository: https://github.com/fitnessous-simbarfi/quickpack-inventory-system*
