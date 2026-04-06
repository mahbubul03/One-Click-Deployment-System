import paramiko
import os
import time
import hashlib
import sys
import socket

# ================= CONFIG =================
HOST         = "192.168.0.172"
USERNAME     = "user"
PASSWORD     = "23001"
KEY_PATH     = os.path.expanduser("~/.ssh/id_rsa")
LOCAL_DIR    = "project"
REMOTE_DIR   = "C:/deploy/project"
ENTRY_SCRIPT = "launcher.py"   # <-- launcher handles deps then runs main.py
PYTHON_PATH  = "C:\\Users\\User\\AppData\\Local\\Programs\\Python\\Python311\\python.exe"

CHECK_INTERVAL = 60
STATE_FILE     = "last_hash.txt"
# ==========================================


# ---------- HASH CHECK ----------
def get_hash(folder):
    hash_md5 = hashlib.md5()
    for root, dirs, files in os.walk(folder):
        for f in sorted(files):
            path = os.path.join(root, f)
            try:
                with open(path, "rb") as file:
                    while chunk := file.read(4096):
                        hash_md5.update(chunk)
            except Exception:
                pass
    return hash_md5.hexdigest()


# ---------- SSH CONNECT ----------
def connect():
    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    try:
        key = paramiko.RSAKey.from_private_key_file(KEY_PATH)
        client.connect(HOST, username=USERNAME, pkey=key)
        print("[+] Connected using SSH key")
    except Exception:
        print("[!] SSH key failed — using password login")
        client.connect(HOST, username=USERNAME, password=PASSWORD)
    return client


# ---------- EXEC COMMAND ----------
def exec_cmd(ssh, cmd, wait=1):
    stdin, stdout, stderr = ssh.exec_command(cmd)
    stdout.channel.recv_exit_status()
    out = stdout.read().decode().strip()
    err = stderr.read().decode().strip()
    if out:
        print("[OUT]", out)
    if err:
        print("[ERR]", err)
    return out


# ---------- SFTP HELPERS ----------
def sftp_mkdir_p(sftp, remote_path):
    dirs = []
    path = remote_path
    while True:
        try:
            sftp.stat(path)
            break
        except Exception:
            dirs.append(path)
            path = path.rsplit("/", 1)[0]
            if not path or path == remote_path:
                break
    for d in reversed(dirs):
        try:
            sftp.mkdir(d)
        except Exception:
            pass


def upload_dir(sftp, local, remote):
    sftp_mkdir_p(sftp, remote)
    for item in os.listdir(local):
        local_path  = os.path.join(local, item)
        remote_path = remote + "/" + item
        if os.path.isdir(local_path):
            upload_dir(sftp, local_path, remote_path)
        else:
            print(f"  [UPLOAD] {item}")
            sftp.put(local_path, remote_path)


# ---------- WAIT FOR REBOOT ----------
def wait_for_reboot(host, port=22, timeout=120):
    print(f"[+] Waiting for {host} to come back online...")
    deadline = time.time() + timeout
    time.sleep(5)
    while time.time() < deadline:
        try:
            s = socket.create_connection((host, port), timeout=3)
            s.close()
            print("[+] PC is back online. Verifying app...")
            time.sleep(5)
            ssh = connect()
            result = exec_cmd(
                ssh,
                f"powershell -Command \""
                f"$p = Get-WmiObject Win32_Process | "
                f"Where-Object {{$_.CommandLine -like '*{ENTRY_SCRIPT}*'}}; "
                f"if ($p) {{ Write-Output 'RUNNING' }} else {{ Write-Output 'NOT FOUND' }}\""
            )
            ssh.close()
            if "RUNNING" in result:
                print(f"[OK] App is RUNNING on {host}")
            else:
                print("[FAIL] App did NOT start after reboot.")
                print(f"       Check Task Scheduler on the target PC.")
                print(f"       Current PYTHON_PATH: '{PYTHON_PATH}'")
            return
        except (socket.timeout, ConnectionRefusedError, OSError):
            pass
        time.sleep(3)
    print("[TIMEOUT] PC did not come back online within", timeout, "seconds.")


# ---------- DEPLOY ----------
def deploy():
    print("\n===== DEPLOY START =====")
    ssh  = connect()
    sftp = ssh.open_sftp()

    # 1. Kill any running instance
    print("[+] Stopping old app...")
    exec_cmd(
        ssh,
        f'powershell -Command "Get-WmiObject Win32_Process | '
        f'Where-Object {{$_.CommandLine -like \'*{ENTRY_SCRIPT}*\'}} | '
        f'ForEach-Object {{$_.Terminate()}}; Start-Sleep -Seconds 5"'
    )

    # 2. Clean remote directory with retry loop
    print("[+] Cleaning remote folder...")
    exec_cmd(
        ssh,
        f'powershell -Command "'
        f'$max = 5; $i = 0; '
        f'while ($i -lt $max) {{ '
        f'  try {{ '
        f'    if (Test-Path \'{REMOTE_DIR}\') {{ Remove-Item -Recurse -Force \'{REMOTE_DIR}\' }}; '
        f'    New-Item -ItemType Directory -Force \'{REMOTE_DIR}\' | Out-Null; '
        f'    break '
        f'  }} catch {{ $i++; Start-Sleep -Seconds 2 }} '
        f'}}"'
    )

    # 3. Upload files
    print("[+] Uploading files...")
    upload_dir(sftp, LOCAL_DIR, REMOTE_DIR)
    sftp.close()

    # 4. Register launcher in Task Scheduler (runs at boot, no login needed)
    script_path = REMOTE_DIR.replace("/", "\\") + "\\" + ENTRY_SCRIPT
    python_path = PYTHON_PATH.replace("/", "\\")
    log_path    = REMOTE_DIR.replace("/", "\\") + "\\app.log"
    work_dir    = REMOTE_DIR.replace("/", "\\")

    print("[+] Registering app in Task Scheduler...")
    task_cmd = (
        f'powershell -Command "'
        f'$action  = New-ScheduledTaskAction '
        f'  -Execute \'{python_path}\' '
        f'  -Argument \'{script_path}\' '
        f'  -WorkingDirectory \'{work_dir}\'; '
        f'$trigger = New-ScheduledTaskTrigger -AtStartup; '
        f'$settings = New-ScheduledTaskSettingsSet '
        f'  -ExecutionTimeLimit 0 '
        f'  -RestartCount 3 '
        f'  -RestartInterval (New-TimeSpan -Minutes 1); '
        f'$principal = New-ScheduledTaskPrincipal '
        f'  -UserId SYSTEM '
        f'  -LogonType ServiceAccount '
        f'  -RunLevel Highest; '
        f'Unregister-ScheduledTask -TaskName DeployedApp -Confirm:$false -ErrorAction SilentlyContinue; '
        f'Register-ScheduledTask '
        f'  -TaskName DeployedApp '
        f'  -Action $action '
        f'  -Trigger $trigger '
        f'  -Settings $settings '
        f'  -Principal $principal '
        f'  -Force | Out-Null; '
        f'Write-Output OK"'
    )
    exec_cmd(ssh, task_cmd)

    # 5. Reboot the remote PC
    print("[+] Rebooting remote PC...")
    exec_cmd(ssh, 'powershell -Command "Restart-Computer -Force"')

    ssh.close()
    print("===== DEPLOY DONE — PC IS REBOOTING =====")
    print(f"     App will auto-start after reboot.")
    print(f"     Logs will be at: {log_path}")
    print()


# ---------- WATCH MODE ----------
def watch_mode():
    print("Watch mode — checking every", CHECK_INTERVAL, "seconds...")
    last_hash = ""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            last_hash = f.read().strip()
    while True:
        try:
            current_hash = get_hash(LOCAL_DIR)
            if current_hash != last_hash:
                print("\n[+] Change detected! Deploying...")
                deploy()
                save_hash()
                last_hash = current_hash
                wait_for_reboot(HOST)
            else:
                print("[=] No changes")
        except Exception as e:
            print("[ERROR]", str(e))
        time.sleep(CHECK_INTERVAL)


def save_hash():
    with open(STATE_FILE, "w") as f:
        f.write(get_hash(LOCAL_DIR))


def main():
    if "--watch" in sys.argv:
        watch_mode()
    else:
        print("Deploying now...")
        deploy()
        save_hash()
        wait_for_reboot(HOST)


if __name__ == "__main__":
    main()