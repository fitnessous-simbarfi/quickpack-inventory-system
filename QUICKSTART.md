# Quickpack Inventory System - Quick Start Guide

Get your inventory system up and running in 3 minutes!

## 🚀 Super Quick Start (For VS Code Users)

### Step 1: Open Project in VS Code
1. Open Visual Studio Code
2. Click **File → Open Folder**
3. Select the `quickpack-inventory-system` folder

### Step 2: Open Terminal
- Press **Ctrl + `** (backtick key)
- Or go to **Terminal → New Terminal**

### Step 3: Install & Run
```bash
# Install dependencies
pip install -r requirements.txt

# Run the application
python app.py
```

### Step 4: Access the System
1. Open your browser
2. Go to: **http://localhost:5000**
3. Login with:
   - **Username:** `admin`
   - **Password:** `admin123`

**That's it! You're ready to use the system.**

---

## 📋 First Steps After Login

### 1. Change Admin Password (IMPORTANT!)
- Click on your name (top right)
- Go to Users → Edit Admin User
- Set a strong new password
- Save

### 2. Add Your Materials
- Navigate to **Master Data → Materials**
- Click **Add New Material**
- Add your actual materials (e.g., KLB, BOARD, PAPER, WOOD)
- Set the correct unit (kg, tons, pcs, etc.)

### 3. Add Your Machines/Lines
- Navigate to **Master Data → Machines/Lines**
- Click **Add New Machine**
- Add your production lines (e.g., Line 1, Line 2, Line 3)

### 4. Add Quality Grades (Optional)
- Navigate to **Master Data → GSM/Grades**
- Click **Add New Grade**
- Add your quality grades (e.g., Grade A - 150 GSM)

### 5. Add Your First Entry
- Navigate to **Entries → Add New Entry**
- Select today's date
- Choose material
- Choose machine (optional)
- Enter quantity
- Add notes if needed
- Click **Save Entry**

---

## 🎯 Common Tasks Quick Reference

### Adding a Material Entry
```
Entries → Add New Entry
→ Select date
→ Choose material
→ Choose machine (optional)
→ Enter quantity
→ Add notes
→ Save
```

### Generating Daily Report
```
Reports → Daily Report
→ Select date
→ Click Generate Report
→ View material & machine totals
```

### Generating Monthly Report
```
Reports → Monthly Report
→ Select year and month
→ Click Generate Report
→ View aggregated data
```

### Adding a New User (Admin Only)
```
Users → Add New User
→ Enter username & password
→ Enter full name
→ Select role (Admin/Manager/Operator/Viewer)
→ Save
```

### Viewing Audit Log (Manager/Admin)
```
Reports → Audit Log
→ Filter by date/user/action
→ Click "View" to see change details
```

---

## 👥 Understanding User Roles

| Feature | Admin | Manager | Operator | Viewer |
|---------|-------|---------|----------|--------|
| Add Entries | ✅ | ✅ | ✅ | ❌ |
| Edit Own Entries | ✅ | ✅ | ✅ (24hrs) | ❌ |
| Edit Any Entry | ✅ | ✅ | ❌ | ❌ |
| Delete Entries | ✅ | ✅ | ❌ | ❌ |
| Manage Materials | ✅ | ✅ | ❌ | ❌ |
| Manage Machines | ✅ | ✅ | ❌ | ❌ |
| Manage Grades | ✅ | ✅ | ❌ | ❌ |
| View Reports | ✅ | ✅ | ✅ | ✅ |
| View Audit Log | ✅ | ✅ | ❌ | ❌ |
| Manage Users | ✅ | ❌ | ❌ | ❌ |

---

## 🔧 Troubleshooting Quick Fixes

### Problem: Can't access http://localhost:5000
**Fix:**
```bash
# Make sure Flask is running
python app.py

# Try this URL instead
http://127.0.0.1:5000
```

### Problem: "Port 5000 already in use"
**Fix:**
```python
# Edit app.py (last line) and change port:
app.run(debug=True, host='0.0.0.0', port=5001)

# Then access: http://localhost:5001
```

### Problem: "ModuleNotFoundError"
**Fix:**
```bash
pip install -r requirements.txt --upgrade
```

### Problem: Database errors or locked
**Fix:**
```bash
# Windows
del inventory.db
python app.py

# Linux/Mac
rm inventory.db
python app.py
```

---

## 📊 Daily Workflow Example

### Morning (8:00 AM)
1. Login to system
2. Check dashboard for yesterday's totals
3. Review weekly trend

### During Day (As Production Happens)
1. Go to **Entries → Add New Entry**
2. Enter material received/produced
3. Add notes about quality or issues
4. Save

### End of Day (5:00 PM)
1. Go to **Reports → Daily Report**
2. Select today's date
3. Verify totals match production records
4. Note any discrepancies

### End of Month
1. Go to **Reports → Monthly Report**
2. Select current month
3. Review material totals
4. Compare with previous months
5. Share report with management

---

## 💡 Pro Tips

### Keyboard Shortcuts
- **Ctrl + S** - Save current form
- **Esc** - Close modal windows

### Best Practices
1. **Always add notes** when there are issues or quality concerns
2. **Review entries daily** to catch errors early
3. **Back up weekly** (just copy `inventory.db` file)
4. **Change passwords** every 3 months
5. **Archive inactive materials** instead of deleting

### Quick Data Entry
1. Date field auto-fills to today
2. Use Tab key to move between fields
3. Required fields are marked with red *
4. Save with Ctrl+S

---

## 🎓 Training New Users

### For Operators
1. Show them how to login
2. Demonstrate adding an entry
3. Explain the 24-hour edit rule
4. Show them the dashboard

**Training Time:** 15 minutes

### For Managers
1. Cover everything from Operators
2. Show master data management
3. Explain report generation
4. Demonstrate audit log

**Training Time:** 30 minutes

### For Admins
1. Cover everything from Managers
2. Show user management
3. Explain security features
4. Cover backup procedures

**Training Time:** 45 minutes

---

## 📱 Accessing from Other Devices

### From Another Computer (Same Network)
1. Find server IP address:
   ```bash
   # Windows
   ipconfig

   # Linux/Mac
   ifconfig
   ```

2. Access from other computer:
   ```
   http://[SERVER_IP]:5000
   Example: http://192.168.1.100:5000
   ```

### From Mobile Device (Same Network)
1. Use same URL as above
2. System is fully responsive
3. All features work on mobile

---

## 🔒 Security Reminders

✅ **DO:**
- Change admin password immediately
- Use strong passwords (8+ characters, mixed case, numbers)
- Log out when leaving computer
- Review audit logs monthly
- Keep system updated

❌ **DON'T:**
- Share passwords
- Leave sessions logged in
- Use simple passwords (123456, password, etc.)
- Delete audit logs
- Skip backups

---

## 📞 Getting Help

### Self-Help Resources
1. **README.md** - Complete documentation
2. **This guide** - Quick reference
3. **In-app help** - Icons and tooltips

### Common Questions

**Q: Can I export data to Excel?**
A: Currently manual (coming in future update). You can copy tables to Excel.

**Q: How do I delete old entries?**
A: Only Managers and Admins can delete. Go to Entries, find entry, click delete.

**Q: Can I change units after adding material?**
A: Yes, edit the material in Master Data → Materials.

**Q: What if I made a mistake in an entry?**
A: Edit it if within 24 hours (Operators) or anytime (Manager/Admin).

**Q: How do I print a report?**
A: Open the report, then use browser print (Ctrl+P).

---

## 🎉 Next Steps

After you're comfortable with basics:

1. **Customize Materials** - Remove sample data, add your real materials
2. **Add Users** - Create accounts for your team
3. **Set Up Backups** - Create weekly backup routine
4. **Train Team** - Get everyone familiar with the system
5. **Go Live** - Replace spreadsheets with this system!

---

## 📊 System Files Overview

```
quickpack-inventory-system/
├── app.py                  # Main application (run this)
├── requirements.txt        # Dependencies (install these)
├── inventory.db           # Database (created automatically)
├── README.md              # Full documentation
├── QUICKSTART.md          # This file
├── templates/             # HTML pages (21 files)
├── static/
│   ├── css/style.css     # Custom styling
│   └── js/script.js      # JavaScript features
```

### Important Files
- **app.py** - Don't edit unless you know what you're doing
- **inventory.db** - Your data (BACK THIS UP!)
- **requirements.txt** - Keep this with the project

---

## ✅ Quick Checklist for First Day

- [ ] Install dependencies
- [ ] Run application
- [ ] Login with admin/admin123
- [ ] Change admin password
- [ ] Add at least 3 materials
- [ ] Add at least 2 machines
- [ ] Add at least 1 test entry
- [ ] Generate a daily report
- [ ] View the dashboard
- [ ] Create a user account for testing
- [ ] Test login with new user

**Once you've completed this checklist, you're ready to go live!**

---

## 🆘 Emergency Contacts

**Something Not Working?**
1. Check this guide first
2. Check README.md
3. Contact your IT administrator
4. As last resort, delete inventory.db and restart (you'll lose data!)

---

**Ready to start? Run `python app.py` and open http://localhost:5000**

**Happy tracking! 📦**

---

*Quickpack Inventory System v1.0.0 | January 2026*
