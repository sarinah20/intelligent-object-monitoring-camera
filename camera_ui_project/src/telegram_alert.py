import os
import time
import cv2
import requests


def _load_env_file(env_path=".env"):
    """Load key=value pairs from a local .env file into os.environ if unset."""
    if not os.path.exists(env_path):
        return
    with open(env_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()

BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")


def send_telegram_alert(message):
    if not BOT_TOKEN or not CHAT_ID:
        print("[WARNING] Telegram credentials not configured in .env")
        return

    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": message,
    }

    try:
        requests.post(url, data=payload, timeout=10)
    except Exception:
        print("[WARNING] Telegram alert failed")


def send_telegram_photo(frame, caption="Smart Camera Alert"):
    if not BOT_TOKEN or not CHAT_ID:
        print("[WARNING] Telegram credentials not configured in .env")
        return

    try:
        # create folder for temporary alert images
        os.makedirs("temp_images", exist_ok=True)

        # unique filename so multiple alerts don't collide
        filename = f"alert_{int(time.time()*1000)}.jpg"
        img_path = os.path.join("temp_images", filename)

        # save frame
        cv2.imwrite(img_path, frame)

        # telegram api
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendPhoto"

        with open(img_path, "rb") as img:
            files = {"photo": img}
            data = {"chat_id": CHAT_ID, "caption": caption}

            requests.post(url, files=files, data=data, timeout=15)

        # cleanup image
        os.remove(img_path)

    except Exception as e:
        print("Telegram photo error:", e)
