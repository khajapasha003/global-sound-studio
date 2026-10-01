import requests
import os
import time
import logging
import sys

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

def send_telegram_alert(message):
    token = os.environ.get("TELEGRAM_BOT_TOKEN")
    chat_id = os.environ.get("TELEGRAM_CHAT_ID")
    if not token or not chat_id:
        logging.warning("Telegram credentials missing, cannot send alert.")
        return
    
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    try:
        requests.post(url, json={"chat_id": chat_id, "text": f"🚨 [TotoMimi ALERT] {message}"})
    except Exception as e:
        logging.error(f"Failed to send telegram alert: {e}")

def check_health(url):
    try:
        response = requests.get(url, timeout=10)
        if response.status_code == 200:
            data = response.json()
            if data.get("ready"):
                return True, "Healthy"
            return False, f"Degraded: {data.get('services')}"
        return False, f"HTTP {response.status_code}"
    except Exception as e:
        return False, str(e)

def main():
    target_url = os.environ.get("PRODUCTION_URL", "https://totomimi.com")
    health_url = f"{target_url}/api/health"
    
    logging.info(f"Starting production monitor for {health_url}")
    
    consecutive_failures = 0
    threshold = 3
    
    while True:
        is_healthy, status = check_health(health_url)
        
        if is_healthy:
            if consecutive_failures > 0:
                send_telegram_alert(f"System recovered at {target_url}")
            consecutive_failures = 0
            logging.info("System is healthy.")
        else:
            consecutive_failures += 1
            logging.error(f"Health check failed ({consecutive_failures}/{threshold}): {status}")
            
            if consecutive_failures == threshold:
                send_telegram_alert(f"CRITICAL: System at {target_url} is down or degraded. Error: {status}")
        
        time.sleep(60)

if __name__ == "__main__":
    main()
