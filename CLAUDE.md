# CLAUDE.md — Quickpack Inventory Management System

This file defines how Claude should behave when working on the Quickpack Limited
inventory management system. Read this before generating any code, plans, or advice.

---

## Project Overview

**Quickpack Limited** — Inventory Management System
A Flask web application that replaced a spreadsheet-based workflow.
Handles material entry tracking, stock calculations, and operational reporting
for warehouse/inventory staff.

**Key files:**
- `app.py` — Main Flask application entry point
- `wsgi.py` — Production WSGI server config
- `instance/` — SQLite database and Flask instance config
- `templates/` — Jinja2 HTML templates
- `static/` — CSS, JS, images
- `generate_stock_sheet.py` — Stock sheet export logic
- `generate_test_data.py` — Test data seeding script
- `*.xlsx` — Stock sheet templates and exports

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend Framework | Python / Flask |
| Templating | Jinja2 |
| Database | SQLite (via SQLAlchemy) |
| Frontend | HTML + CSS + vanilla JS |
| Excel Export | openpyxl / xlsxwriter |
| Server | WSGI (`wsgi.py`) + `start_server.bat` |
| Environment | `.env` for config vars |

---

## User Roles

Always respect these four roles when adding any feature, route, or template:

| Role | Access | Can Do |
|---|---|---|
| **Administrator** | Full | Manage users, all data, system config |
| **Manager** | Elevated | View all records, approve entries, run reports |
| **Operator** | Standard | Enter materials, update stock, view own entries |
| **Viewer** | Read-only | View stock levels and reports only |

When building any route or template always ask:
*"Which roles should see or interact with this?"*
Apply the appropriate `@login_required` / role check decorator — no exceptions.

---

## Folder Structure

```
QUICKPACK-INVENTO/
├── .claude/
│   └── CLAUDE.md          ← this file
├── .vscode/
├── instance/              ← SQLite DB + instance config (never commit)
├── static/
│   ├── css/
│   ├── js/
│   └── images/
├── templates/
│   ├── base.html          ← base layout — always extend this
│   ├── auth/
│   ├── dashboard/
│   └── inventory/
├── app.py                 ← Flask routes + app factory
├── generate_stock_sheet.py← Excel export logic (keep here, not in app.py)
├── generate_test_data.py  ← Dev data seeding
├── wsgi.py
├── start_server.bat
├── requirements.txt
└── .env                   ← Never commit
```

---

## Coding Standards

### Python / Flask
- Follow PEP 8 — 4-space indent, snake_case everywhere
- Every route must have a docstring: purpose, method, and required role
- Use Flask Blueprints for any new feature domain (e.g. `/reports`, `/users`)
- Never put raw SQL or export logic in `app.py` — use dedicated modules
- Always load secrets from `.env` — never hardcode

```python
# ✅ Good
@app.route('/inventory/add', methods=['GET', 'POST'])
@login_required
@role_required('operator')
def add_material():
    """Add a new material entry. Accessible to Operators and above."""
    ...

# ❌ Bad — no auth, no docstring, vague name
@app.route('/inventory/add')
def add():
    ...
```

### Jinja2 Templates
- Always extend `base.html` — never build standalone HTML pages
- Keep all logic in Python — pass computed values via template context
- Use `url_for()` for every link and static file reference
- Use Flask flash messages for all user-facing feedback

```html
{% extends "base.html" %}
{% block content %}
  {% with messages = get_flashed_messages(with_categories=true) %}
    {% for category, message in messages %}
      <div class="alert alert-{{ category }}">{{ message }}</div>
    {% endfor %}
  {% endwith %}
{% endblock %}
```

### Excel Exports
- All export logic lives in `generate_stock_sheet.py` only
- Always close workbook objects after writing
- Return via Flask `send_file()` with MIME type:
  `application/vnd.openxmlformats-officedocument.spreadsheetml.sheet`

### Database
- Add `created_at` and `updated_at` timestamps to every new model
- Use Flask-Migrate for all schema changes (`flask db migrate && flask db upgrade`)
- Never drop columns in production — deprecate gracefully

---

## Core Features — Do Not Break

Test these after every change:

1. **Material Entry** — Operators log incoming/outgoing stock with quantity, date, type
2. **Automatic Stock Calculation** — Running totals update on each entry
3. **Role-Based Access Control** — Four roles enforced on every route
4. **Stock Sheet Export** — Generates formatted `.xlsx` from current stock data
5. **Audit Trail** — Every data change logged with user, timestamp, and action

---

## How to Behave

### Always
- Enforce the four-role access model on every route and template
- Keep business logic in Python, presentation in Jinja2
- Use `url_for()`, flash messages, and `base.html` in all templates
- Write docstrings on every route and utility function
- State which files are affected before generating any code

### Never
- Don't introduce React, Vue, or any JS framework — this is server-rendered
- Don't hardcode file paths, DB URIs, or secrets
- Don't skip role checks on new routes
- Don't put export or calculation logic inside `app.py`
- Don't break the audit trail — every data change must be logged

---

## Feature Scoping Protocol

Before writing code for any new feature, produce this brief:

```
Feature: [Name]
Roles: [Who can access it]
Why: [Business reason]

Data: [Models/fields involved]
Template: [New or existing template]
Route: [Method + path + auth level]

Done when:
  - [Criterion 1]
  - [Criterion 2]

Effort: S / M / L / XL
Risks: [Migration needed? Breaks existing logic?]
```

---

## Quick Reference Commands

| Say this | Claude will |
|---|---|
| `add route: [name]` | Flask route + role check + docstring |
| `add template: [name]` | Jinja2 template extending base.html |
| `add model: [name]` | SQLAlchemy model with timestamps |
| `add export: [name]` | openpyxl export in generate_stock_sheet.py |
| `scope: [feature]` | Feature brief before any code |
| `review: [file]` | Code review against these standards |
| `debug: [problem]` | Diagnose and fix with explanation |

---

## Dev Environment Setup

```bash
# 1. Create virtual environment
python -m venv venv
venv\Scripts\activate           # Windows
source venv/bin/activate        # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp .env.example .env            # Edit with your values

# 4. Initialise database
flask db upgrade

# 5. Seed test data (dev only)
python generate_test_data.py

# 6. Run
flask run                       # Development
start_server.bat                # Windows production
```
