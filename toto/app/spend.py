"""
app/spend.py
────────────
What the Gemini API has cost this month, and the guard that keeps it inside a
monthly budget.

Every paid call (song, image, Veo seconds, paid text) is recorded with the price
from config.py. These are estimates of Google's bill, written the moment the call
is made, so the guard reacts at once; Google's own Spend page can lag ~10 minutes.

  * Telegram alerts once each at 50 %, 80 % and 100 % of the budget
  * no new video is started when this month's spend plus a typical video
    would pass the budget; no render continues once the budget is used up
  * /cost shows the month so far, /budget <usd> changes the budget
"""
from __future__ import annotations

import datetime as dt
import re

import config
from app import db, notify

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
ALERT_STEPS = (50, 80, 100)
DEFAULT_VIDEO_USD = 6.0          # used until a few videos have real costs


def month_key(now: dt.datetime | None = None) -> str:
    return (now or dt.datetime.now(IST)).astimezone(IST).strftime("%Y-%m")


def budget() -> float:
    try:
        return float(db.get_config("monthly_budget_usd", "") or config.MONTHLY_BUDGET_USD)
    except ValueError:
        return config.MONTHLY_BUDGET_USD


def set_budget(usd: float):
    if not 1 <= usd <= 10_000:
        raise ValueError("Budget must be between 1 and 10000 dollars")
    db.set_config("monthly_budget_usd", f"{usd:g}")


def inr(usd: float) -> str:
    return f"₹{usd * config.USD_TO_INR:,.0f}"


def record(kind: str, units: float, usd: float, video_id: int | None = None, note: str = ""):
    """Write one paid call and send any budget alert it crosses. Never raises."""
    try:
        with db.connect() as c:
            c.execute("INSERT INTO spend (ts, month, video_id, kind, units, usd, note) "
                      "VALUES (?,?,?,?,?,?,?)",
                      (db.now(), month_key(), video_id, kind, float(units), round(float(usd), 4), note))
        check_alerts()
    except Exception as e:                      # accounting must never break a render
        print(f"spend not recorded: {e}")


def month_total(month: str | None = None) -> float:
    with db.connect() as c:
        r = c.execute("SELECT COALESCE(SUM(usd), 0) t FROM spend WHERE month=?",
                      (month or month_key(),)).fetchone()
    return round(float(r["t"]), 2)


def video_total(video_id: int) -> float:
    with db.connect() as c:
        r = c.execute("SELECT COALESCE(SUM(usd), 0) t FROM spend WHERE video_id=?", (video_id,)).fetchone()
    return round(float(r["t"]), 2)


def by_kind(month: str | None = None) -> dict:
    with db.connect() as c:
        rows = c.execute("SELECT kind, SUM(units) u, SUM(usd) t FROM spend WHERE month=? GROUP BY kind",
                         (month or month_key(),)).fetchall()
    return {r["kind"]: (float(r["u"]), round(float(r["t"]), 2)) for r in rows}


def count(kind: str, since_iso: str) -> int:
    """How many paid calls of one kind were recorded since a time (e.g. Veo shots today)."""
    with db.connect() as c:
        return int(c.execute("SELECT COUNT(*) n FROM spend WHERE kind=? AND ts >= ?",
                             (kind, since_iso)).fetchone()["n"])


def parse_amount(text: str) -> float:
    """'10', '$10', '₹2000', '2000 rs', '2,000 INR' → dollars."""
    raw = text.strip().lower().replace(",", "")
    rupees = bool(re.search(r"₹|(?<![a-z])rs\b|inr|rupee", raw))
    nums = re.findall(r"\d+(?:\.\d+)?", raw)
    if len(nums) != 1:
        raise ValueError(f"'{text.strip()}' is not an amount")
    return round(float(nums[0]) / config.USD_TO_INR, 2) if rupees else float(nums[0])


def typical_video() -> float:
    """Average cost of the last 5 videos that cost something (a fair 'next video' estimate)."""
    try:
        from config import resolved_provider
        vmode = db.get_config("video_mode", "") or resolved_provider("video")
        if vmode == "kenburns":
            return round(float(config.IMAGE_PRICE) * 11, 2)
    except Exception:
        pass
    with db.connect() as c:
        rows = c.execute("SELECT video_id, SUM(usd) t FROM spend WHERE video_id IS NOT NULL "
                         "GROUP BY video_id HAVING t > 0.5 ORDER BY MAX(id) DESC LIMIT 5").fetchall()
    if len(rows) < 2:
        return DEFAULT_VIDEO_USD
    return round(sum(float(r["t"]) for r in rows) / len(rows), 2)


# ── prepaid credits (Gemini API "Prepay": Google stops every call at $0) ─────

TOP_UP = "AI Studio → Billing → Buy credits (minimum $5), then send /credits <new balance>"


def is_credits_disabled() -> bool:
    """True if prepaid credits checking was explicitly disabled (/credits off)
    or if Ken Burns / free animation mode is active."""
    if db.get_config("credits_disabled", "") == "1":
        return True
    try:
        from pipeline import runner
        return runner.video_mode() in ("kenburns", "free")
    except Exception:
        return db.get_config("video_mode", "") in ("kenburns", "free")


def set_credits(usd: float):
    """The prepaid balance AI Studio shows now; spending is counted down from it."""
    if not 0 <= usd <= 5000:
        raise ValueError("Credits must be between 0 and 5000 dollars")
    with db.connect() as c:                    # count spend AFTER this row (timestamps are per second)
        last = c.execute("SELECT COALESCE(MAX(id), 0) m FROM spend").fetchone()["m"]
    db.set_config("credits_disabled", "0")
    db.set_config("prepaid_usd", f"{usd:g}")
    db.set_config("prepaid_after_id", str(last))
    db.set_config("prepaid_at", db.now())
    db.set_config("credits_depleted_at", "")


def clear_credits():
    """Clear prepaid credits tracking so it never blocks renders."""
    for key in ("credits_depleted_at", "prepaid_usd", "prepaid_after_id", "prepaid_at"):
        db.set_config(key, "")
    db.set_config("credits_disabled", "1")
    with db.connect() as c:
        c.execute("DELETE FROM config WHERE key LIKE 'credit_block_%' OR key LIKE 'credit_low_%'")


def credits_left() -> float | None:
    """Estimated prepaid balance, or None if it was never entered (/credits)."""
    if is_credits_disabled():
        return None
    if db.get_config("credits_depleted_at", ""):
        return 0.0
    raw, after = db.get_config("prepaid_usd", ""), db.get_config("prepaid_after_id", "")
    if not raw or not after:
        return None
    with db.connect() as c:
        used = c.execute("SELECT COALESCE(SUM(usd), 0) t FROM spend WHERE id > ?", (int(after),)).fetchone()["t"]
    return round(float(raw) - float(used), 2)


def mark_depleted(source: str = ""):
    """Google answered 402: the prepaid balance is $0. Nothing starts until /credits."""
    if is_credits_disabled():
        return
    if not db.get_config("credits_depleted_at", ""):
        db.set_config("credits_depleted_at", db.now())
        notify.telegram(f"🛑 Gemini prepaid credits are used up{f' ({source})' if source else ''}. "
                        f"Every Gemini call stops until you top up: {TOP_UP}.")


def clear_depleted() -> bool:
    """A paid call worked again, so credits were topped up. The new balance is not
    known until /credits; the old count-down is dropped so it cannot block wrongly.
    True if it was marked used up."""
    if not db.get_config("credits_depleted_at", ""):
        return False
    for key in ("credits_depleted_at", "prepaid_usd", "prepaid_after_id", "prepaid_at"):
        db.set_config(key, "")
    return True


def _credits_block(need: float) -> str:
    if is_credits_disabled():
        return ""
    left = credits_left()
    if left is None or left >= need:
        return ""
    if db.get_config("credits_depleted_at", ""):
        return f"Gemini prepaid credits are used up. {TOP_UP}."
    return (f"Prepaid credits about ${left:.2f} left; this needs about ${need:.2f}. {TOP_UP}.")


def can_start_new() -> tuple[bool, str]:
    if is_credits_disabled():
        spent, cap = month_total(), budget()
        if spent > cap:
            why = (f"Monthly budget: ${spent:.2f} spent of ${cap:.0f}. "
                   f"Raise it with /budget {int(cap + 20)} or wait for next month.")
            return False, why
        return True, ""
    spent, cap, nxt = month_total(), budget(), typical_video()
    blocked = _credits_block(nxt)
    if blocked:
        _alert_once(f"credit_block_{db.get_config('prepaid_at', '')}_{db.get_config('credits_depleted_at', '')}",
                    f"⛔ New videos paused. {blocked}")
        return False, blocked
    if spent + nxt > cap:
        why = (f"Monthly budget: ${spent:.2f} spent of ${cap:.0f}; a new video costs about "
               f"${nxt:.2f}. Raise it with /budget {int(cap + 20)} or wait for next month.")
        _alert_once(f"spend_block_{month_key()}", f"⛔ New videos paused. {why}")
        return False, why
    return True, ""


def can_continue(extra: float = 0.0, credits: bool = True) -> tuple[bool, str]:
    """May a render spend `extra` more dollars now? (credits=False: budget only,
    for /check, which is how a top-up is proven to work)"""
    if is_credits_disabled():
        return True, ""
    spent, cap = month_total(), budget()
    blocked = _credits_block(max(extra, 0.01)) if credits else ""
    if blocked:
        return False, blocked + " Then Retry."
    if spent + extra > cap:
        return False, (f"Monthly budget reached: ${spent:.2f} spent, this step needs about ${extra:.2f}, "
                       f"budget ${cap:.0f}. /budget {int(cap + 20)} to raise it, then Retry.")
    return True, ""


def _alert_once(key: str, text: str):
    if db.get_config(key, ""):
        return
    db.set_config(key, db.now())
    notify.telegram(text)


def check_alerts():
    spent, cap, m = month_total(), budget(), month_key()
    left = credits_left()
    if left is not None and left < max(2.0, typical_video()):
        _alert_once(f"credit_low_{db.get_config('prepaid_at', '')}",
                    f"⚠️ Gemini prepaid credits low: about ${left:.2f} left ({inr(max(left, 0))}). "
                    f"{TOP_UP}.")
    for pct in ALERT_STEPS:
        if spent >= cap * pct / 100:
            icon = "🛑" if pct == 100 else "⚠️"
            _alert_once(f"spend_alert_{m}_{pct}",
                        f"{icon} Gemini spend reached {pct}% of this month's budget: "
                        f"${spent:.2f} of ${cap:.0f} ({inr(spent)} of {inr(cap)}).")


def report_text() -> str:
    m, spent, cap = month_key(), month_total(), budget()
    kinds = by_kind()
    names = {"song": "songs", "image": "images", "veo": "Veo seconds", "text": "paid text calls"}
    lines = [f"💰 {m}: ${spent:.2f} of ${cap:.0f} budget ({inr(spent)} of {inr(cap)}), "
             f"{(spent / cap * 100 if cap else 0):.0f}% used"]
    for k, (u, t) in sorted(kinds.items(), key=lambda kv: -kv[1][1]):
        lines.append(f"  {names.get(k, k)}: {u:g} → ${t:.2f}")
    with db.connect() as c:
        vids = c.execute("SELECT video_id, ROUND(SUM(usd), 2) t FROM spend WHERE month=? AND video_id "
                         "IS NOT NULL GROUP BY video_id ORDER BY video_id DESC LIMIT 5", (m,)).fetchall()
    if vids:
        lines.append("Last videos: " + ", ".join(f"#{r['video_id']} ${r['t']:.2f}" for r in vids))
    nxt = typical_video()
    lines.append(f"Next video about ${nxt:.2f} ({inr(nxt)}); room for {max(0, int((cap - spent) // nxt))} more "
                 f"this month. Change the budget: /budget 60")
    left = credits_left()
    if left is None:
        lines.append("Prepaid credits: not entered. After buying credits send /credits 10 "
                     "(the balance AI Studio shows), so videos never stop halfway.")
    else:
        lines.append(f"Prepaid credits left: about ${max(left, 0):.2f} ({inr(max(left, 0))})"
                     + (" — USED UP" if db.get_config("credits_depleted_at", "") else ""))
    lines.append("Google's own figures: aistudio.google.com → Billing.")
    return "\n".join(lines)
