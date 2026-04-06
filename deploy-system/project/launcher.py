import subprocess
import sys
import os

BASE_DIR     = os.path.dirname(os.path.abspath(__file__))
REQUIREMENTS = os.path.join(BASE_DIR, "requirements.txt")
MAIN_SCRIPT  = os.path.join(BASE_DIR, "main.py")
LOG_FILE     = os.path.join(BASE_DIR, "app.log")  # single log file

def log(msg):
    with open(LOG_FILE, "a") as f:
        f.write(msg + "\n")
    print(msg)

def install_requirements():
    if not os.path.exists(REQUIREMENTS):
        log("[LAUNCHER] No requirements.txt found — skipping install.")
        return
    log("[LAUNCHER] Checking requirements...")
    result = subprocess.run(
        [sys.executable, "-m", "pip", "install", "-r", REQUIREMENTS],
        capture_output=True,
        text=True
    )
    if result.returncode == 0:
        log("[LAUNCHER] Dependencies OK.")
    else:
        log("[LAUNCHER] pip install failed:")
        log(result.stderr)
        sys.exit(1)

def run_main():
    log("[LAUNCHER] Starting main.py...\n")
    subprocess.run([sys.executable, MAIN_SCRIPT])

if __name__ == "__main__":
    install_requirements()
    run_main()