# 🚀 One-Click Python Deployment System

A fully automated deployment system that allows you to deploy, update, and run Python applications on a remote machine with a single command.

---

## 📖 Overview

This system enables a **Controller PC** to deploy code to a **Target PC** over SSH. It automatically:

* Stops old processes
* Deletes outdated files
* Uploads new code
* Installs dependencies
* Runs the updated application
* Ensures auto-start on reboot

---

## 🎯 Key Features

* ⚡ One-command deployment
* 🔁 Auto-deploy on file changes (watch mode)
* 🔐 SSH (key + password fallback)
* 📦 Automatic dependency installation
* 🖥️ Runs at system startup (Task Scheduler)
* 🔍 Remote process verification
* 🧠 Smart file change detection (MD5 hashing)

---

## 🏗️ Architecture

```
Controller PC (deploy.py)
        │
        │ SSH Connection
        ▼
Target PC (OpenSSH Server)
        │
        ├── Receives files
        ├── Deletes old version
        ├── Installs dependencies
        └── Runs updated script
```

---

## 📁 Project Structure

```
deploy-system/
│
├── deploy.py              # Deployment engine
├── last_hash.txt          # Tracks last deployed state
├── project/
│   ├── launcher.py        # Installs deps + runs app
│   ├── main.py            # Main application
│   ├── requirements.txt   # Python dependencies
│   └── app.log            # Runtime logs (auto-created)
```

---

## ⚙️ Configuration

Edit the following in `deploy.py`:

```python
HOST         = "192.168.0.172"
USERNAME     = "user"
PASSWORD     = "23001"
KEY_PATH     = "~/.ssh/id_rsa"

LOCAL_DIR    = "project"
REMOTE_DIR   = "C:/deploy/project"

ENTRY_SCRIPT = "launcher.py"
PYTHON_PATH  = "C:\\Users\\User\\AppData\\Local\\Programs\\Python\\Python311\\python.exe"
```

---

## 🖥️ Target PC Setup (Windows)

### 1. Install OpenSSH Server

```
Settings → Apps → Optional Features → Add Feature
→ Install OpenSSH Server
```

### 2. Start SSH Service

```powershell
Start-Service sshd
Set-Service -Name sshd -StartupType Automatic
```

### 3. Allow Firewall

```powershell
New-NetFirewallRule -Name sshd -DisplayName 'OpenSSH Server' `
-Enabled True -Direction Inbound -Protocol TCP `
-Action Allow -LocalPort 22
```

### 4. Get IP Address

```bash
ipconfig
```

### 5. Test SSH Connection

```bash
ssh user@192.168.0.172
```

---

## ▶️ Usage

### 🔹 Manual Deployment

```bash
python deploy.py
```

### 🔹 Watch Mode (Auto Deploy on Changes)

```bash
python deploy.py --watch
```

---

## 🔄 Deployment Workflow

When you run `deploy.py`:

1. Calculate project hash
2. Compare with last deployed version
3. If changes detected:

   * Connect via SSH
   * Stop running app
   * Clean remote directory
   * Upload files
   * Register scheduled task
   * Reboot target PC
4. Wait for system to come back online
5. Verify application is running

---

## 📦 Dependency Management

Handled automatically by `launcher.py`:

```bash
pip install -r requirements.txt
```

If installation fails, execution stops.

---

## 🚀 Auto-Start on Boot

The system registers a **Windows Scheduled Task**:

* Runs at startup
* Runs as `SYSTEM` user
* No login required
* Auto-restarts on failure

---

## 📝 Logging

Logs are stored in:

```
project/app.log
```

Includes:

* Application output
* Dependency installation logs
* Errors

---

## 🌡️ Example Application

The sample app (`main.py`) fetches temperature data:

* Uses: https://wttr.in
* Logs every 30 seconds

Example output:

```
[2026-04-06 12:00:00] Temp: 30 C
```

---

## ⚠️ Error Handling

* SSH fallback (key → password)
* Retry logic for file operations
* Network timeout handling
* Dependency failure detection

---

## 🔒 Security Notes

* Prefer SSH keys over passwords
* Restrict SSH access (firewall rules)
* Use within trusted networks (LAN)

---

## 🚀 Future Improvements

* 🌐 Web dashboard
* 📦 Docker support
* 🔁 Rollback system
* 📡 Multi-device deployment
* 🔐 Encrypted credential storage

---

## ✅ Summary

This system provides:

* ⚡ One-click deployment
* 🔁 Automatic updates
* 🧠 Smart file tracking
* 🔐 Secure remote execution
* 🚀 Auto-start on reboot

---

## 📌 Requirements

* Python 3.x
* `paramiko`
* Target PC with OpenSSH enabled

Install dependencies:

```bash
pip install paramiko
```

---

## 👨‍💻 Author

Built for fast, reliable internal deployment over LAN.

---

## 📄 License

MIT License (or your preferred license)

---
