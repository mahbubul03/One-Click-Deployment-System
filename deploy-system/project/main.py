import requests
import time
import logging
from datetime import datetime

# --- Config ---
CITY     = "Dhaka"
INTERVAL = 30        # seconds
LOG_FILE = "app.log"

# --- Logger Setup ---
logging.basicConfig(
    level=logging.INFO,
    format="%(message)s",
    handlers=[
        logging.FileHandler(LOG_FILE, encoding="utf-8"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger()

def get_temp(city):
    url = f"https://wttr.in/{city}?format=j1"
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            return data["current_condition"][0]["temp_C"]
        else:
            logger.info(f"  [ERROR] API returned status: {response.status_code}")
            return None
    except requests.exceptions.RequestException as e:
        logger.info(f"  [ERROR] Network error: {e}")
        return None

def main():
    logger.info(f"[START] City: {CITY} | Interval: {INTERVAL}s | Log: {LOG_FILE}")
    logger.info("[INFO] Press Ctrl+C to stop.\n")
    try:
        while True:
            now  = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            temp = get_temp(CITY)
            if temp is not None:
                logger.info(f"[{now}] Temp: {temp} C")
            else:
                logger.info(f"[{now}] Could not retrieve temperature.")
            time.sleep(INTERVAL)
    except KeyboardInterrupt:
        logger.info("\n[STOP] Logger stopped by user.")

if __name__ == "__main__":
    main()