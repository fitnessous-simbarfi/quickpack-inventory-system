"""
Generates docs/Quickpack_System_Review.pdf from the full system review.
Run: python docs/quickpack_review_report.py
"""
import os
from xhtml2pdf import pisa

HTML = """
<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<style>
  @page {
    size: A4;
    margin: 18mm 16mm 18mm 16mm;
    @frame footer {
      -pdf-frame-content: footer_content;
      bottom: 8mm; left: 16mm; right: 16mm; height: 8mm;
    }
  }
  body { font-family: Helvetica, Arial, sans-serif; font-size: 9pt; color: #1a1a1a; line-height: 1.45; }
  h1 { font-size: 17pt; color: #0d3b7a; margin-bottom: 2mm; border-bottom: 2px solid #0d3b7a; padding-bottom: 2mm; }
  h2 { font-size: 12pt; color: #0d3b7a; margin-top: 6mm; margin-bottom: 2mm; border-bottom: 1px solid #ccd9f0; padding-bottom: 1mm; }
  p  { margin: 1mm 0 2mm 0; }
  table { width: 100%; border-collapse: collapse; margin: 2mm 0 4mm 0; font-size: 8.5pt; }
  th { background: #0d3b7a; color: #fff; padding: 2.5mm 2mm; text-align: left; }
  td { padding: 2mm 2mm; border-bottom: 1px solid #e0e6f0; vertical-align: top; }
  tr:nth-child(even) td { background: #f4f7fb; }
  .badge-crit   { background:#c0392b; color:#fff; padding:1mm 2mm; font-size:7.5pt; font-weight:bold; }
  .badge-high   { background:#e67e22; color:#fff; padding:1mm 2mm; font-size:7.5pt; font-weight:bold; }
  .badge-medium { background:#2980b9; color:#fff; padding:1mm 2mm; font-size:7.5pt; font-weight:bold; }
  .badge-low    { background:#27ae60; color:#fff; padding:1mm 2mm; font-size:7.5pt; font-weight:bold; }
  .badge-good   { background:#1a7a3a; color:#fff; padding:1mm 2mm; font-size:7.5pt; font-weight:bold; }
  .gap-item { margin-bottom: 3mm; }
  .gap-title { font-weight: bold; }
  .gap-body  { margin-left: 3mm; color: #333; font-size:8.5pt; }
  .cover-box { background:#0d3b7a; color:#fff; padding:5mm 6mm; margin-bottom:5mm; }
  .cover-box h1 { color:#fff; border-bottom:1px solid rgba(255,255,255,0.3); }
  #footer_content { text-align:center; font-size:7.5pt; color:#888; border-top:1px solid #ccc; padding-top:1mm; }
</style>
</head>
<body>

<div id="footer_content">Quickpack Inventory System - System Review Report - 09 June 2026</div>

<div class="cover-box">
  <h1>Quickpack Inventory System</h1>
  <p style="font-size:11pt;margin:0;">Full System Review - Gaps &amp; Good Workflows</p>
  <p style="font-size:9pt;margin:2mm 0 0 0;">Prepared: 09 June 2026 | Reviewed by: Claude Code (claude-sonnet-4-6) | Version: 1.0</p>
</div>

<h2>1. System Architecture</h2>
<table>
  <tr><th>Layer</th><th>Technology</th></tr>
  <tr><td>Backend</td><td>Python 3.12, Flask 3.0, SQLAlchemy 2.0</td></tr>
  <tr><td>Database</td><td>SQLite via Flask-SQLAlchemy + Alembic migrations</td></tr>
  <tr><td>Frontend</td><td>Jinja2 templates, Bootstrap 5.3, vanilla JS, Chart.js</td></tr>
  <tr><td>Production server</td><td>Cheroot (optional SSL via cert.pem / key.pem)</td></tr>
  <tr><td>Security</td><td>Flask-WTF CSRF, Flask-Limiter, Werkzeug password hashing</td></tr>
  <tr><td>Codebase size</td><td>app.py 4,390 lines - 8 models, 50+ routes</td></tr>
</table>

<h2>2. What Works Well - Good Workflows</h2>

<div class="gap-item">
  <span class="badge-good">1</span> <span class="gap-title"> Role-Based Access Control (RBAC)</span>
  <div class="gap-body">Every route uses @login_required or @role_required. The check re-queries the database on every request to prevent stale session roles. Role-appropriate redirects on login and 404 are correct.</div>
</div>

<div class="gap-item">
  <span class="badge-good">2</span> <span class="gap-title"> CSRF Protection</span>
  <div class="gap-body">Flask-WTF CSRFProtect is active globally. A JavaScript snippet in base.html automatically injects the CSRF token into every POST form - elegant and thorough.</div>
</div>

<div class="gap-item">
  <span class="badge-good">3</span> <span class="gap-title"> Audit Trail</span>
  <div class="gap-body">log_audit() is called on every CREATE / UPDATE / DELETE / APPROVE / REJECT. Entries store JSON-serialized old and new values, enabling programmatic diff and replay.</div>
</div>

<div class="gap-item">
  <span class="badge-good">4</span> <span class="gap-title"> Reel Movement History (Event Log)</span>
  <div class="gap-body">Every state change creates a ReelMovement record with weight_before, weight_after, weight_used, actor, and timestamp. This event log powers the historical stock reconstruction query.</div>
</div>

<div class="gap-item">
  <span class="badge-good">5</span> <span class="gap-title"> Three-Tier Approval Workflow</span>
  <div class="gap-body">New reel receipt, send-to-production, and return-from-production all pass through manager/admin approval. The "needs revision" feedback loop (send back to operator with reason) is a thoughtful real-world feature.</div>
</div>

<div class="gap-item">
  <span class="badge-good">6</span> <span class="gap-title"> In-App Notifications</span>
  <div class="gap-body">Real-time badge polling every 60 s in the navbar. Operators notified on approvals, rejections, and revision requests. Admins/managers get notified on new master data suggestions. Ownership check on mark-as-read prevents cross-user manipulation.</div>
</div>

<div class="gap-item">
  <span class="badge-good">7</span> <span class="gap-title"> Database Indexes</span>
  <div class="gap-body">Migration d45cf6df2043 adds indexes on all high-frequency query columns: status, vendor_id, material_type_id, date_received, grade_id, reel_id, timestamp, movement_type. Production-grade query design.</div>
</div>

<div class="gap-item">
  <span class="badge-good">8</span> <span class="gap-title"> Session Security</span>
  <div class="gap-body">SESSION_COOKIE_HTTPONLY, SESSION_COOKIE_SAMESITE=Lax, SESSION_COOKIE_SECURE toggled by environment, 8-hour lifetime. All correct for a LAN-deployed production app.</div>
</div>

<div class="gap-item">
  <span class="badge-good">9</span> <span class="gap-title"> Excel Dual-Format Upload</span>
  <div class="gap-body">Parser detects and handles both flat row-per-reel AND the physical pivot stock-sheet format. Auto-creates missing master data records. Duplicate Reel IDs trigger update instead of error. Date fallback chain is robust.</div>
</div>

<div class="gap-item">
  <span class="badge-good">10</span> <span class="gap-title"> Historical Stock Query (Time Travel)</span>
  <div class="gap-body">_query_stock_at(cutoff_dt) reconstructs stock as-of any past month by joining the last movement per reel before that cutoff. Enables accurate monthly comparisons with previous-month diff highlighting. Technically sophisticated.</div>
</div>

<h2>3. Gaps - Critical</h2>

<div class="gap-item">
  <span class="badge-crit">1</span> <span class="gap-title"> PDF Export Route is an Empty Stub - Crashes on Click</span>
  <div class="gap-body">export_stock_report_pdf at app.py:4386 is defined but has no implementation. Any user clicking "Export PDF" on the stock report receives a 500 Internal Server Error.</div>
</div>

<div class="gap-item">
  <span class="badge-crit">2</span> <span class="gap-title"> Reject Modal Shows Wrong Action Description</span>
  <div class="gap-body">approvals.html:140 shows "This will permanently delete the reel record." - but reject_reel() sets status = REJECTED, keeping the reel so the operator can correct and resubmit. The modal description is factually wrong.</div>
</div>

<div class="gap-item">
  <span class="badge-crit">3</span> <span class="gap-title"> Crash Risk: Vendor.query.first().id with Empty Table</span>
  <div class="gap-body">app.py:1066-1068 - When an operator submits a reel with a pending vendor/material/grade suggestion, the code falls back to Vendor.query.first().id. If the vendor table is empty this raises AttributeError and crashes the Add Reel form with a 500 error.</div>
</div>

<div class="gap-item">
  <span class="badge-crit">4</span> <span class="gap-title"> Bare-String Status Outside Constants</span>
  <div class="gap-body">app.py:1364 - reel.status = 'pending_production' and movement_type = 'pending_send_production' are not declared in ReelStatus or MovementType. A single typo silently breaks the send-to-production approval flow.</div>
</div>

<h2>4. Gaps - High</h2>

<div class="gap-item">
  <span class="badge-high">5</span> <span class="gap-title"> Viewer Role Documented but Not Implemented</span>
  <div class="gap-body">CLAUDE.md defines a Viewer role as "Read-only: View stock levels and reports only." No route uses @role_required('viewer'). A user with role='viewer' lands on the Add Reel write-form.</div>
</div>

<div class="gap-item">
  <span class="badge-high">6</span> <span class="gap-title"> Python-Level Pagination Loads Full Tables into Memory</span>
  <div class="gap-body">reels() at line 889 does ordered_query.all() then slices in Python. Same pattern in notifications_page() and approvals(). With thousands of reels this scales poorly. Database-level .limit().offset() would fix this.</div>
</div>

<div class="gap-item">
  <span class="badge-high">7</span> <span class="gap-title"> _build_stock_pivot_data Helper is Dead Code</span>
  <div class="gap-body">The module-level helper at app.py:3123 is defined but never called. overall_stock_report(), export_stock_report(), and export_stock_report_pdf() each contain inlined copies of the same logic. Three-way duplication.</div>
</div>

<div class="gap-item">
  <span class="badge-high">8</span> <span class="gap-title"> Machine Assignment Always None - Machine Tracking Non-Functional</span>
  <div class="gap-body">Both send_to_production and return_from_production explicitly set reel.current_machine_id = None. The Machine model, FK, CRUD screens, and capacity fields all exist but reels are never linked to a machine.</div>
</div>

<div class="gap-item">
  <span class="badge-high">9</span> <span class="gap-title"> Audit Log Capped at 500 Records in the UI</span>
  <div class="gap-body">audit_report() at line 2902 applies .limit(500). With a busy warehouse this cap means records older than a few weeks become invisible. For a compliance audit trail this is a significant gap.</div>
</div>

<div class="gap-item">
  <span class="badge-high">10</span> <span class="gap-title"> Individual Notification Mark-as-Read Has No UI Trigger</span>
  <div class="gap-body">The /notifications/read/&lt;id&gt; POST endpoint exists but notifications.html never calls it. Only "Mark all as read" clears the bell badge.</div>
</div>

<div class="gap-item">
  <span class="badge-high">11</span> <span class="gap-title"> No Self-Service Password Change for Operators / Managers</span>
  <div class="gap-body">Operators and managers cannot change their own passwords. Only admins can via the edit_user route. Every password change requires an admin action.</div>
</div>

<div class="gap-item">
  <span class="badge-high">12</span> <span class="gap-title"> init_db Uses Raw ALTER TABLE Alongside Alembic</span>
  <div class="gap-body">app.py:4009-4014 manually adds invoice_number and invoice_date columns with raw SQL, duplicating what Alembic migrations should handle. Two migration systems running in parallel risks confusion about canonical schema state.</div>
</div>

<h2>5. Gaps - Medium</h2>

<div class="gap-item">
  <span class="badge-medium">13</span> <span class="gap-title"> Default admin123 Password Not Forced to Change</span>
  <div class="gap-body">init_db() seeds the admin with password admin123 and prints a warning. There is no first-login redirect, no password-change-required flag, and no lockout. Until changed, the system has a known credential.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">14</span> <span class="gap-title"> /reports Hub Accessible to Operators - Dead-End Navigation</span>
  <div class="gap-body">The reports hub is guarded by @login_required (all roles) but every sub-report uses @role_required('admin', 'manager'). Operators who navigate to /reports see a menu of links that all redirect away on click.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">15</span> <span class="gap-title"> datetime.now() Mixed with _utcnow() in Report Date Labels</span>
  <div class="gap-body">app.py:3164 and 4284 use datetime.now() (local time) while all DB timestamps use _utcnow() (UTC). On a server in a non-UTC timezone the "As at" date on exported reports will be wrong.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">16</span> <span class="gap-title"> generate_stock_sheet.py Has Hardcoded Master Data</span>
  <div class="gap-body">The COLUMNS list is a fixed snapshot of vendors, GSM values, and material types. As the live database evolves, this template file will not reflect changes without manual updates.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">17</span> <span class="gap-title"> Imports Inside Route Functions</span>
  <div class="gap-body">import openpyxl, from io import BytesIO, import calendar, from collections import defaultdict all appear inside route function bodies. This obscures the dependency list and delays import errors to runtime.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">18</span> <span class="gap-title"> Context Processor Queries DB on Every Page Render</span>
  <div class="gap-body">inject_rejected_count runs a Reel.query.filter_by().count() query for every page rendered for an operator. Cheap now with SQLite but becomes cumulative load at scale.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">19</span> <span class="gap-title"> PDF Export Route Missing @role_required</span>
  <div class="gap-body">The PDF export route uses only @login_required, meaning operators could trigger the (currently broken) PDF export. Should be @role_required('admin', 'manager') to match the HTML stock report route.</div>
</div>

<div class="gap-item">
  <span class="badge-medium">20</span> <span class="gap-title"> Dead JavaScript Functions in script.js</span>
  <div class="gap-body">setupTableSorting(), setupAutoSave(), setupTableSearch(), and exportTableToCSV() are defined but never called from DOMContentLoaded. They add unused code to every page load.</div>
</div>

<h2>6. Gaps - Low / Polish</h2>

<div class="gap-item">
  <span class="badge-low">21</span> <span class="gap-title"> console.log in Production JavaScript</span>
  <div class="gap-body">script.js lines 368-369 log the app name and version string to the browser console on every page load, exposing version information.</div>
</div>

<div class="gap-item">
  <span class="badge-low">22</span> <span class="gap-title"> nul Artifact File in Project Root</span>
  <div class="gap-body">A Windows artifact file "nul" exists from a batch script redirect. It is listed in .gitignore but exists on disk and is confusing.</div>
</div>

<div class="gap-item">
  <span class="badge-low">23</span> <span class="gap-title"> No Favicon</span>
  <div class="gap-body">Every page load triggers a browser request for /favicon.ico that returns a 404, which then hits the error handler and redirects logged-in users to their dashboard.</div>
</div>

<div class="gap-item">
  <span class="badge-low">24</span> <span class="gap-title"> Password Minimum is Only 6 Characters</span>
  <div class="gap-body">app.py:2015 requires passwords of at least 6 characters. For a production business system, 8-12 characters with basic complexity is the recommended minimum.</div>
</div>

<div class="gap-item">
  <span class="badge-low">25</span> <span class="gap-title"> Logins Not Written to AuditLog</span>
  <div class="gap-body">Successful logins update user.last_login but do not write to AuditLog. Failed login attempts are not tracked at all. Login auditing is a common compliance requirement.</div>
</div>

<h2>7. Summary Table</h2>
<table>
  <tr><th>#</th><th>Finding</th><th>Severity</th><th>Status</th></tr>
  <tr><td>1</td><td>PDF export is an empty stub - crashes on click</td><td><span class="badge-crit">Critical</span></td><td>Not implemented</td></tr>
  <tr><td>2</td><td>Reject modal says "delete" but reel is kept (REJECTED)</td><td><span class="badge-crit">Critical</span></td><td>Wrong UI message</td></tr>
  <tr><td>3</td><td>Vendor.query.first().id crash if vendor table empty</td><td><span class="badge-crit">Critical</span></td><td>Latent crash</td></tr>
  <tr><td>4</td><td>'pending_production' bare string outside constants</td><td><span class="badge-crit">Critical</span></td><td>Consistency gap</td></tr>
  <tr><td>5</td><td>Viewer role documented but not implemented</td><td><span class="badge-high">High</span></td><td>Missing feature</td></tr>
  <tr><td>6</td><td>Python-level pagination loads full table into memory</td><td><span class="badge-high">High</span></td><td>Performance gap</td></tr>
  <tr><td>7</td><td>_build_stock_pivot_data helper is dead code</td><td><span class="badge-high">High</span></td><td>Code duplication</td></tr>
  <tr><td>8</td><td>Machine assignment always None - tracking unused</td><td><span class="badge-high">High</span></td><td>Missing feature</td></tr>
  <tr><td>9</td><td>Audit log capped at 500 rows in UI</td><td><span class="badge-high">High</span></td><td>Compliance gap</td></tr>
  <tr><td>10</td><td>Individual notification mark-as-read has no UI trigger</td><td><span class="badge-high">High</span></td><td>UX gap</td></tr>
  <tr><td>11</td><td>No self-service password change for operators/managers</td><td><span class="badge-high">High</span></td><td>Usability gap</td></tr>
  <tr><td>12</td><td>init_db uses raw ALTER TABLE alongside Alembic</td><td><span class="badge-high">High</span></td><td>Dual-migration risk</td></tr>
  <tr><td>13</td><td>Default admin123 password never forced to change</td><td><span class="badge-medium">Medium</span></td><td>Security posture</td></tr>
  <tr><td>14</td><td>/reports hub accessible to operators; all routes locked</td><td><span class="badge-medium">Medium</span></td><td>UX dead-end</td></tr>
  <tr><td>15</td><td>datetime.now() vs _utcnow() in report date labels</td><td><span class="badge-medium">Medium</span></td><td>Timezone bug</td></tr>
  <tr><td>16</td><td>generate_stock_sheet.py has hardcoded master data</td><td><span class="badge-medium">Medium</span></td><td>Maintenance burden</td></tr>
  <tr><td>17</td><td>Imports inside route functions</td><td><span class="badge-medium">Medium</span></td><td>Code quality</td></tr>
  <tr><td>18</td><td>Context processor DB query on every render</td><td><span class="badge-medium">Medium</span></td><td>Performance</td></tr>
  <tr><td>19</td><td>PDF export route missing @role_required</td><td><span class="badge-medium">Medium</span></td><td>Access control gap</td></tr>
  <tr><td>20</td><td>Dead JS functions never called</td><td><span class="badge-medium">Medium</span></td><td>Code quality</td></tr>
  <tr><td>21</td><td>console.log in production JavaScript</td><td><span class="badge-low">Low</span></td><td>Info leak</td></tr>
  <tr><td>22</td><td>nul artifact file in project root</td><td><span class="badge-low">Low</span></td><td>Cleanup</td></tr>
  <tr><td>23</td><td>No favicon</td><td><span class="badge-low">Low</span></td><td>UX</td></tr>
  <tr><td>24</td><td>Password minimum is 6 characters</td><td><span class="badge-low">Low</span></td><td>Security posture</td></tr>
  <tr><td>25</td><td>Logins not written to AuditLog</td><td><span class="badge-low">Low</span></td><td>Compliance gap</td></tr>
</table>

</body>
</html>
"""

def main():
    out_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "Quickpack_System_Review.pdf")
    with open(out_path, "wb") as f:
        result = pisa.CreatePDF(HTML, dest=f)
    if result.err:
        print(f"ERROR: PDF generation failed with {result.err} error(s).")
    else:
        print(f"PDF generated: {out_path}")

if __name__ == "__main__":
    main()
