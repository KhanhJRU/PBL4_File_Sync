# 🐧🍎 PBL4 Client - Linux/Mac Package

## 📦 Package for Linux & macOS Users

This package contains everything needed to run PBL4 File Synchronization Client on Linux and macOS.

---

## 📂 What's Included

```
PBL4_Client_LinuxMac/
├── 📄 client_config_gui.py    - Main client application
├── 📄 requirements.txt        - Python dependencies
├── 📄 setup.sh               - ⭐ Auto-setup script
├── 📄 run_client.sh          - ⭐ Run client script
└── 📄 README_LINUXMAC.md     - This file
```

---

## ⚡ Quick Start (5 Steps)

### Step 1: Make Scripts Executable
```bash
chmod +x setup.sh run_client.sh
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# Create virtual environment named 'myenv'
python3 -m venv myenv

# Activate virtual environment
source myenv/bin/activate
```

**Note:** After activation, you'll see `(myenv)` prefix in your terminal prompt.

### Step 3: Run Setup (One Time Only)
```bash
./setup.sh
```

Wait for automatic installation (30-60 seconds).

### Step 4: Run Client
```bash
./run_client.sh
```

**Important:** Make sure virtual environment is activated (`source myenv/bin/activate`) before running.

### Step 5: Configure
Fill in the GUI form that opens:
- Server IP: (Ask your admin)
- Server Port: 4001
- File Recv Port: 4002
- Sync Folder: Click "Browse"

Click "Save & Start" → Done! ✅

---

## 📋 Requirements

- ✅ Linux (Ubuntu/Debian/Fedora/etc.) or macOS
- ✅ Python 3.7+ (usually pre-installed)
- ✅ pip3 (Python package manager)
- ✅ 50 MB free disk space
- ✅ LAN connection to server

---

## 🔧 Troubleshooting

### "Python not found"

**Ubuntu/Debian:**
```bash
sudo apt update
sudo apt install python3 python3-pip python3-tk
```

**Fedora/RHEL:**
```bash
sudo dnf install python3 python3-pip python3-tkinter
```

**macOS:**
```bash
brew install python3
```

### "Permission denied"

Make scripts executable:
```bash
chmod +x setup.sh run_client.sh
```

Or run with sudo:
```bash
sudo ./setup.sh
```

### "No module named 'tkinter'"

**Ubuntu/Debian:**
```bash
sudo apt install python3-tk
```

**Fedora:**
```bash
sudo dnf install python3-tkinter
```

**macOS:**
Usually included with Python, but if missing:
```bash
brew reinstall python-tk
```

### "Cannot connect to server"
- Verify server IP is correct
- Make sure server is running
- Check firewall: `sudo ufw status` (Linux)
- Ping server: `ping 192.168.180.1`

---

## 💡 Tips

- ✨ **Virtual Environment:** Always activate `myenv` before running: `source myenv/bin/activate`
- ✨ Keep terminal window open while client is running
- ✨ Configuration is saved, no need to re-enter next time
- ✨ To stop: Press Ctrl+C in terminal
- ✨ To reconfigure: `rm client_config.json`
- ✨ To deactivate virtual environment: `deactivate`

---

## 🐧 Linux-Specific Notes

### For Server/Headless Systems:
If running on a server without GUI, the client may not work (requires Tkinter GUI).
Consider using the CLI version instead.

### Autostart on Boot:
Create systemd service:
```bash
sudo nano /etc/systemd/system/pbl4-client.service
```

Add:
```ini
[Unit]
Description=PBL4 File Sync Client
After=network.target

[Service]
Type=simple
User=your_username
WorkingDirectory=/path/to/PBL4_Client_LinuxMac
ExecStart=/usr/bin/python3 client_config_gui.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Enable:
```bash
sudo systemctl enable pbl4-client
sudo systemctl start pbl4-client
```

---

## 🍎 macOS-Specific Notes

### Security Prompt:
macOS may show "Cannot verify developer" message.
Go to **System Preferences → Security & Privacy** and click "Open Anyway".

### Python Path:
If `python3` not found, try:
```bash
python --version
```

Or install via Homebrew:
```bash
/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install python3
```

---

## 🎉 Success!

When you see:
```
✅ Client is running successfully!
💡 Any changes in the sync folder will be automatically synchronized.
```

You're all set! The client is now syncing files! 🚀

---

**For Linux & macOS Users** 🐧🍎

