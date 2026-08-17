"""
pipeline/approval.py
────────────────────
Step 8: Send the finished video + thumbnail to a Telegram chat for approval.

Flow:
  1. Send thumbnail photo with caption
  2. Send the video file
  3. Send an inline keyboard: ✅ Approve / ❌ Reject
  4. Block until the operator taps a button (timeout = 1 hour)

Returns True if approved, False if rejected or timed out.

Requires:
  TELEGRAM_BOT_TOKEN  in .env
  TELEGRAM_CHAT_ID    in .env  (your personal Telegram ID or group)
"""
import sys, time
from pathlib import Path
import requests
from config import TELEGRAM_TOKEN, TELEGRAM_CHAT_ID

_BASE = lambda: f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"
_TIMEOUT_SEC = 3600   # 1 hour


def _check_config():
    if not TELEGRAM_TOKEN or not TELEGRAM_CHAT_ID:
        sys.exit("ERROR: TELEGRAM_BOT_TOKEN / TELEGRAM_CHAT_ID not set in .env")


def _send_photo(path: Path, caption: str) -> int:
    """Send a photo. Returns message_id."""
    with path.open("rb") as f:
        r = requests.post(
            f"{_BASE()}/sendPhoto",
            data={"chat_id": TELEGRAM_CHAT_ID, "caption": caption},
            files={"photo": f},
            timeout=60,
        )
    r.raise_for_status()
    return r.json()["result"]["message_id"]


def _send_video(path: Path) -> int:
    """Send a video file. Returns message_id."""
    with path.open("rb") as f:
        r = requests.post(
            f"{_BASE()}/sendVideo",
            data={"chat_id": TELEGRAM_CHAT_ID,
                  "supports_streaming": True},
            files={"video": f},
            timeout=300,
        )
    r.raise_for_status()
    return r.json()["result"]["message_id"]


def _send_approval_keyboard(caption: str) -> int:
    """Send a message with Approve / Reject inline buttons. Returns message_id."""
    keyboard = {
        "inline_keyboard": [[
            {"text": "✅ Approve & Upload", "callback_data": "approve"},
            {"text": "❌ Reject",           "callback_data": "reject"},
        ]]
    }
    import json
    r = requests.post(
        f"{_BASE()}/sendMessage",
        json={
            "chat_id":      TELEGRAM_CHAT_ID,
            "text":         caption,
            "reply_markup": keyboard,
        },
        timeout=15,
    )
    r.raise_for_status()
    return r.json()["result"]["message_id"]


def _poll_for_decision(timeout: int = _TIMEOUT_SEC) -> str:
    """
    Long-poll the Telegram getUpdates endpoint until we see an
    approve/reject callback, or time out.
    Returns "approve" | "reject" | "timeout".
    """
    offset = None
    deadline = time.time() + timeout

    while time.time() < deadline:
        remaining = int(deadline - time.time())
        poll_timeout = min(30, remaining)
        if poll_timeout <= 0:
            break

        params = {"timeout": poll_timeout, "allowed_updates": ["callback_query"]}
        if offset is not None:
            params["offset"] = offset

        try:
            r = requests.get(f"{_BASE()}/getUpdates",
                             params=params, timeout=poll_timeout + 5)
            r.raise_for_status()
        except requests.RequestException as e:
            print(f"   [WARN] Telegram poll error: {e} – retrying...")
            time.sleep(5)
            continue

        for upd in r.json().get("result", []):
            offset = upd["update_id"] + 1
            cb = upd.get("callback_query")
            if cb and cb.get("data") in ("approve", "reject"):
                # Acknowledge the callback
                requests.post(f"{_BASE()}/answerCallbackQuery",
                              json={"callback_query_id": cb["id"]},
                              timeout=5)
                return cb["data"]

    return "timeout"


def request_approval(video_path: Path, thumb_path: Path, caption: str) -> bool:
    """
    Full approval flow. Returns True if approved, False otherwise.
    """
    _check_config()

    print("   Sending thumbnail to Telegram...")
    _send_photo(thumb_path, caption)

    print("   Sending video preview to Telegram...")
    _send_video(video_path)

    msg = (f"{caption}\n\n"
           "👆 Review the video above, then tap a button:")
    _send_approval_keyboard(msg)

    print("   Waiting for approval (up to 1 hour)...")
    decision = _poll_for_decision()

    if decision == "approve":
        print("   ✅ Approved!")
        return True
    elif decision == "reject":
        print("   ❌ Rejected by operator.")
        return False
    else:
        print("   ⏰ Timed out waiting for approval.")
        return False
