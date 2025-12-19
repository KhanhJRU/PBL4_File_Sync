# 🪟 PBL4 Client - Windows Package

## 📦 Package for Windows Users

This package contains everything needed to run PBL4 File Synchronization Client on Windows.

---

## 📂 What's Included

```
PBL4_Client_Windows/
├── 📄 client_config_gui.py    - Main client application
├── 📄 requirements.txt        - Python dependencies
├── 📄 setup.bat              - ⭐ Auto-setup script
├── 📄 run_client.bat         - ⭐ Run client script
├── 📄 check_system.bat       - Check requirements
└── 📄 README_WINDOWS.md      - This file
```

---

## ⚡ Quick Start (3 Steps)

### Step 1: Setup (One Time Only)
**Double-click:** `setup.bat`

Wait 30-60 seconds for automatic installation.

### Step 2: Run Client
**Double-click:** `run_client.bat`

### Step 3: Configure
Fill in the GUI form that opens:
- Server IP: (Ask your admin)
- Server Port: 4001
- File Recv Port: 4002  
- Sync Folder: Click "Browse"

Click "Save & Start" → Done! ✅

---

##Requirements

- ✅ Windows 7/8/10/11
- ✅ Python 3.7+ (will be checked by setup script)
- ✅ 50 MB free disk space
- ✅ LAN connection to server

---

## 🔧 Troubleshooting

### "Python not found"
1. Download Python from: https://www.python.org/downloads/
2. **Important:** Check "Add Python to PATH" during installation
3. Restart Command Prompt
4. Run `setup.bat` again

### Check System
Before running, you can check requirements:
**Double-click:** `check_system.bat`

This will tell you what's missing.

### "Cannot connect to server"
- Verify server IP is correct
- Make sure server is running
- Check firewall allows ports 4001, 4002
- Ping server: `ping 192.168.180.1`

---

## 💡 Tips

- ✨ Keep the window open while client is running
- ✨ Configuration is saved, no need to re-enter next time
- ✨ To stop: Press Ctrl+C or close window
- ✨ To reconfigure: Delete `client_config.json`

---

## 🎉 Success!

When you see:
```
✅ Client is running successfully!
💡 Any changes in the sync folder will be automatically synchronized.
```

You're all set! The client is now syncing files! 🚀

---

**For Windows Users Only** 🪟

