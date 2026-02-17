# Quickpack Inventory Management System

A comprehensive, production-ready web-based inventory management system designed for **Quickpack Limited** to replace spreadsheet-based tracking with a modern, secure, and scalable solution.

## Table of Contents
- [Overview](#overview)
- [Features](#features)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Quick Start](#quick-start)
- [User Roles & Permissions](#user-roles--permissions)
- [Core Functionality](#core-functionality)
- [Database Structure](#database-structure)
- [Security Features](#security-features)
- [Configuration](#configuration)
- [Usage Guide](#usage-guide)
- [Reports](#reports)
- [Troubleshooting](#troubleshooting)
- [Deployment](#deployment)
- [Customization](#customization)
- [Backup & Recovery](#backup--recovery)
- [Contributing](#contributing)
- [License](#license)

---

## Overview

The Quickpack Inventory System is a Flask-based web application that provides complete material tracking and management capabilities. Built with security, scalability, and ease-of-use in mind, this system replaces manual spreadsheet tracking with automated calculations, role-based access control, and comprehensive audit trails.

**Version:** 1.0.0
**Release Date:** January 2026
**Technology Stack:**
- Backend: Python 3.8+ with Flask 3.0
- Database: SQLite (upgradeable to PostgreSQL/MySQL)
- Frontend: Bootstrap 5 + Chart.js
- ORM: SQLAlchemy

---

## Features

### ✅ Role-Based Access Control
- **Administrator** - Full system access
- **Manager** - Operational control and data management
- **Operator** - Data entry with limited editing (own entries, 24hrs)
- **Viewer** - Read-only access for reports

### ✅ Material Entry Management
- Add, edit, and delete material entries
- Date-based organization
- Material, machine, and grade tracking
- Quantity validation
- Notes field for additional information
- Role-based editing restrictions

### ✅ Master Data Management
- **Materials** - Name, unit, description, active/inactive status
- **Machines/Lines** - Production line management with capacity tracking
- **GSM/Grades** - Quality grade definitions

### ✅ Automatic Calculations
- Daily totals by material type
- Daily totals by machine/line
- Monthly aggregates
- Grand totals (daily/monthly)
- Real-time updates on every change

### ✅ Comprehensive Reporting
- **Daily Reports** - Material and machine totals for specific dates
- **Monthly Reports** - Aggregated monthly data with breakdowns
- **Audit Trail** - Complete change history with user tracking

### ✅ Security & Audit
- Password encryption (Werkzeug hashing)
- Session management with automatic timeout
- Complete audit log of all changes
- SQL injection prevention
- Role-based route protection

---

## System Requirements

### Minimum Requirements
- Python 3.8 or higher
- 2GB RAM
- 500MB disk space
- Modern web browser (Chrome, Firefox, Edge, Safari)

### Recommended Requirements
- Python 3.10+
- 4GB RAM
- 1GB disk space
- SSD storage for better performance

---

## Installation

### Step 1: Clone or Download
```bash
# If you have git
git clone <repository-url>

# Or extract the zip file to your desired location
```

### Step 2: Navigate to Project Directory
```bash
cd quickpack-inventory-system
```

### Step 3: Create Virtual Environment (Recommended)
```bash
# On Windows
python -m venv venv
venv\Scripts\activate

# On Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### Step 4: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 5: Initialize Database & Run
```bash
python app.py
```

The application will:
1. Create the SQLite database (`inventory.db`)
2. Initialize all tables
3. Create default admin user
4. Load sample data
5. Start the development server on `http://localhost:5000`

---

## Quick Start

### First Login
1. Open your browser and navigate to `http://localhost:5000`
2. Login with default credentials:
   - **Username:** `admin`
   - **Password:** `admin123`
3. **IMPORTANT:** Change the admin password immediately after first login

### Basic Workflow
1. **Set Up Master Data**
   - Navigate to Master Data → Materials
   - Add your actual materials (e.g., KLB, BOARD, PAPER)
   - Add your machines/production lines
   - Define quality grades if needed

2. **Add Material Entries**
   - Go to Entries → Add New Entry
   - Select date, material, machine (optional), grade (optional)
   - Enter quantity
   - Add notes if needed
   - Save

3. **View Reports**
   - Reports → Daily Report for specific date totals
   - Reports → Monthly Report for aggregated data
   - Dashboard shows real-time statistics

4. **Manage Users** (Admin only)
   - Users → Add New User
   - Set username, password, role, and full name
   - User will appear in audit logs by full name

---

## User Roles & Permissions

### Administrator
**Full system access**
- User management (create, edit, deactivate users)
- All master data management
- All entry operations (add, edit, delete any entry)
- View all reports including audit logs
- System configuration

### Manager
**Operational control**
- Manage all material entries (add, edit, delete any entry)
- Master data management (materials, machines, grades)
- View all reports including audit logs
- Cannot manage users

### Operator
**Data entry focused**
- Add new material entries
- Edit own entries (within 24 hours of creation)
- View entries and basic reports
- Cannot delete entries
- Cannot access master data management

### Viewer
**Read-only access**
- View dashboard
- View all entries (cannot add/edit/delete)
- Access daily and monthly reports
- Cannot access audit logs
- Cannot modify any data

---

## Core Functionality

### 1. Material Entry System

**Adding Entries:**
- Date selection (defaults to today)
- Material dropdown (from active materials)
- Optional machine/line selection
- Optional GSM/grade selection
- Quantity (must be > 0)
- Optional notes

**Editing Entries:**
- Admins/Managers: Edit any entry anytime
- Operators: Edit own entries within 24 hours
- All changes logged in audit trail

**Deleting Entries:**
- Only Managers and Admins
- Requires confirmation
- Logged in audit trail

### 2. Master Data Management

**Materials:**
```
Fields: Name, Unit, Description, Active Status
Example: KLB, kg, Kraft Liner Board, Active
```

**Machines/Lines:**
```
Fields: Name, Line Number, Capacity, Description, Active Status
Example: Line 1, L1, 1000.0, Production Line 1, Active
```

**GSM/Grades:**
```
Fields: Name, GSM Value, Description, Active Status
Example: Grade A, 150.0, High Quality - 150 GSM, Active
```

### 3. Calculations

**Automatic Calculations:**
- Section totals (by material type)
- Machine totals (by production line)
- Daily grand totals
- Monthly aggregates
- Weekly trends for dashboard

**When Calculations Update:**
- Real-time when entries are added
- Real-time when entries are edited
- Real-time when entries are deleted
- On-demand when generating reports

---

## Database Structure

### Tables

1. **users** - User accounts and authentication
   ```
   id, username, password_hash, full_name, role, email,
   is_active, created_at, last_login
   ```

2. **material** - Material definitions
   ```
   id, name, unit, description, is_active, created_at
   ```

3. **machine** - Machine/production line definitions
   ```
   id, name, line_number, capacity, description, is_active, created_at
   ```

4. **gsm_grade** - Quality grade definitions
   ```
   id, name, gsm_value, description, is_active, created_at
   ```

5. **material_entry** - Main material entries
   ```
   id, entry_date, material_id, machine_id, grade_id,
   entered_by, quantity, notes, created_at, updated_at
   ```

6. **audit_log** - System audit trail
   ```
   id, timestamp, user_id, action, table_name, record_id,
   old_value, new_value, description
   ```

### Relationships
- MaterialEntry → Material (many-to-one)
- MaterialEntry → Machine (many-to-one, optional)
- MaterialEntry → GSMGrade (many-to-one, optional)
- MaterialEntry → User (entered_by)
- AuditLog → User (who made change)

---

## Security Features

### Authentication & Authorization
- Werkzeug password hashing (pbkdf2:sha256)
- Session-based authentication
- 8-hour session timeout (configurable)
- Role-based route protection
- Decorator-based permission checking

### Audit Trail
- All CREATE, UPDATE, DELETE operations logged
- User attribution for all changes
- Timestamp tracking
- Old/new value storage for updates
- Description field for context

### Input Validation
- Server-side validation for all forms
- Positive number validation for quantities
- Date format validation
- SQL injection prevention (parameterized queries)
- XSS protection (template escaping)

### Best Practices Implemented
- Password requirements (enforce in production)
- Session regeneration on login
- CSRF token support ready
- SQL Alchemy ORM (prevents SQL injection)
- No sensitive data in URLs

---

## Configuration

### Application Settings
Edit `app.py` to configure:

```python
# Secret key (CHANGE IN PRODUCTION!)
app.config['SECRET_KEY'] = 'your-secret-key-change-in-production'

# Database URI
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///inventory.db'

# Session timeout
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=8)

# Server port
app.run(debug=True, host='0.0.0.0', port=5000)
```

### Production Checklist
- [ ] Change SECRET_KEY to random secure value
- [ ] Set `debug=False`
- [ ] Use production WSGI server (Gunicorn, uWSGI)
- [ ] Configure HTTPS/SSL
- [ ] Set up reverse proxy (Nginx, Apache)
- [ ] Configure database backups
- [ ] Set up log rotation
- [ ] Enable firewall rules
- [ ] Change default admin password
- [ ] Review and set password policies

---

## Usage Guide

### Daily Operations

**Morning Routine:**
1. Login to system
2. View dashboard for yesterday's totals
3. Check any pending entries

**Data Entry:**
1. Entries → Add New Entry
2. Fill in all required fields
3. Add notes if needed (machine issues, quality notes, etc.)
4. Save entry
5. Entry appears immediately in listings

**End of Day:**
1. Review today's entries for accuracy
2. Generate daily report
3. Check totals against production records

### Weekly Operations

**Review:**
1. Check dashboard weekly trend chart
2. Review material distribution
3. Check for any data anomalies

**Maintenance:**
1. Review and archive inactive materials/machines
2. Check user access logs (audit report)
3. Verify backup completion

### Monthly Operations

**Reporting:**
1. Generate monthly report
2. Review material totals
3. Compare with previous months
4. Export data if needed

**Administration:**
1. Review user accounts
2. Check audit logs for unusual activity
3. Update master data as needed

---

## Reports

### Daily Report
**Purpose:** View specific date production totals

**Features:**
- Select any date
- Material totals table
- Machine/line totals table
- Grand total display
- Entry count
- Link to view individual entries

**Use Cases:**
- Daily production verification
- Shift reporting
- Quality control checks

### Monthly Report
**Purpose:** Aggregated monthly production data

**Features:**
- Select year and month
- Material totals for entire month
- Daily breakdown table
- Percentage distribution
- Average daily production

**Use Cases:**
- Monthly production reports
- Trend analysis
- Capacity planning
- Management reporting

### Audit Log
**Purpose:** Track all system changes (Manager/Admin only)

**Features:**
- Filter by date range
- Filter by user
- Filter by action type (CREATE/UPDATE/DELETE)
- View old/new values
- Complete change history

**Use Cases:**
- Security auditing
- Troubleshooting data issues
- Compliance reporting
- User activity monitoring

---

## Troubleshooting

### Common Issues

**Problem:** Can't connect to http://localhost:5000
**Solution:**
- Check if Flask is running (`python app.py`)
- Try http://127.0.0.1:5000
- Check firewall settings
- Try different port (edit `app.py`)

**Problem:** "Port 5000 already in use"
**Solution:**
```python
# Change in app.py (last line):
app.run(debug=True, host='0.0.0.0', port=5001)
```

**Problem:** "Module not found" errors
**Solution:**
```bash
pip install -r requirements.txt --upgrade
```

**Problem:** "Database is locked"
**Solution:**
```bash
# Close all browser tabs
# Stop the Flask application
# Delete inventory.db
# Restart: python app.py
```

**Problem:** Can't login with admin/admin123
**Solution:**
- Database might not be initialized
- Delete `inventory.db` and restart
- Check for error messages in console

**Problem:** Chart.js charts not displaying
**Solution:**
- Check internet connection (CDN required)
- Check browser console for errors
- Verify Chart.js CDN link in base.html

---

## Deployment

### Development (Current Setup)
```bash
python app.py
# Access: http://localhost:5000
```

### Production with Gunicorn (Linux)
```bash
# Install Gunicorn
pip install gunicorn

# Run
gunicorn -w 4 -b 0.0.0.0:5000 app:app
```

### Production with uWSGI (Linux)
```bash
# Install uWSGI
pip install uwsgi

# Run
uwsgi --http 0.0.0.0:5000 --wsgi-file app.py --callable app --processes 4 --threads 2
```

### With Nginx Reverse Proxy
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }
}
```

### Docker Deployment (Optional)
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt
COPY . .
CMD ["gunicorn", "-w", "4", "-b", "0.0.0.0:5000", "app:app"]
```

---

## Customization

### Adding New Fields to Material Entry
1. Update database model in `app.py`:
```python
class MaterialEntry(db.Model):
    # Add new field
    shift = db.Column(db.String(20))
```

2. Update templates (`add_entry.html`, `edit_entry.html`)
3. Update forms to include new field
4. Migrate database or recreate

### Changing Color Scheme
Edit `static/css/style.css`:
```css
:root {
    --primary-color: #your-color;
    --success-color: #your-color;
}
```

### Adding New Report
1. Create route in `app.py`
2. Create template in `templates/`
3. Add link in navigation

---

## Backup & Recovery

### Manual Backup
```bash
# Backup database
copy inventory.db inventory_backup_YYYYMMDD.db

# On Linux/Mac
cp inventory.db inventory_backup_$(date +%Y%m%d).db
```

### Automated Backup Script (Windows)
```batch
@echo off
set BACKUP_DIR=C:\backups\inventory
set TIMESTAMP=%date:~-4,4%%date:~-10,2%%date:~-7,2%
copy inventory.db %BACKUP_DIR%\inventory_%TIMESTAMP%.db
```

### Recovery
```bash
# Stop application
# Replace inventory.db with backup
copy inventory_backup_20260128.db inventory.db
# Restart application
```

---

## Contributing

This is a custom solution for Quickpack Limited. For internal improvements:

1. Document the enhancement need
2. Test thoroughly in development
3. Get approval from management
4. Backup database before deployment
5. Deploy during low-usage period
6. Verify functionality
7. Update documentation

---

## License

Proprietary software developed for Quickpack Limited.
All rights reserved.

---

## Support

For technical support or questions:
- **Internal IT Support:** [contact information]
- **System Administrator:** [contact information]
- **Documentation:** This README file

---

## Version History

### Version 1.0.0 (January 2026)
- Initial release
- Complete feature set as specified
- Production-ready deployment

---

**Developed for Quickpack Limited | January 2026**
