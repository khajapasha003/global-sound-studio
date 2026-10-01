"""
app/notify.py
─────────────
One place to send a Telegram message to the operator. Used for password-reset
codes, finished renders and failed jobs. Never raises: a notification that
cannot be delivered must not break the request or job that sent it.
"""
import os

import requests

from app import db


def telegram_config() -> tuple[str, str]:
    token = os.getenv("TELEGRAM_BOT_TOKEN") or db.get_config("TELEGRAM_BOT_TOKEN")
    chat = os.getenv("TELEGRAM_CHAT_ID") or db.get_config("TELEGRAM_CHAT_ID")
    return token or "", chat or ""


def telegram(text: str) -> bool:
    token, chat = telegram_config()
    if not token or not chat:
        return False
    try:
        r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage",
                          json={"chat_id": chat, "text": text}, timeout=10)
        return r.ok
    except Exception as e:
        print(f"telegram send failed: {e}")
        return False
