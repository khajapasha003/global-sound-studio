"""
TEST 5 - TELEGRAM  --  pipeline step 8, the approval gate
─────────────────────────────────────────────────────────
  5.1  bot token valid (getMe)
  5.2  TELEGRAM_CHAT_ID is reachable by this bot (getChat)
  5.3  the approve/reject inline keyboard actually delivers  [needs --send]

5.3 is skipped by default because it posts a real message to your chat.
Run it deliberately:  python tests/test_5_telegram.py --send

This is the gate that stops the bot publishing unattended, so it is worth
testing properly before the first real run.
"""
import sys
import requests
from _harness import ok, bad, skip, warn, is_placeholder


def _base():
    from config import TELEGRAM_TOKEN
    if is_placeholder(TELEGRAM_TOKEN):
        return None
    return f"https://api.telegram.org/bot{TELEGRAM_TOKEN}"


def test_bot_token():
    b = _base()
    if b is None:
        return skip("5.1  bot token", "TELEGRAM_BOT_TOKEN not set")
    try:
        r = requests.get(f"{b}/getMe", timeout=15)
    except requests.RequestException as e:
        return bad("5.1  bot token", f"network error: {e}", "")

    if r.status_code == 401:
        return bad("5.1  bot token", "401 - token rejected",
                   "Get a fresh token from @BotFather and paste it into .env")
    body = r.json()
    if not body.get("ok"):
        return bad("5.1  bot token", str(body.get("description")), "")
    me = body["result"]
    return ok("5.1  bot token", f"@{me.get('username')} (id {me.get('id')})")


def test_chat_reachable():
    """
    The single most common Telegram failure: the bot has never been spoken to,
    so it cannot message you. getChat surfaces that before a 3-minute video
    render is wasted.
    """
    from config import TELEGRAM_CHAT_ID
    b = _base()
    if b is None or is_placeholder(TELEGRAM_CHAT_ID):
        return skip("5.2  chat reachable", "token or chat id not set")
    try:
        r = requests.get(f"{b}/getChat", params={"chat_id": TELEGRAM_CHAT_ID}, timeout=15)
    except requests.RequestException as e:
        return bad("5.2  chat reachable", f"network error: {e}", "")

    body = r.json()
    if not body.get("ok"):
        desc = str(body.get("description"))
        fix = ("Open Telegram, search your bot, press START and send it any message. "
               "Then get your numeric id from @userinfobot and put it in TELEGRAM_CHAT_ID.")
        if "chat not found" in desc.lower():
            return bad("5.2  chat reachable", "chat not found", fix)
        return bad("5.2  chat reachable", desc, fix)
    chat = body["result"]
    who = chat.get("username") or chat.get("title") or chat.get("first_name") or "?"
    return ok("5.2  chat reachable", f"{chat.get('type')} '{who}' id={chat.get('id')}")


def test_approval_keyboard(send=False):
    """Post the same inline keyboard approval.py uses and confirm delivery."""
    from config import TELEGRAM_CHAT_ID
    if not send:
        return skip("5.3  approval keyboard",
                    "not sent (default) - re-run with --send to post a real test message")
    b = _base()
    if b is None or is_placeholder(TELEGRAM_CHAT_ID):
        return skip("5.3  approval keyboard", "token or chat id not set")

    keyboard = {"inline_keyboard": [[
        {"text": "TEST - Approve", "callback_data": "approve"},
        {"text": "TEST - Reject",  "callback_data": "reject"},
    ]]}
    try:
        r = requests.post(f"{b}/sendMessage", timeout=20, json={
            "chat_id": TELEGRAM_CHAT_ID,
            "text": "Toto & Mimi bot - connection test.\n"
                    "If you can see these two buttons, the approval gate works. "
                    "You do not need to press anything.",
            "reply_markup": keyboard,
        })
    except requests.RequestException as e:
        return bad("5.3  approval keyboard", f"network error: {e}", "")

    body = r.json()
    if not body.get("ok"):
        return bad("5.3  approval keyboard", str(body.get("description")),
                   "Bot cannot post to this chat - press START in the chat first")
    mid = body["result"]["message_id"]
    return ok("5.3  approval keyboard",
              f"delivered as message {mid} - check your phone, buttons should be visible")


def run(send=False):
    from _harness import timed
    results = [timed(test_bot_token), timed(test_chat_reachable)]
    results.append(test_approval_keyboard(send=send))
    return results


if __name__ == "__main__":
    from run_all import report
    report("TEST 5 - TELEGRAM", run(send="--send" in sys.argv))
