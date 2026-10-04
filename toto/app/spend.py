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


def typical_video() -> float:
    """Average cost of the last 5 videos that cost something (a fair 'next video' estimate)."""
    with db.connect() as c:
        rows = c.execute("SELECT video_id, SUM(usd) t FROM spend WHERE video_id IS NOT NULL "
                         "GROUP BY video_id HAVING t > 0.5 ORDER BY MAX(id) DESC LIMIT 5").fetchall()
    if len(rows) < 2:
        return DEFAULT_VIDEO_USD
    return round(sum(float(r["t"]) for r in rows) / len(rows), 2)


def can_start_new() -> tuple[bool, str]:
    spent, cap, nxt = month_total(), budget(), typical_video()
    if spent + nxt > cap:
        why = (f"Monthly budget: ${spent:.2f} spent of ${cap:.0f}; a new video costs about "
               f"${nxt:.2f}. Raise it with /budget {int(cap + 20)} or wait for next month.")
        _alert_once(f"spend_block_{month_key()}", f"⛔ New videos paused. {why}")
        return False, why
    return True, ""


def can_continue(extra: float = 0.0) -> tuple[bool, str]:
    """May a render spend `extra` more dollars now?"""
    spent, cap = month_total(), budget()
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
    lines.append("Google's own bill: aistudio.google.com → Spend (set a Monthly spend cap there too).")
    return "\n".join(lines)
