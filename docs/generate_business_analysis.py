"""
Quickpack Inventory Management System
Business Analysis & Solution Document — PDF Generator

Run from project root:
    python docs/generate_business_analysis.py

Output:
    docs/Quickpack_IMS_Business_Analysis.pdf
"""

import os
from datetime import date
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import cm, mm
from reportlab.lib.enums import TA_LEFT, TA_CENTER, TA_RIGHT, TA_JUSTIFY
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    PageBreak, HRFlowable, KeepTogether
)
from reportlab.platypus.flowables import HRFlowable

# ─── Brand colours ────────────────────────────────────────────────────────────
NAVY      = colors.HexColor("#1a2e4a")
AMBER     = colors.HexColor("#f59e0b")
LIGHT_BG  = colors.HexColor("#f8fafc")
MID_GREY  = colors.HexColor("#64748b")
DARK_GREY = colors.HexColor("#1e293b")
GREEN     = colors.HexColor("#16a34a")
RED       = colors.HexColor("#dc2626")
BLUE      = colors.HexColor("#2563eb")
TABLE_HDR = colors.HexColor("#1e3a5f")
TABLE_ALT = colors.HexColor("#f1f5f9")
WHITE     = colors.white
BLACK     = colors.black

PAGE_W, PAGE_H = A4
MARGIN = 2 * cm

OUTPUT = os.path.join(os.path.dirname(__file__), "Quickpack_IMS_Business_Analysis.pdf")

TODAY = date.today().strftime("%d %B %Y")


# ─── Page template ─────────────────────────────────────────────────────────────
def on_page(canvas, doc):
    canvas.saveState()
    w, h = A4

    # Header bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, h - 1.4 * cm, w, 1.4 * cm, fill=1, stroke=0)
    canvas.setFillColor(AMBER)
    canvas.rect(0, h - 1.5 * cm, w, 0.1 * cm, fill=1, stroke=0)

    canvas.setFont("Helvetica-Bold", 8)
    canvas.setFillColor(WHITE)
    canvas.drawString(MARGIN, h - 1.0 * cm, "QUICKPACK LIMITED — Inventory Management System")
    canvas.setFont("Helvetica", 8)
    canvas.setFillColor(AMBER)
    canvas.drawRightString(w - MARGIN, h - 1.0 * cm, "Business Analysis & Solution Document")

    # Footer bar
    canvas.setFillColor(NAVY)
    canvas.rect(0, 0, w, 1.2 * cm, fill=1, stroke=0)
    canvas.setFillColor(AMBER)
    canvas.rect(0, 1.2 * cm, w, 0.08 * cm, fill=1, stroke=0)

    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(WHITE)
    canvas.drawString(MARGIN, 0.42 * cm, f"Confidential — {TODAY}")
    canvas.drawCentredString(w / 2, 0.42 * cm, "Quickpack Limited — Internal Use Only")
    canvas.setFillColor(AMBER)
    canvas.drawRightString(w - MARGIN, 0.42 * cm, f"Page {doc.page}")

    canvas.restoreState()


def on_later_page(canvas, doc):
    on_page(canvas, doc)


# ─── Style sheet ───────────────────────────────────────────────────────────────
def build_styles():
    base = getSampleStyleSheet()

    styles = {
        "cover_title": ParagraphStyle(
            "cover_title",
            fontName="Helvetica-Bold",
            fontSize=28,
            textColor=WHITE,
            alignment=TA_CENTER,
            spaceAfter=8,
            leading=34,
        ),
        "cover_sub": ParagraphStyle(
            "cover_sub",
            fontName="Helvetica",
            fontSize=14,
            textColor=AMBER,
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "cover_meta": ParagraphStyle(
            "cover_meta",
            fontName="Helvetica",
            fontSize=10,
            textColor=colors.HexColor("#cbd5e1"),
            alignment=TA_CENTER,
            spaceAfter=4,
        ),
        "h1": ParagraphStyle(
            "h1",
            fontName="Helvetica-Bold",
            fontSize=18,
            textColor=NAVY,
            spaceBefore=20,
            spaceAfter=6,
            leading=22,
        ),
        "h2": ParagraphStyle(
            "h2",
            fontName="Helvetica-Bold",
            fontSize=13,
            textColor=NAVY,
            spaceBefore=14,
            spaceAfter=4,
            leading=17,
        ),
        "h3": ParagraphStyle(
            "h3",
            fontName="Helvetica-Bold",
            fontSize=11,
            textColor=DARK_GREY,
            spaceBefore=10,
            spaceAfter=3,
            leading=14,
        ),
        "body": ParagraphStyle(
            "body",
            fontName="Helvetica",
            fontSize=9.5,
            textColor=DARK_GREY,
            spaceBefore=3,
            spaceAfter=4,
            leading=14,
            alignment=TA_JUSTIFY,
        ),
        "bullet": ParagraphStyle(
            "bullet",
            fontName="Helvetica",
            fontSize=9.5,
            textColor=DARK_GREY,
            spaceBefore=2,
            spaceAfter=2,
            leading=13,
            leftIndent=14,
            bulletIndent=4,
        ),
        "bullet2": ParagraphStyle(
            "bullet2",
            fontName="Helvetica",
            fontSize=9,
            textColor=MID_GREY,
            spaceBefore=1,
            spaceAfter=1,
            leading=12,
            leftIndent=28,
            bulletIndent=16,
        ),
        "caption": ParagraphStyle(
            "caption",
            fontName="Helvetica-Oblique",
            fontSize=8.5,
            textColor=MID_GREY,
            alignment=TA_CENTER,
            spaceBefore=3,
            spaceAfter=8,
        ),
        "callout": ParagraphStyle(
            "callout",
            fontName="Helvetica",
            fontSize=9.5,
            textColor=NAVY,
            spaceBefore=4,
            spaceAfter=4,
            leading=14,
            leftIndent=10,
            rightIndent=10,
            alignment=TA_JUSTIFY,
        ),
        "toc_h1": ParagraphStyle(
            "toc_h1",
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=NAVY,
            spaceBefore=5,
            spaceAfter=2,
            leading=13,
        ),
        "toc_h2": ParagraphStyle(
            "toc_h2",
            fontName="Helvetica",
            fontSize=9.5,
            textColor=DARK_GREY,
            spaceBefore=2,
            spaceAfter=2,
            leading=13,
            leftIndent=14,
        ),
        "label": ParagraphStyle(
            "label",
            fontName="Helvetica-Bold",
            fontSize=9,
            textColor=NAVY,
        ),
        "cell": ParagraphStyle(
            "cell",
            fontName="Helvetica",
            fontSize=8.5,
            textColor=DARK_GREY,
            leading=12,
        ),
        "cell_b": ParagraphStyle(
            "cell_b",
            fontName="Helvetica-Bold",
            fontSize=8.5,
            textColor=DARK_GREY,
            leading=12,
        ),
        "section_tag": ParagraphStyle(
            "section_tag",
            fontName="Helvetica-Bold",
            fontSize=8,
            textColor=WHITE,
        ),
    }
    return styles


# ─── Helper builders ───────────────────────────────────────────────────────────
def rule(story, color=AMBER, thickness=1.5, space_before=6, space_after=10):
    story.append(Spacer(1, space_before))
    story.append(HRFlowable(width="100%", thickness=thickness, color=color, spaceAfter=space_after))


def section_heading(story, number, title, styles):
    story.append(Spacer(1, 6))
    rule(story, color=AMBER, thickness=2, space_before=4, space_after=0)
    p = Paragraph(f"{number}&nbsp;&nbsp;{title}", styles["h1"])
    story.append(p)
    rule(story, color=NAVY, thickness=0.5, space_before=2, space_after=8)


def sub_heading(story, title, styles):
    story.append(Spacer(1, 4))
    story.append(Paragraph(title, styles["h2"]))


def sub_sub_heading(story, title, styles):
    story.append(Paragraph(title, styles["h3"]))


def body(story, text, styles):
    story.append(Paragraph(text, styles["body"]))


def bullet(story, items, styles, level=1):
    s = styles["bullet"] if level == 1 else styles["bullet2"]
    for item in items:
        story.append(Paragraph(f"• &nbsp;{item}", s))


def callout_box(story, text, styles, bg=TABLE_ALT, border=AMBER):
    data = [[Paragraph(text, styles["callout"])]]
    tbl = Table(data, colWidths=[PAGE_W - 2 * MARGIN])
    tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, -1), bg),
        ("LEFTPADDING",  (0, 0), (-1, -1), 10),
        ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ("TOPPADDING",   (0, 0), (-1, -1), 8),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 8),
        ("BOX",          (0, 0), (-1, -1), 1.5, border),
        ("ROWBACKGROUNDS", (0, 0), (-1, -1), [bg]),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 6))


def kpi_table(story, items, styles):
    """items: list of (label, value, note) tuples, up to 4 per row."""
    row = []
    rows = []
    for label, value, note in items:
        cell = [
            Paragraph(value, ParagraphStyle("kv", fontName="Helvetica-Bold",
                fontSize=20, textColor=AMBER, alignment=TA_CENTER)),
            Paragraph(label, ParagraphStyle("kl", fontName="Helvetica-Bold",
                fontSize=8, textColor=NAVY, alignment=TA_CENTER)),
            Paragraph(note, ParagraphStyle("kn", fontName="Helvetica",
                fontSize=7.5, textColor=MID_GREY, alignment=TA_CENTER)),
        ]
        row.append(cell)
        if len(row) == 4:
            rows.append(row)
            row = []
    if row:
        while len(row) < 4:
            row.append([""])
        rows.append(row)

    col_w = (PAGE_W - 2 * MARGIN) / 4
    for r in rows:
        tbl = Table([r], colWidths=[col_w] * 4)
        tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), LIGHT_BG),
            ("BOX",         (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("INNERGRID",   (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
            ("TOPPADDING",  (0, 0), (-1, -1), 12),
            ("BOTTOMPADDING",(0,0), (-1, -1), 12),
            ("VALIGN",      (0, 0), (-1, -1), "MIDDLE"),
        ]))
        story.append(tbl)
        story.append(Spacer(1, 6))


def standard_table(story, headers, rows_data, styles, col_widths=None):
    available = PAGE_W - 2 * MARGIN
    if col_widths is None:
        col_widths = [available / len(headers)] * len(headers)

    hdr_cells = [Paragraph(h, ParagraphStyle(
        "th", fontName="Helvetica-Bold", fontSize=8.5,
        textColor=WHITE, leading=12)) for h in headers]

    data = [hdr_cells]
    for i, row in enumerate(rows_data):
        cells = []
        for cell_text in row:
            s = ParagraphStyle(
                "td", fontName="Helvetica", fontSize=8.5,
                textColor=DARK_GREY, leading=12)
            cells.append(Paragraph(str(cell_text), s))
        data.append(cells)

    tbl = Table(data, colWidths=col_widths, repeatRows=1)
    row_bg = [TABLE_ALT if i % 2 == 0 else WHITE for i in range(len(rows_data))]

    ts = TableStyle([
        ("BACKGROUND",   (0, 0), (-1, 0),  TABLE_HDR),
        ("ROWBACKGROUNDS",(0,1), (-1,-1), [TABLE_ALT, WHITE]),
        ("TOPPADDING",   (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING",(0, 0), (-1, -1), 5),
        ("LEFTPADDING",  (0, 0), (-1, -1), 6),
        ("RIGHTPADDING", (0, 0), (-1, -1), 6),
        ("GRID",         (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("LINEBELOW",    (0, 0), (-1, 0),  1.5, AMBER),
        ("VALIGN",       (0, 0), (-1, -1), "TOP"),
    ])
    tbl.setStyle(ts)
    story.append(tbl)
    story.append(Spacer(1, 8))


# ─── Cover page ────────────────────────────────────────────────────────────────
def build_cover(story, styles):
    story.append(Spacer(1, 3.5 * cm))

    # Navy cover block
    cover_data = [[
        Paragraph("QUICKPACK LIMITED", styles["cover_title"]),
    ]]
    cover_tbl = Table(cover_data, colWidths=[PAGE_W - 2 * MARGIN])
    cover_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), NAVY),
        ("TOPPADDING",    (0,0), (-1,-1), 24),
        ("BOTTOMPADDING", (0,0), (-1,-1), 8),
        ("LEFTPADDING",   (0,0), (-1,-1), 20),
        ("RIGHTPADDING",  (0,0), (-1,-1), 20),
    ]))
    story.append(cover_tbl)

    amber_bar = Table([[""]], colWidths=[PAGE_W - 2 * MARGIN])
    amber_bar.setStyle(TableStyle([
        ("BACKGROUND",    (0,0),(-1,-1), AMBER),
        ("TOPPADDING",    (0,0),(-1,-1), 4),
        ("BOTTOMPADDING", (0,0),(-1,-1), 4),
    ]))
    story.append(amber_bar)

    sub_data = [[
        Paragraph("Inventory Management System", styles["cover_sub"]),
    ]]
    sub_tbl = Table(sub_data, colWidths=[PAGE_W - 2 * MARGIN])
    sub_tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0,0), (-1,-1), NAVY),
        ("TOPPADDING",    (0,0), (-1,-1), 6),
        ("BOTTOMPADDING", (0,0), (-1,-1), 30),
        ("LEFTPADDING",   (0,0), (-1,-1), 20),
        ("RIGHTPADDING",  (0,0), (-1,-1), 20),
    ]))
    story.append(sub_tbl)

    story.append(Spacer(1, 0.8 * cm))

    story.append(Paragraph("Business Analysis &amp; Solution Document", ParagraphStyle(
        "doc_type", fontName="Helvetica-Bold", fontSize=16,
        textColor=NAVY, alignment=TA_CENTER, spaceAfter=6)))

    story.append(Paragraph("Enterprise &amp; Commercial Productisation Blueprint", ParagraphStyle(
        "doc_sub", fontName="Helvetica-Oblique", fontSize=11,
        textColor=MID_GREY, alignment=TA_CENTER, spaceAfter=20)))

    story.append(Spacer(1, 1 * cm))

    meta = [
        ["Document Date:",     TODAY],
        ["Version:",           "1.0"],
        ["Classification:",    "Confidential"],
        ["Prepared by:",       "Enterprise Business Analysis Team"],
        ["Purpose:",           "Current-state analysis & product roadmap for commercialisation"],
    ]
    meta_tbl = Table(meta, colWidths=[4.5 * cm, PAGE_W - 2 * MARGIN - 4.5 * cm])
    meta_tbl.setStyle(TableStyle([
        ("FONTNAME",      (0,0), (0,-1), "Helvetica-Bold"),
        ("FONTNAME",      (1,0), (1,-1), "Helvetica"),
        ("FONTSIZE",      (0,0), (-1,-1), 9.5),
        ("TEXTCOLOR",     (0,0), (0,-1), NAVY),
        ("TEXTCOLOR",     (1,0), (1,-1), DARK_GREY),
        ("TOPPADDING",    (0,0), (-1,-1), 4),
        ("BOTTOMPADDING", (0,0), (-1,-1), 4),
        ("LINEBELOW",     (0,-1), (-1,-1), 0.5, AMBER),
    ]))
    story.append(meta_tbl)

    story.append(PageBreak())


# ─── Table of Contents ─────────────────────────────────────────────────────────
def build_toc(story, styles):
    section_heading(story, "", "Table of Contents", styles)

    toc = [
        ("1", "Executive Summary", []),
        ("2", "Business Overview & Context", [
            "2.1  Company Background",
            "2.2  The Problem Being Solved",
            "2.3  Current System Users",
        ]),
        ("3", "System Architecture", [
            "3.1  Technology Stack",
            "3.2  Application Layers",
            "3.3  Data Architecture",
            "3.4  Deployment & Infrastructure",
        ]),
        ("4", "Core Features & Functionality", [
            "4.1  Reel Lifecycle Management",
            "4.2  Approval Workflows",
            "4.3  Master Data Management",
            "4.4  Stock Reporting & Exports",
            "4.5  Audit Trail & Compliance",
            "4.6  Notification System",
        ]),
        ("5", "User Roles & Permissions", []),
        ("6", "Data Models & Relationships", []),
        ("7", "Business Processes & Workflows", [
            "7.1  Goods Receipt Process",
            "7.2  Production Send & Return Process",
            "7.3  Operator Approval Workflow",
            "7.4  Master Data Suggestion Workflow",
        ]),
        ("8", "Security & Compliance", []),
        ("9", "Reporting Capabilities", []),
        ("10", "Current Limitations & Gap Analysis", []),
        ("11", "Product Opportunity Assessment", [
            "11.1  Market Positioning",
            "11.2  Target Customer Profiles",
            "11.3  Feature Gap → Commercial Feature Map",
        ]),
        ("12", "Recommended Product Roadmap", [
            "12.1  Phase 1 — Productisation Foundation (0–3 months)",
            "12.2  Phase 2 — Commercial Features (3–6 months)",
            "12.3  Phase 3 — Scale & Integrations (6–12 months)",
        ]),
        ("13", "Technical Debt & Refactoring Priorities", []),
        ("14", "Appendix — Glossary", []),
    ]

    for num, title, subs in toc:
        story.append(Paragraph(f"{num}&nbsp;&nbsp;&nbsp;{title}", styles["toc_h1"]))
        for sub in subs:
            story.append(Paragraph(sub, styles["toc_h2"]))
        story.append(Spacer(1, 3))

    story.append(PageBreak())


# ─── Section 1: Executive Summary ─────────────────────────────────────────────
def build_s1(story, styles):
    section_heading(story, "1", "Executive Summary", styles)

    body(story, """
    This document provides a comprehensive business analysis of the Quickpack Limited Inventory Management System (IMS) —
    a purpose-built Flask web application that digitised and replaced a manual, spreadsheet-based inventory tracking
    workflow for a paper and board manufacturing / distribution operation. It has been prepared as a foundational
    artefact to support the productisation of the system into a commercially viable, multi-tenant SaaS offering
    suitable for sale to similar businesses across the packaging, paper, printing, and manufacturing sectors.
    """, styles)

    story.append(Spacer(1, 6))
    kpi_table(story, [
        ("Database Models", "10", "Core domain entities"),
        ("Application Routes", "60+", "HTTP endpoints"),
        ("User Roles", "4", "Admin / Manager / Operator / Viewer"),
        ("Report Types", "6", "Daily, Monthly, Stock, Vendor, Production, Audit"),
    ], styles)

    body(story, """
    The system successfully addresses the core pain points of the business: manual stock discrepancies,
    lack of accountability, absence of an audit trail, and an inability to produce timely stock reports.
    It introduces a role-based, workflow-driven approach to reel inventory management — tracking every paper reel
    from receipt through production consumption with full weight accountability.
    """, styles)

    callout_box(story, """
    <b>Strategic Opportunity:</b> The Quickpack IMS contains a production-proven, domain-validated core that
    directly maps to the needs of hundreds of paper, packaging, and converting businesses that still rely on
    spreadsheets or outdated ERP modules. With targeted productisation work, this system can be repositioned as
    a lightweight, affordable, industry-specific inventory SaaS product commanding a subscription price point
    of USD 200–1,500/month per site.
    """, styles)

    body(story, """
    This document covers the current-state architecture, all functional capabilities, identified gaps, and a
    phased product roadmap. It is intended to be read by: the business owner / founder considering commercialisation,
    a technical co-founder or lead engineer tasked with the rebuild, and potential investors or product partners
    evaluating the opportunity.
    """, styles)

    story.append(PageBreak())


# ─── Section 2: Business Overview ─────────────────────────────────────────────
def build_s2(story, styles):
    section_heading(story, "2", "Business Overview & Context", styles)

    sub_heading(story, "2.1  Company Background", styles)
    body(story, """
    Quickpack Limited is a warehouse and manufacturing operation handling bulk paper and board reels
    (raw material for packaging, printing, or converting). The business receives large paper reels from
    multiple vendors, stores them in inventory, and dispatches them to production machines.
    Accurate tracking of reel weights — both initial receipt weight and post-production weight consumed —
    is essential for cost accounting, stock valuation, and vendor reconciliation.
    """, styles)

    sub_heading(story, "2.2  The Problem Being Solved", styles)
    body(story, """
    Prior to this system, inventory management was conducted using shared Microsoft Excel spreadsheets.
    This approach introduced the following critical business problems:
    """, styles)

    bullet(story, [
        "<b>Stock inaccuracies:</b> No controlled process for updating weights after partial consumption; figures drifted over time.",
        "<b>Zero accountability:</b> No record of who made a change, when, or why — edits silently overwrote history.",
        "<b>No approval controls:</b> Any staff member could enter, modify, or delete records without authorisation.",
        "<b>Manual reporting:</b> Producing the daily stock sheet required manual pivot table work in Excel; prone to error.",
        "<b>Vendor reconciliation:</b> Impossible to quickly report on what was received from a specific vendor in a given period.",
        "<b>Production tracking:</b> No visibility into which reels were on which machine, or how much material had been consumed.",
        "<b>No reel-level traceability:</b> Reels were tracked at aggregate level only; individual reel history was unavailable.",
    ], styles)

    sub_heading(story, "2.3  Current System Users", styles)
    body(story, """
    The system is currently used by warehouse and production staff at a single site.
    The user population is structured around four distinct operational roles:
    """, styles)

    standard_table(story,
        ["Role", "Typical User", "Primary Responsibilities", "System Access Level"],
        [
            ["Administrator", "IT / System Owner", "User management, system configuration, full data access", "Unrestricted"],
            ["Manager", "Warehouse / Production Manager", "Approve/reject entries, run all reports, oversee stock", "Elevated — all records"],
            ["Operator", "Warehouse Staff", "Log incoming reels, send/return from production, suggest master data", "Own records + pending workflow"],
            ["Viewer", "Finance / Directors", "Read-only access to stock levels and reports", "Read-only"],
        ],
        styles,
        col_widths=[3.2 * cm, 3.8 * cm, 6.5 * cm, 3.5 * cm]
    )

    story.append(PageBreak())


# ─── Section 3: System Architecture ───────────────────────────────────────────
def build_s3(story, styles):
    section_heading(story, "3", "System Architecture", styles)

    sub_heading(story, "3.1  Technology Stack", styles)

    standard_table(story,
        ["Layer", "Technology", "Version", "Notes"],
        [
            ["Web Framework",  "Python / Flask",          "3.0.0",    "Lightweight, server-rendered MVC"],
            ["Templating",     "Jinja2",                   "Built-in", "HTML templates with role-based rendering"],
            ["ORM",            "SQLAlchemy + Flask-SQLAlchemy", "2.0 / 3.1", "Full ORM with migration support"],
            ["Database",       "SQLite",                   "3.x",      "Single-file; migrateable to PostgreSQL/MySQL"],
            ["Migrations",     "Flask-Migrate (Alembic)",  "4.0.7",    "Schema versioning & incremental upgrades"],
            ["Auth Security",  "Werkzeug",                 "3.0.1",    "PBKDF2 password hashing"],
            ["CSRF Protection","Flask-WTF",                "1.2.1",    "Token-based form protection"],
            ["Rate Limiting",  "Flask-Limiter",            "3.5.0",    "Brute-force login protection (5/min)"],
            ["Excel Export",   "openpyxl",                 "3.1.5",    "Read/write .xlsx files"],
            ["PDF Export",     "xhtml2pdf",                "0.2.14",   "HTML-to-PDF for stock reports"],
            ["WSGI Server",    "Cheroot",                  "10.0.0",   "Production server with optional SSL"],
            ["Frontend",       "HTML + CSS + Vanilla JS",  "—",        "Bootstrap 5, Chart.js (CDN), no SPA framework"],
            ["Environment",    "python-dotenv",            "1.0.0",    "12-factor app config via .env"],
        ],
        styles,
        col_widths=[3.5 * cm, 5.0 * cm, 2.5 * cm, 6.0 * cm]
    )

    sub_heading(story, "3.2  Application Layers", styles)
    body(story, "The system follows a layered, server-rendered architecture:", styles)
    bullet(story, [
        "<b>Presentation Layer:</b> Jinja2 templates extending a single base.html master layout; Bootstrap 5 responsive grid; Chart.js for in-page analytics visualisation.",
        "<b>Application Layer:</b> Flask routes (all in app.py) serving as both controller and service layer. Business logic, validation, and role checks are co-located with routes.",
        "<b>Data Access Layer:</b> SQLAlchemy ORM models with direct session management. Export logic separated into generate_stock_sheet.py.",
        "<b>Infrastructure Layer:</b> Cheroot WSGI server with SSL detection. Startup managed via start_server.bat (Windows). Environment config via .env.",
    ], styles)

    callout_box(story, """
    <b>Architecture Note:</b> The current architecture is monolithic by design — appropriate for a single-site,
    low-concurrency deployment. For productisation, the application layer should be separated into distinct service
    modules (Blueprint-per-domain) and the data layer upgraded to PostgreSQL with schema-per-tenant multi-tenancy.
    The frontend should remain server-rendered (or adopt HTMX) to preserve simplicity.
    """, styles)

    sub_heading(story, "3.3  Data Architecture", styles)
    body(story, """
    The database contains 10 primary models organised around the central <b>Reel</b> entity.
    The schema uses a star-schema-adjacent design where the Reel model references four dimension tables
    (Vendor, MaterialType, GSMGrade, Machine) and generates movement history via the ReelMovement fact table.
    """, styles)

    standard_table(story,
        ["Model", "Type", "Record Count (Est.)", "Description"],
        [
            ["Reel",              "Core entity",     "Thousands",    "Individual paper reel with full lifecycle state"],
            ["ReelMovement",      "Fact / event log","10× reels",    "Immutable event record per reel state transition"],
            ["AuditLog",          "Audit table",     "All changes",  "Full field-level change log (old/new JSON)"],
            ["User",              "Auth entity",     "5–50",         "Staff accounts with role and active flag"],
            ["Vendor",            "Dimension",       "10–50",        "Supplier master data"],
            ["MaterialType",      "Dimension",       "5–20",         "Paper type classification"],
            ["GSMGrade",          "Dimension",       "10–30",        "Grammage (GSM) grades"],
            ["Machine",           "Dimension",       "5–20",         "Production machine / line records"],
            ["Notification",      "Messaging",       "High volume",  "In-app user notifications"],
            ["PendingMasterData", "Workflow",        "Low volume",   "Operator-submitted master data suggestions"],
        ],
        styles,
        col_widths=[3.8 * cm, 3.0 * cm, 3.0 * cm, 7.2 * cm]
    )

    sub_heading(story, "3.4  Deployment & Infrastructure", styles)
    body(story, """
    The current deployment is designed for a single Windows server on a local area network (LAN).
    Key deployment characteristics:
    """, styles)
    bullet(story, [
        "<b>Server:</b> Cheroot WSGI server running on Python 3.x; configurable host/port via .env",
        "<b>SSL:</b> Auto-detected — if cert.pem + key.pem are present, HTTPS is enabled automatically",
        "<b>Startup:</b> start_server.bat activates the virtualenv, validates dependencies, and launches wsgi.py",
        "<b>Database:</b> SQLite file at instance/inventory.db — single-file, no separate DB server required",
        "<b>Network Access:</b> Accessible on LAN via server IP; no external internet exposure in current form",
        "<b>Backups:</b> Manual — the SQLite file can be copied; no automated backup in current scope",
    ], styles)

    story.append(PageBreak())


# ─── Section 4: Core Features ──────────────────────────────────────────────────
def build_s4(story, styles):
    section_heading(story, "4", "Core Features & Functionality", styles)

    sub_heading(story, "4.1  Reel Lifecycle Management", styles)
    body(story, """
    The central feature of the system is individual reel tracking across its complete operational lifecycle.
    Each reel is uniquely identified by a Reel ID Number and moves through the following states:
    """, styles)

    standard_table(story,
        ["Status", "Meaning", "Who Sets It", "Next Valid States"],
        [
            ["PENDING_APPROVAL",       "New reel submitted by operator awaiting review", "Operator (auto)", "IN_INVENTORY, REJECTED, NEEDS_REVISION"],
            ["IN_INVENTORY",           "Reel is on-hand in the warehouse",               "Admin/Manager (approve)", "IN_PRODUCTION (direct or pending)"],
            ["PENDING_SEND_PRODUCTION","Operator-initiated production send awaiting approval", "Operator (auto)", "IN_PRODUCTION, IN_INVENTORY (rejected)"],
            ["IN_PRODUCTION",          "Reel currently on a production machine",          "Admin/Manager (approve)", "PENDING_RETURN, IN_INVENTORY, CONSUMED"],
            ["PENDING_RETURN",         "Operator-initiated return awaiting approval",     "Operator (auto)", "IN_INVENTORY, CONSUMED"],
            ["IN_INVENTORY (returned)","Reel returned with weight used recorded",         "Admin/Manager (approve)", "IN_PRODUCTION, CONSUMED"],
            ["CONSUMED",               "Reel fully used up in production",                "Admin/Manager (approve)", "Terminal state"],
            ["NEEDS_REVISION",         "Manager returned to operator for correction",     "Manager",        "PENDING_APPROVAL (re-submitted)"],
            ["REJECTED",               "Entry rejected with reason",                      "Manager/Admin",  "Terminal state (visible to operator)"],
        ],
        styles,
        col_widths=[3.8 * cm, 4.5 * cm, 3.2 * cm, 5.5 * cm]
    )

    sub_heading(story, "4.2  Approval Workflows", styles)
    body(story, """
    A multi-stage approval workflow governs operator-originated transactions.
    This ensures segregation of duties and maintains data integrity without preventing
    operators from initiating their work:
    """, styles)
    bullet(story, [
        "<b>New Reel Entry:</b> Operator submits → PENDING_APPROVAL → Manager reviews → Approved (live inventory) or Rejected or Needs Revision",
        "<b>Send to Production:</b> Operator initiates → PENDING_SEND → Manager approves → IN_PRODUCTION or rejects → back to IN_INVENTORY",
        "<b>Return from Production:</b> Operator enters weight used → PENDING_RETURN → Manager approves → IN_INVENTORY or CONSUMED",
        "<b>Operator Edit Limits:</b> Operators may edit a pending reel once before submission; post-approval edits are locked unless manager revisits",
        "<b>Admin/Manager Direct Actions:</b> All admin/manager-originated transactions bypass approval and take effect immediately",
    ], styles)

    sub_heading(story, "4.3  Master Data Management", styles)
    body(story, """
    The system manages four categories of master data — Vendors, Material Types, GSM Grades, and Reel Widths —
    with a controlled suggestion workflow for operators:
    """, styles)
    bullet(story, [
        "Admins/Managers can create, edit, activate, and deactivate master data records directly",
        "Operators can submit suggestions for new master data entries via a dedicated form",
        "Suggestions are routed to the approvals hub; Managers/Admins approve or reject with reason",
        "Approved suggestions automatically create the live master data record",
        "Reel entry forms show pending suggestions inline so operators can use them before formal approval",
    ], styles)

    sub_heading(story, "4.4  Stock Reporting & Exports", styles)
    body(story, """
    A pivot-table stock report is the primary operational output of the system, replacing the manual
    daily Excel stock sheet that the system was built to automate:
    """, styles)
    bullet(story, [
        "<b>Pivot dimensions:</b> Material Type × GSM Grade × Vendor × Reel Width",
        "<b>Metric:</b> Total current weight (kg) in inventory at the selected date/month",
        "<b>Historical snapshots:</b> Month-end inventory can be reconstructed from movement history",
        "<b>Comparison:</b> Side-by-side comparison to the previous month",
        "<b>Export to Excel:</b> Formatted .xlsx with styled headers matching the Quickpack stock sheet template",
        "<b>Export to PDF:</b> Print-ready PDF version of the stock report",
        "<b>Role restrictions:</b> Operators see a limited view; Managers/Admins see full filters",
    ], styles)

    sub_heading(story, "4.5  Audit Trail & Compliance", styles)
    body(story, """
    Every data change in the system is recorded in two complementary audit mechanisms:
    """, styles)
    bullet(story, [
        "<b>AuditLog table:</b> Field-level change log recording who, what, when, old value (JSON), and new value (JSON) for every CREATE/UPDATE/DELETE/APPROVE action across all major tables",
        "<b>ReelMovement table:</b> Immutable movement event log per reel recording weight-before, weight-after, performer, timestamp, machine, and movement type — providing a complete weight accountability chain for every reel",
        "<b>Edit reason tracking:</b> When a reel record is edited, an edit reason is required and stored",
        "<b>Operator edit count:</b> System tracks how many times an operator has edited a pending reel (limit enforced)",
        "<b>Audit report:</b> Admin/Manager-accessible report showing all AuditLog entries with filters by date, user, table, and action type",
    ], styles)

    sub_heading(story, "4.6  Notification System", styles)
    body(story, """
    An in-app notification system keeps users informed of workflow events without requiring email:
    """, styles)
    bullet(story, [
        "Notification bell in the header shows unread count (updated via AJAX polling every 60 seconds)",
        "Notification types: reel_approved, reel_rejected, reel_revisit, master_pending, and others",
        "Full notification centre with pagination (20 per page) and mark-all-read action",
        "Notifications are scoped to the receiving user; operators notified of approvals/rejections on their entries",
    ], styles)

    story.append(PageBreak())


# ─── Section 5: User Roles ─────────────────────────────────────────────────────
def build_s5(story, styles):
    section_heading(story, "5", "User Roles & Permissions", styles)

    body(story, """
    Role-based access control (RBAC) is enforced at every level: route decorators,
    row-level data ownership checks, template rendering guards, and session synchronisation
    from the database on each request.
    """, styles)

    standard_table(story,
        ["Capability", "Admin", "Manager", "Operator", "Viewer"],
        [
            ["View Dashboard (charts & stats)",          "✓", "—", "—", "—"],
            ["View reel list (all statuses)",            "✓", "✓", "Own + pending", "✓ (limited)"],
            ["Add new reel (direct to inventory)",       "✓", "✓", "Via approval", "—"],
            ["Edit reel",                                "✓", "✓ (≤7 days)", "Own + pending (once)", "—"],
            ["Delete reel",                              "✓", "—", "—", "—"],
            ["Approve / Reject reels",                   "✓", "✓", "—", "—"],
            ["Revisit (send back to operator)",          "✓", "✓", "—", "—"],
            ["Send to Production (direct)",              "✓", "✓", "Via approval", "—"],
            ["Return from Production (direct)",          "✓", "✓", "Via approval", "—"],
            ["Bulk upload via Excel",                    "✓", "✓", "✓ (pending)", "—"],
            ["Manage Vendors / Material Types / Grades", "✓", "✓", "Suggest only", "—"],
            ["Manage Machines",                          "✓", "✓", "—", "—"],
            ["Approve master data suggestions",          "✓", "✓", "—", "—"],
            ["Manage Users",                             "✓", "—", "—", "—"],
            ["View Daily / Monthly Reports",             "✓", "✓", "—", "—"],
            ["View Audit Trail",                         "✓", "✓", "—", "—"],
            ["View Vendor / Production Reports",         "✓", "✓", "—", "—"],
            ["View Stock Report",                        "✓", "✓", "Limited view", "✓"],
            ["Export Stock to Excel / PDF",              "✓", "✓", "—", "—"],
            ["View Notifications",                       "✓", "✓", "✓", "✓"],
        ],
        styles,
        col_widths=[7.8 * cm, 1.8 * cm, 2.0 * cm, 2.8 * cm, 2.6 * cm]
    )

    body(story, """
    The permission model is enforced server-side at every entry point.
    Disabling JavaScript or directly accessing a URL does not bypass role checks —
    all access control logic runs on the server before any data is returned.
    """, styles)

    story.append(PageBreak())


# ─── Section 6: Data Models ────────────────────────────────────────────────────
def build_s6(story, styles):
    section_heading(story, "6", "Data Models & Relationships", styles)

    body(story, """
    The following table describes every database model, its purpose, key fields,
    and the business rule it enforces. The Reel model is the central entity around which
    all other models orbit.
    """, styles)

    standard_table(story,
        ["Model", "Purpose", "Key Fields", "Relationships"],
        [
            ["User",
             "Staff accounts and authentication",
             "username, password_hash, role, is_active, last_login",
             "→ entries, audit_logs, movements, notifications, suggestions"],
            ["Reel",
             "Individual paper reel with lifecycle state",
             "reel_id_number, vendor, material_type, grade, reel_width, initial_weight, current_weight, status, invoice_number, date_received",
             "→ vendor, material_type, grade, machine, movements"],
            ["ReelMovement",
             "Immutable event log per reel state change",
             "reel_id, movement_type, weight_before, weight_after, weight_used, machine_id, performed_by, timestamp",
             "→ reel, machine, user"],
            ["AuditLog",
             "Field-level change log for all entities",
             "user_id, action (CREATE/UPDATE/DELETE/APPROVE), table_name, record_id, old_value (JSON), new_value (JSON), description",
             "→ user"],
            ["Vendor",
             "Supplier/vendor master data",
             "name, description, is_active",
             "→ reels"],
            ["MaterialType",
             "Paper/board type classification",
             "name, description, is_active",
             "→ reels"],
            ["GSMGrade",
             "Grammage grade (g/m²) definition",
             "name, gsm_value, description, is_active",
             "→ reels"],
            ["Machine",
             "Production machine / line definition",
             "name, line_number, capacity, is_active",
             "→ reels (current_machine), movements"],
            ["Notification",
             "In-app workflow notifications per user",
             "user_id, title, message, notif_type, related_id, is_read",
             "→ user"],
            ["PendingMasterData",
             "Operator-submitted master data suggestions",
             "data_type (vendor/material_type/grade/reel_width), name, gsm_value, status, submitted_by, reviewed_by, reviewed_at",
             "→ submitter (user), reviewer (user)"],
        ],
        styles,
        col_widths=[3.0 * cm, 4.2 * cm, 5.5 * cm, 4.3 * cm]
    )

    callout_box(story, """
    <b>Data Integrity Note:</b> All timestamp fields use UTC via a centralised _utcnow() helper to ensure
    consistent timezone handling. All models include created_at timestamps; the Reel and MaterialEntry models
    additionally track updated_at. The database is SQLite in the current deployment but SQLAlchemy's abstraction
    layer means migration to PostgreSQL requires only a connection string change.
    """, styles)

    story.append(PageBreak())


# ─── Section 7: Business Processes ────────────────────────────────────────────
def build_s7(story, styles):
    section_heading(story, "7", "Business Processes & Workflows", styles)

    sub_heading(story, "7.1  Goods Receipt Process", styles)
    body(story, "When paper reels are received from a vendor, the following process is executed:", styles)

    steps_admin = [
        ["Step", "Actor", "Action", "System Response"],
        ["1", "Operator / Manager", "Open Add Reel form", "Form loads with active vendors, material types, grades, and reel widths"],
        ["2", "Operator / Manager", "Enter reel data: ID, vendor, material type, grade, width, initial weight, invoice number, date received", "Client-side validation; form submission"],
        ["3a (Operator)", "System", "Status set to PENDING_APPROVAL; ReelMovement(received) logged", "Notification sent to all Managers/Admins; reel appears in approvals queue"],
        ["3b (Manager/Admin)", "System", "Status set to IN_INVENTORY; ReelMovement(received) logged", "Reel immediately available in stock"],
        ["4 (if 3a)", "Manager/Admin", "Review in Approvals Hub; Approve, Reject, or Revisit", "If approved: IN_INVENTORY; if rejected: REJECTED with reason; if revisit: NEEDS_REVISION"],
        ["5 (if rejected)", "Operator", "View rejection reason in Rejected Reels page", "Operator notified; reel removed from active stock"],
    ]

    tbl = Table(steps_admin, colWidths=[1.5*cm, 3.0*cm, 5.5*cm, 7.0*cm])
    tbl.setStyle(TableStyle([
        ("BACKGROUND",    (0, 0), (-1, 0),  TABLE_HDR),
        ("ROWBACKGROUNDS",(0, 1), (-1, -1), [TABLE_ALT, WHITE]),
        ("FONTNAME",      (0, 0), (-1, 0),  "Helvetica-Bold"),
        ("FONTNAME",      (0, 1), (-1, -1), "Helvetica"),
        ("FONTSIZE",      (0, 0), (-1, -1), 8.5),
        ("TEXTCOLOR",     (0, 0), (-1, 0),  WHITE),
        ("TEXTCOLOR",     (0, 1), (-1, -1), DARK_GREY),
        ("TOPPADDING",    (0, 0), (-1, -1), 5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
        ("LEFTPADDING",   (0, 0), (-1, -1), 6),
        ("RIGHTPADDING",  (0, 0), (-1, -1), 6),
        ("GRID",          (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
        ("LINEBELOW",     (0, 0), (-1, 0),  1.5, AMBER),
        ("VALIGN",        (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(tbl)
    story.append(Spacer(1, 8))

    sub_heading(story, "7.2  Production Send & Return Process", styles)
    body(story, """
    When a reel is sent to a production machine and subsequently returned (with or without full consumption):
    """, styles)
    bullet(story, [
        "<b>Send to Production:</b> Operator/Manager selects reel (filtered by vendor, material, grade, width) and target machine → system validates reel is IN_INVENTORY → status transitions to IN_PRODUCTION (direct for managers) or PENDING_SEND (for operators)",
        "<b>Weight snapshot:</b> ReelMovement(sent_to_production) recorded with weight_before = current_weight; weight_after = current_weight (no weight change on send)",
        "<b>Return from Production:</b> Operator/Manager selects in-production reel, enters weight_used → system calculates current_weight = current_weight - weight_used → if current_weight ≤ 0 status becomes CONSUMED, else IN_INVENTORY",
        "<b>Return weight validation:</b> System prevents weight_used > current_weight (cannot consume more than available)",
        "<b>ReelMovement(returned):</b> Logged with weight_before, weight_after, weight_used, machine, performer, timestamp",
    ], styles)

    sub_heading(story, "7.3  Operator Approval Workflow", styles)
    body(story, """
    The approval workflow implements segregation of duties for operator-originated transactions
    without preventing operators from doing their work. The key design principle is that
    operators record what happened; managers validate it before it becomes fact in the stock record.
    """, styles)
    bullet(story, [
        "Operators can submit entries freely — their work is queued, not blocked",
        "Pending entries are visible in the operator's view with a PENDING badge",
        "Operators receive notifications when their entries are approved, rejected, or sent for revision",
        "Rejected entries include a reason; the operator can see this in the Rejected Reels page",
        "Revisited entries (NEEDS_REVISION) can be edited once and re-submitted",
        "Edit count tracking prevents unlimited re-editing; managers see how many times an operator revised",
    ], styles)

    sub_heading(story, "7.4  Master Data Suggestion Workflow", styles)
    body(story, """
    When an operator encounters a vendor, material type, grade, or reel width not in the master data,
    they can submit a suggestion rather than being blocked:
    """, styles)
    bullet(story, [
        "Operator navigates to Suggest Master Data, selects type (vendor / material_type / grade / reel_width), enters name and description",
        "Suggestion saved as PendingMasterData with status=pending; notification sent to admins/managers",
        "Managers review in the Approvals Hub; approve creates the real master data record and notifies operator",
        "Operators can use pending suggestions immediately in the reel add/edit forms (shown as '(pending)' in dropdowns)",
        "Rejected suggestions include a reason; operator notified",
    ], styles)

    story.append(PageBreak())


# ─── Section 8: Security ───────────────────────────────────────────────────────
def build_s8(story, styles):
    section_heading(story, "8", "Security & Compliance", styles)

    body(story, """
    The system implements several layers of security appropriate for an internal business application
    on a trusted LAN. The following controls are in place:
    """, styles)

    standard_table(story,
        ["Control", "Implementation", "Coverage"],
        [
            ["Authentication",          "Session-based login with username/password; Werkzeug PBKDF2 password hashing (256-bit salt)", "All routes"],
            ["Authorisation (RBAC)",     "Role checks on every protected route via @role_required decorator; row-level ownership checks on edit operations", "All data mutations"],
            ["Session Security",         "HTTPOnly + SameSite=Lax cookies; 8-hour session timeout; role re-synced from DB on every request to catch deactivations", "All sessions"],
            ["CSRF Protection",          "Flask-WTF token validation on all POST/PUT/DELETE forms", "All state-changing requests"],
            ["Rate Limiting",            "Flask-Limiter: 5 requests/minute per IP on /login endpoint", "Login endpoint"],
            ["Password Policy",          "Minimum 6 characters enforced on user creation/edit", "User management"],
            ["Input Validation",         "Server-side validation on all form submissions; no raw SQL (ORM-only); parameterised queries via SQLAlchemy", "All form endpoints"],
            ["Secret Management",        "SECRET_KEY and all config loaded from .env; never committed to source control", "App config"],
            ["Transport Security",       "Optional HTTPS via auto-detected SSL certificates (cert.pem + key.pem); HTTP fallback for development", "Network layer"],
            ["Audit Accountability",     "Full field-level audit log; immutable movement history; edit reason required for reel edits", "All data changes"],
        ],
        styles,
        col_widths=[4.0 * cm, 8.5 * cm, 4.5 * cm]
    )

    callout_box(story, """
    <b>Security Gap for Productisation:</b> For a multi-tenant SaaS offering, the following controls should
    be added: multi-factor authentication (TOTP/email OTP), tenant data isolation at the database level
    (schema-per-tenant or row-level tenant_id), password complexity rules (12+ chars, mixed),
    account lockout after N failed attempts (vs. rate limiting only), and a structured penetration test
    before any public-facing deployment.
    """, styles)

    story.append(PageBreak())


# ─── Section 9: Reporting ──────────────────────────────────────────────────────
def build_s9(story, styles):
    section_heading(story, "9", "Reporting Capabilities", styles)

    body(story, """
    The system provides six distinct report types accessible from the Reports menu,
    plus the main Dashboard which provides at-a-glance operational metrics:
    """, styles)

    standard_table(story,
        ["Report", "Access", "Filters", "Key Outputs"],
        [
            ["Dashboard",
             "Admin only",
             "None (current day)",
             "Total reels in inventory, in production, consumed; total weight; daily utilisation chart (weight sent/used/% by day); monthly reels received chart (last 6 months)"],
            ["Daily Activity Report",
             "Admin, Manager",
             "Date range, vendor",
             "Reels received, sent to production, returned, consumed per day; weight totals; movement detail table"],
            ["Monthly Report",
             "Admin, Manager",
             "Month, vendor",
             "Monthly aggregate with daily breakdown; vendor filter; weight summary"],
            ["Overall Stock Report",
             "All roles (limited for operators)",
             "Month, material type, vendor, grade, width",
             "Pivot table: Material Type × GSM × Vendor × Width → weight (kg); comparison to previous month; export to Excel + PDF"],
            ["Vendor Report",
             "Admin, Manager",
             "Date range, vendor",
             "Reels received per vendor; weight received; reels sent to production; production weight; consumption analysis"],
            ["Production Report",
             "Admin, Manager",
             "Date range, machine",
             "Current in-production reels by machine; production history (sent/returned/consumed); total weight used per period"],
            ["Audit Trail",
             "Admin, Manager",
             "Date range, user, table, action",
             "Full field-level change log with before/after JSON; user and timestamp on every change"],
        ],
        styles,
        col_widths=[3.5 * cm, 2.8 * cm, 3.5 * cm, 7.2 * cm]
    )

    body(story, """
    The stock report is the most operationally critical output. It replaces the manual daily stock sheet
    and generates the same pivot table format (Material Type | GSM | Vendor | Reel Width) that operations
    staff were previously creating manually in Excel. The exported Excel file uses brand-styled headers,
    merged cells, and colour-coded rows matching the pre-existing Quickpack stock sheet template.
    """, styles)

    story.append(PageBreak())


# ─── Section 10: Gap Analysis ──────────────────────────────────────────────────
def build_s10(story, styles):
    section_heading(story, "10", "Current Limitations & Gap Analysis", styles)

    body(story, """
    The following gaps have been identified through analysis of the current system against
    the requirements of a commercially scalable, multi-tenant SaaS product.
    These gaps are classified by severity and effort.
    """, styles)

    standard_table(story,
        ["Gap", "Category", "Current State", "Impact", "Priority"],
        [
            ["Single-tenant architecture",    "Architecture", "Single SQLite file; no tenant isolation",             "Cannot serve multiple clients",            "Critical"],
            ["All business logic in app.py",  "Architecture", "4,000+ line monolith; no Blueprints",                "Unmaintainable at scale; hard to test",     "High"],
            ["No automated backups",          "Operations",   "Manual SQLite file copy",                            "Data loss risk; not enterprise-grade",      "High"],
            ["No email integration",          "Notifications","In-app only; no email on approvals/rejections",      "Staff miss notifications if not logged in",  "High"],
            ["SQLite database",               "Data",         "Single file, no concurrent writes",                  "Cannot support multiple simultaneous users reliably", "High"],
            ["No multi-factor auth",          "Security",     "Username/password only",                             "Insufficient for SaaS",                     "High"],
            ["No API layer",                  "Integration",  "No REST/GraphQL API exposed",                        "Cannot integrate with ERP, WMS, or mobile",  "High"],
            ["No mobile interface",           "UX",           "Desktop-optimised only",                             "Warehouse staff often work on tablets",     "Medium"],
            ["No barcode/QR scanning",        "UX",           "Manual reel ID entry",                               "Slow entry; transcription errors",          "Medium"],
            ["Password policy weak",          "Security",     "Minimum 6 characters",                               "Brute-force risk on SaaS",                  "Medium"],
            ["No unit/integration tests",     "Quality",      "No automated test suite",                            "Regressions hard to catch",                 "Medium"],
            ["Dashboard admin-only",          "Access",       "Managers have no dashboard",                         "Manager visibility gap",                    "Medium"],
            ["No tenant/site management",     "Commercial",   "No subscription, billing, or plan management",       "Cannot sell as SaaS without this",          "Critical"],
            ["No onboarding flow",            "Commercial",   "Manual setup required",                              "High friction for new customers",           "High"],
            ["No data export for all reports","UX",           "Only stock report exports; others screen-only",      "Reduces operational utility",               "Low"],
            ["AJAX polling (notification)",   "Performance",  "60-second polling; not real-time",                   "Stale notifications; server load at scale",  "Low"],
            ["MaterialEntry model (legacy)",  "Data",         "Legacy model from v1; unused in current UI",         "Dead code; schema pollution",               "Low"],
        ],
        styles,
        col_widths=[4.0 * cm, 2.8 * cm, 4.0 * cm, 3.8 * cm, 2.4 * cm]
    )

    story.append(PageBreak())


# ─── Section 11: Product Opportunity ──────────────────────────────────────────
def build_s11(story, styles):
    section_heading(story, "11", "Product Opportunity Assessment", styles)

    sub_heading(story, "11.1  Market Positioning", styles)
    body(story, """
    The Quickpack IMS occupies a clear market niche between generic inventory systems (too broad,
    no paper/reel-specific concepts) and full ERP systems (too expensive and complex for SME operators).
    This is a validated, domain-specific product with real production use. The opportunity is to
    productise it as an affordable, cloud-hosted, industry-specific SaaS targeting the following market:
    """, styles)
    bullet(story, [
        "<b>Primary:</b> Paper, board, and packaging converters receiving bulk reels from mills",
        "<b>Secondary:</b> Printing companies tracking substrate reels through press operations",
        "<b>Tertiary:</b> Corrugated board manufacturers tracking liner and fluting reels",
        "<b>Geography:</b> Initially English-speaking African markets (Kenya, South Africa, Ghana, Nigeria); expandable to SE Asia and Middle East",
    ], styles)

    sub_heading(story, "11.2  Target Customer Profiles", styles)
    standard_table(story,
        ["Segment", "Size", "Pain Point", "Willingness to Pay", "Sales Channel"],
        [
            ["Independent converters",     "5–50 staff",   "Spreadsheet chaos; stock errors; no accountability",     "USD 200–400/mo",    "Direct / founder-led"],
            ["Multi-site converters",      "50–500 staff",  "No single view across sites; manual reconciliation",     "USD 500–1,500/mo",  "Reseller / field sales"],
            ["Print-on-demand operators",  "10–100 staff",  "High material throughput; need accurate cost-per-job",   "USD 300–600/mo",    "Digital / partnerships"],
            ["Mill distribution agents",   "5–30 staff",    "Vendor accountability; customer delivery tracking",      "USD 200–500/mo",    "Direct"],
        ],
        styles,
        col_widths=[3.8 * cm, 2.5 * cm, 5.0 * cm, 2.8 * cm, 3.0 * cm]
    )

    sub_heading(story, "11.3  Feature Gap → Commercial Feature Map", styles)
    body(story, """
    The following table maps identified gaps to commercial features that would
    directly increase the product's market appeal and price point:
    """, styles)
    standard_table(story,
        ["Gap", "Commercial Feature", "Value Delivered", "Price Impact"],
        [
            ["No barcode scanning",        "Mobile barcode / QR scanner for reel intake",        "5× faster reel intake; zero transcription errors", "+30% retention"],
            ["No API layer",               "REST API + webhook events",                           "ERP integration; mobile app; customer portals",     "+tier uplift"],
            ["No email notifications",     "Email + WhatsApp alerts on approvals/rejections",     "Staff stay informed without being logged in",        "Base feature"],
            ["Single tenant only",         "Multi-tenant cloud SaaS with per-site isolation",     "Enables subscription model",                         "Entire SaaS revenue"],
            ["No mobile UI",               "PWA / responsive mobile interface for warehouse",     "Tablet/phone use on warehouse floor",                "+20% NPS"],
            ["No billing/subscription",    "Stripe-based subscription management",                "Self-serve sign-up and billing",                     "Revenue unlock"],
            ["Dashboard admin-only",       "Role-aware dashboard for all management users",        "Managers see live KPIs without admin access",        "Upgrade driver"],
            ["No data export on reports",  "PDF/Excel export on all 6 report types",              "Management reporting; finance reconciliation",        "Enterprise tier"],
            ["No label printing",          "Reel label generation (PDF/ZPL) for barcode labels",  "Close the intake loop with printed labels",           "+upsell"],
            ["No forecasting",             "Stock depletion alerts and reorder suggestions",       "Proactive purchasing; reduce stockout risk",          "Premium tier"],
        ],
        styles,
        col_widths=[3.8 * cm, 4.5 * cm, 4.5 * cm, 2.2 * cm]
    )

    story.append(PageBreak())


# ─── Section 12: Product Roadmap ──────────────────────────────────────────────
def build_s12(story, styles):
    section_heading(story, "12", "Recommended Product Roadmap", styles)

    callout_box(story, """
    <b>Guiding Principle:</b> The productisation roadmap is deliberately phased — start with the minimum
    viable product (multi-tenant foundation + current feature parity) and layer commercial and advanced
    features on top. Do not rebuild everything at once. The current system is production-proven;
    preserve the domain logic while upgrading the infrastructure.
    """, styles)

    sub_heading(story, "12.1  Phase 1 — Productisation Foundation (Months 1–3)", styles)
    body(story, "<b>Goal:</b> Deployable, multi-tenant, cloud-ready system with feature parity to current Quickpack deployment.", styles)
    standard_table(story,
        ["Item", "Description", "Effort", "Outcome"],
        [
            ["Refactor into Blueprints",    "Split app.py into domain Blueprints: auth, reels, production, master_data, reports, users, admin", "M", "Maintainable codebase"],
            ["PostgreSQL migration",        "Replace SQLite with PostgreSQL; add tenant_id FK to all data models; schema-per-tenant isolation",    "L", "Multi-tenancy ready"],
            ["Multi-tenant auth",           "Tenant registration, subdomain routing (co.quickpackims.com), tenant-scoped sessions",               "L", "SaaS foundation"],
            ["Email notifications",         "Flask-Mail / SendGrid integration for approval/rejection/revisit events",                             "S", "Operator experience"],
            ["Automated DB backups",        "Nightly pg_dump to S3/R2 with 30-day retention",                                                    "S", "Data safety"],
            ["Basic test suite",            "pytest integration tests for critical paths: auth, reel CRUD, approval workflow, stock calculation",   "M", "Regression safety"],
            ["Docker deployment",           "Dockerfile + docker-compose for one-command cloud deployment; Nginx reverse proxy",                   "M", "Cloud deployable"],
            ["MFA (TOTP)",                  "Time-based OTP via authenticator app on login; optional per tenant",                                  "M", "Security baseline"],
        ],
        styles,
        col_widths=[3.5 * cm, 7.0 * cm, 1.5 * cm, 5.0 * cm]
    )

    sub_heading(story, "12.2  Phase 2 — Commercial Features (Months 3–6)", styles)
    body(story, "<b>Goal:</b> Add features that justify the subscription price and enable self-serve sign-up.", styles)
    standard_table(story,
        ["Item", "Description", "Effort", "Outcome"],
        [
            ["Subscription billing",    "Stripe integration; plan tiers (Starter/Pro/Enterprise); in-app upgrade flow",            "L", "Revenue model"],
            ["Self-serve onboarding",   "Sign-up wizard: tenant details → first admin → master data seeding → invite team",        "M", "Reduced sales friction"],
            ["Mobile-responsive UI",    "Redesign key pages (add reel, send/return, approvals) for tablet/phone use",              "L", "Warehouse usability"],
            ["Barcode/QR scanning",     "Camera-based QR scan on reel intake (PWA API); print QR labels on receipt",              "L", "Intake speed + accuracy"],
            ["REST API (v1)",           "JSON API for core operations: list reels, get reel, create movement; API key auth",       "M", "Integration enablement"],
            ["Manager dashboard",       "Extend dashboard to Manager role; add pending approvals widget; daily summary",           "S", "Manager visibility"],
            ["Export all reports",      "Add PDF + Excel export to Daily, Monthly, Vendor, Production, Audit reports",             "M", "Finance/management use"],
            ["Webhooks",                "Configurable webhooks on reel approved, consumed, stock below threshold",                 "M", "ERP integration"],
        ],
        styles,
        col_widths=[3.5 * cm, 7.0 * cm, 1.5 * cm, 5.0 * cm]
    )

    sub_heading(story, "12.3  Phase 3 — Scale & Integrations (Months 6–12)", styles)
    body(story, "<b>Goal:</b> Enterprise-grade features that support larger customers and integration ecosystems.", styles)
    standard_table(story,
        ["Item", "Description", "Effort", "Outcome"],
        [
            ["Multi-site support",       "One tenant, multiple warehouse sites; site-level stock and reports; cross-site transfers",  "XL", "Enterprise customers"],
            ["Reel label printing",      "ZPL/PDF label generation for Zebra label printers; include QR, reel ID, grade, vendor",    "M",  "Closed intake loop"],
            ["Stock alerts",             "Configurable low-stock alerts by material type / grade; email + in-app",                    "M",  "Proactive purchasing"],
            ["Vendor portal (read-only)","Vendor-specific login to view their delivery history; no internal data exposed",            "L",  "Vendor relationship"],
            ["ERP integration (CSV/API)","Bi-directional sync with Sage, QuickBooks, or Odoo via CSV or API connector",              "XL", "Enterprise stickiness"],
            ["Analytics & BI",           "Monthly trends, consumption forecasting, cost-per-kg analysis, vendor benchmarking",       "L",  "Premium tier value"],
            ["White-labelling",          "Per-tenant branding (logo, colours, domain) for reseller channel",                         "M",  "Reseller programme"],
            ["Offline mode (PWA)",       "Service worker caching for offline reel intake; sync when reconnected",                    "XL", "Low-connectivity sites"],
        ],
        styles,
        col_widths=[3.5 * cm, 7.0 * cm, 1.5 * cm, 5.0 * cm]
    )

    story.append(PageBreak())


# ─── Section 13: Technical Debt ───────────────────────────────────────────────
def build_s13(story, styles):
    section_heading(story, "13", "Technical Debt & Refactoring Priorities", styles)

    body(story, """
    The following technical debt items should be addressed during productisation.
    They are ordered by the risk they pose to codebase maintainability and product velocity.
    """, styles)

    standard_table(story,
        ["Item", "Current State", "Recommended Action", "Risk If Deferred"],
        [
            ["Monolithic app.py (4,000+ lines)",
             "All routes, models, and business logic in one file",
             "Refactor into Flask Blueprints: one per domain (auth, reels, production, master_data, reports, admin)",
             "High — feature conflicts, merge hell, testing impossible"],
            ["Business logic in route handlers",
             "DB queries, calculations, and conditional logic embedded in route functions",
             "Extract service layer: ReelService, StockService, NotificationService",
             "Medium — hard to test; logic gets duplicated"],
            ["Legacy MaterialEntry model",
             "Unused model from v1 of the system still in schema",
             "Remove model + migration; clean up any orphaned foreign keys",
             "Low — schema clutter; confusion for new developers"],
            ["No automated test suite",
             "Zero automated tests",
             "Implement pytest: unit tests for service functions, integration tests for approval workflow + stock calculations",
             "High — regressions in refactoring will go undetected"],
            ["SQLite in production",
             "Single-writer SQLite file",
             "Migrate to PostgreSQL; use Alembic migration (already in place)",
             "High — write contention with >2 concurrent users"],
            ["AJAX notification polling",
             "Every 60 seconds browser polls /api/notifications/unread",
             "Replace with Server-Sent Events (SSE) or WebSocket for real-time push",
             "Low now; medium at scale (100+ users × 60s polls)"],
            ["Frontend Chart.js via CDN",
             "chart.js and bootstrap loaded from external CDN",
             "Bundle via npm/vite or serve locally; add subresource integrity (SRI) hashes",
             "Low — CDN outage breaks charts; SRI prevents supply-chain attacks"],
            ["No environment parity",
             "Development and production use same .env values",
             "Separate .env.development, .env.staging, .env.production; add CI/CD pipeline",
             "Medium — config drift causes production bugs"],
        ],
        styles,
        col_widths=[3.8 * cm, 4.0 * cm, 4.5 * cm, 4.7 * cm]
    )

    story.append(PageBreak())


# ─── Section 14: Glossary ──────────────────────────────────────────────────────
def build_s14(story, styles):
    section_heading(story, "14", "Appendix — Glossary", styles)

    terms = [
        ("Reel",              "A large roll of paper or board stock, identified by a unique Reel ID Number, received from a vendor."),
        ("GSM",               "Grams per Square Metre — the standard unit for paper/board weight/density. Also referred to as grammage."),
        ("Material Type",     "Classification of the paper/board product (e.g. Kraft Liner, Test Liner, Fluting, Brown Kraft)."),
        ("Grade",             "A specific GSM value or named quality grade within a material type."),
        ("Reel Width",        "The physical width of the reel in millimetres — a key dimension for machine compatibility."),
        ("Vendor",            "A supplier from whom paper reels are purchased or received."),
        ("Machine",           "A production machine or converting line onto which reels are loaded for processing."),
        ("Invoice Number",    "The delivery/invoice reference from the vendor — used for goods receipt reconciliation."),
        ("Initial Weight",    "The gross weight of the reel as received, recorded at intake in kilograms."),
        ("Current Weight",    "The remaining weight of the reel, updated after each production return. = Initial Weight − Total Weight Used."),
        ("Weight Used",       "The weight of material consumed during a production run, entered on return from production."),
        ("Movement",          "A recorded event in a reel's lifecycle: received, sent_to_production, returned_from_production, consumed."),
        ("Approval Workflow", "The multi-stage review process for operator-submitted entries: Pending → Approved/Rejected/Needs Revision."),
        ("RBAC",              "Role-Based Access Control — a security model where access permissions are assigned to roles, not individuals."),
        ("WSGI",              "Web Server Gateway Interface — Python standard for web server/application communication. Cheroot implements this."),
        ("ORM",               "Object-Relational Mapper — SQLAlchemy translates Python class operations into SQL database queries."),
        ("Audit Log",         "An immutable record of every data change: who changed what, when, and what the before/after values were."),
        ("Pivot Table",       "A summary table that aggregates data across multiple dimensions — used in the stock report."),
        ("SaaS",              "Software as a Service — a cloud-hosted, subscription-based software delivery model."),
        ("Multi-tenancy",     "A software architecture where a single application instance serves multiple isolated customer organisations (tenants)."),
        ("Blueprint",         "A Flask component for organising routes, templates, and static files into reusable modules."),
        ("Alembic",           "The database migration tool used by Flask-Migrate to version-control schema changes."),
    ]

    standard_table(story,
        ["Term", "Definition"],
        terms,
        styles,
        col_widths=[4.0 * cm, 13.0 * cm]
    )

    story.append(Spacer(1, 20))
    rule(story, color=AMBER, thickness=2)

    story.append(Paragraph(
        "End of Document — Quickpack Limited Inventory Management System — Business Analysis v1.0",
        ParagraphStyle("footer_note", fontName="Helvetica-Oblique",
            fontSize=9, textColor=MID_GREY, alignment=TA_CENTER, spaceBefore=10)
    ))
    story.append(Paragraph(
        f"Generated: {TODAY} | Classification: Confidential | Purpose: Commercial Productisation Planning",
        ParagraphStyle("footer_note2", fontName="Helvetica",
            fontSize=8.5, textColor=MID_GREY, alignment=TA_CENTER, spaceBefore=4)
    ))


# ─── Main ──────────────────────────────────────────────────────────────────────
def main():
    styles = build_styles()
    story = []

    build_cover(story, styles)
    build_toc(story, styles)
    build_s1(story, styles)
    build_s2(story, styles)
    build_s3(story, styles)
    build_s4(story, styles)
    build_s5(story, styles)
    build_s6(story, styles)
    build_s7(story, styles)
    build_s8(story, styles)
    build_s9(story, styles)
    build_s10(story, styles)
    build_s11(story, styles)
    build_s12(story, styles)
    build_s13(story, styles)
    build_s14(story, styles)

    doc = SimpleDocTemplate(
        OUTPUT,
        pagesize=A4,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=2.0 * cm,
        bottomMargin=2.0 * cm,
        title="Quickpack IMS — Business Analysis & Solution Document",
        author="Enterprise Business Analysis Team",
        subject="Business Analysis & Commercial Productisation Blueprint",
    )

    doc.build(story, onFirstPage=on_page, onLaterPages=on_later_page)
    print(f"PDF generated: {OUTPUT}")


if __name__ == "__main__":
    main()
