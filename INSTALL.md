# Quickpack Inventory System - Installation Guide

## Overview

This guide walks you through installing and running the Quickpack Inventory System on a Windows 10/11 machine. Once installed, all users on your office network can access the system through their web browser.

---

## Requirements

- **Operating System:** Windows 10 or Windows 11
- **Storage:** At least 500 MB free disk space
- **Network:** The machine must be connected to the office LAN
- **Python:** Version 3.12 (installation steps below)

---

## Step 1: Install Python 3.12

1. Download Python 3.12 from: https://www.python.org/downloads/
2. Run the installer
3. **IMPORTANT:** Check the box that says **"Add python.exe to PATH"** at the bottom of the installer
4. Click **"Install Now"**
5. Once complete, verify by opening **Command Prompt** and typing:

```
python --version
```

You should see something like `Python 3.12.x`.

---

## Step 2: Copy the Application Files

1. Copy the entire `quickpack-inventory-system` folder to a local hard drive, for example:

```
D:\quickpack-inventory-system
```

The folder should contain these key files:
```
quickpack-inventory-system/
    app.py                 (main application)
    wsgi.py                (production server)
    requirements.txt       (Python dependencies)
    start_server.bat       (startup script)
    .env                   (configuration)
    static/                (CSS, JavaScript)
    templates/             (HTML templates)
    instance/              (database - created on first run)
```

---

## Step 3: Install Dependencies

1. Open **Command Prompt** (search "cmd" in Start Menu)
2. Navigate to the application folder:

```
cd D:\quickpack-inventory-system
```

3. Install all required packages:

```
pip install -r requirements.txt
```

Wait for all packages to install. You should see "Successfully installed ..." messages.

---

## Step 4: Configure the Application

1. Open the `.env` file in Notepad (it may be hidden - enable "Show hidden files" in File Explorer)
2. **Change the SECRET_KEY** to a unique random value. You can generate one by running:

```
python -c "import secrets; print(secrets.token_hex(32))"
```

3. Copy the output and replace the existing SECRET_KEY value in `.env`
4. Ensure `FLASK_DEBUG=false` (it should already be set)
5. Save and close the file

---

## Step 5: First Run (Test)

1. In Command Prompt, navigate to the app folder:

```
cd D:\quickpack-inventory-system
```

2. Start the server:

```
python wsgi.py
```

3. You should see output like:

```
============================================================
  QUICKPACK INVENTORY SYSTEM - Production Server
============================================================

  Local access:   http://localhost:5000
  Network access: http://192.168.1.100:5000

  Server: Waitress (4 threads)
  Press CTRL+C to stop the server.

============================================================
```

4. Open a web browser and go to: **http://localhost:5000**

5. Log in with the default admin account:
   - **Username:** `admin`
   - **Password:** `admin123`

6. **IMPORTANT:** Change the admin password immediately after first login by going to **Users > Edit** on the admin account.

7. Press **CTRL+C** in the Command Prompt to stop the server when done testing.

---

## Step 6: Allow Access from Other Computers (Firewall)

For other users on your office network to access the system, you need to allow port 5000 through Windows Firewall:

1. Open **Command Prompt as Administrator** (right-click > "Run as administrator")
2. Run this command:

```
netsh advfirewall firewall add rule name="Quickpack Inventory" dir=in action=allow protocol=TCP localport=5000
```

3. You should see "Ok."

### Finding Your Machine's IP Address

Run this command to find the machine's IP address:

```
ipconfig
```

Look for **IPv4 Address** under your active network adapter (usually looks like `192.168.x.x` or `10.x.x.x`).

### Accessing from Other Computers

Other users on the network can open their web browser and go to:

```
http://<SERVER-IP>:5000
```

For example: `http://192.168.1.100:5000`

---

## Step 7: Set Up Auto-Start (Windows Task Scheduler)

This ensures the inventory system starts automatically when the machine boots up.

### Method A: Task Scheduler (Recommended)

1. Press **Win + R**, type `taskschd.msc`, and press Enter
2. In the right panel, click **"Create Basic Task..."**
3. Fill in:
   - **Name:** `Quickpack Inventory System`
   - **Description:** `Starts the Quickpack Inventory web server`
   - Click **Next**
4. **Trigger:** Select **"When the computer starts"**, click **Next**
5. **Action:** Select **"Start a program"**, click **Next**
6. **Program/script:** Browse to and select:
   ```
   D:\quickpack-inventory-system\start_server.bat
   ```
7. **Start in:** Enter:
   ```
   D:\quickpack-inventory-system
   ```
8. Click **Next**, then **Finish**

#### Configure to Run Without Login

1. In Task Scheduler, find your new task in the list
2. Double-click it to open Properties
3. Under the **General** tab:
   - Select **"Run whether user is logged on or not"**
   - Check **"Run with highest privileges"**
4. Under the **Settings** tab:
   - Uncheck **"Stop the task if it runs longer than"**
   - Check **"If the task fails, restart every"** and set to **1 minute**, with **3 restart attempts**
5. Click **OK** and enter your Windows password when prompted

### Method B: Startup Folder (Simple)

1. Press **Win + R** and type `shell:startup`, press Enter
2. Right-click in the folder > **New > Shortcut**
3. Browse to `D:\quickpack-inventory-system\start_server.bat`
4. Name it "Quickpack Inventory System"
5. Click Finish

> Note: Method B only starts the server when the user logs in. Method A starts it on boot regardless.

---

## Step 8: Create User Accounts

1. Log in as admin at http://localhost:5000
2. Go to **Users** in the navigation menu
3. Click **Add User**
4. Create accounts for your team:

| Role | Access Level |
|------|-------------|
| **Admin** | Full access - dashboard, reports, all management, user admin |
| **Manager** | Approve/reject entries, reports, manage master data |
| **Operator** | Add reels, send/return from production (requires approval) |

---

## Backup Procedures

### Database Location

The database file is stored at:
```
D:\quickpack-inventory-system\instance\inventory.db
```

### Manual Backup

Copy the `inventory.db` file to a safe location:

```
copy "D:\quickpack-inventory-system\instance\inventory.db" "D:\Backups\inventory_%date:~-4%-%date:~4,2%-%date:~7,2%.db"
```

### Automated Daily Backup (Recommended)

1. Create a file called `backup_database.bat` with this content:

```batch
@echo off
set BACKUP_DIR=D:\Backups\QuickpackDB
set DB_FILE=D:\quickpack-inventory-system\instance\inventory.db

if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

set DATESTAMP=%date:~-4%-%date:~4,2%-%date:~7,2%
copy "%DB_FILE%" "%BACKUP_DIR%\inventory_%DATESTAMP%.db"

REM Keep only last 30 backups
forfiles /p "%BACKUP_DIR%" /m "inventory_*.db" /d -30 /c "cmd /c del @path" >nul 2>&1

echo Backup completed: %BACKUP_DIR%\inventory_%DATESTAMP%.db
```

2. Save it to `D:\quickpack-inventory-system\backup_database.bat`
3. Add it as a scheduled task (same steps as Step 7, but set trigger to **Daily** at a time like 11:00 PM)

---

## Troubleshooting

### "Python is not recognized as an internal or external command"
- Python was installed without the PATH option. Reinstall Python and check **"Add python.exe to PATH"**.

### "Port 5000 is already in use"
- Another instance is running. Open Task Manager (Ctrl+Shift+Esc), find any `python.exe` processes, and end them.
- Or change the port in `.env`: `PORT=5001`

### "Cannot access from other computers"
1. Check that the firewall rule was added (Step 6)
2. Verify the server is running (check Task Manager for `python.exe`)
3. Make sure both machines are on the same network
4. Try pinging the server from the client: `ping 192.168.x.x`

### "Site takes forever to load / connection refused"
- The server may not have started. Check by running `start_server.bat` manually and look for error messages.

### "Forgot admin password"
If you are locked out, you can reset the admin password from Command Prompt:

```
cd D:\quickpack-inventory-system
python -c "
from app import app, db, User
with app.app_context():
    admin = User.query.filter_by(username='admin').first()
    if admin:
        admin.set_password('admin123')
        db.session.commit()
        print('Admin password reset to: admin123')
    else:
        print('Admin user not found')
"
```

### "Database is locked"
This can happen if multiple processes try to write to SQLite simultaneously. Restart the server (stop and start `start_server.bat`).

---

## Updating the Application

When you receive an updated version of the application:

1. **Stop the server** (press CTRL+C in the server window, or end the task in Task Scheduler)
2. **Backup the database:**
   ```
   copy "D:\quickpack-inventory-system\instance\inventory.db" "D:\quickpack-inventory-system\instance\inventory.db.backup"
   ```
3. **Replace the application files** (copy new files over the old ones). **Do NOT replace:**
   - `instance\inventory.db` (your data)
   - `.env` (your configuration)
4. **Install any new dependencies:**
   ```
   cd D:\quickpack-inventory-system
   pip install -r requirements.txt
   ```
5. **Restart the server** (run `start_server.bat` or restart the scheduled task)

---

## Support

For technical support, contact your system administrator or the development team.

Default admin credentials (change after first login):
- **Username:** admin
- **Password:** admin123
