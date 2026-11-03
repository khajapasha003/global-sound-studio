"""
app/autopilot.py
────────────────
Keeps the channel fed without anyone opening the dashboard. Every minute:

  1. an approved video with a publish slot  -> upload it to YouTube
  2. a video that is ready or was interrupted -> render it
  3. fewer than BUFFER videos in the pipeline -> pick a new topic, render it

The only human step is Telegram: approve / redo / reject each finished video
(and send the Suno MP3 when SONG_PROVIDER=manual). Approved videos take the
next free publish slot.

Spend guards: at most `max_per_day` renders started by the autopilot per day,
never more than `buffer` videos in flight, one job at a time, and a failed
step is not retried until you press Retry in Telegram.

Settings live in the config table (dashboard Admin Settings, or /pause and
/resume in Telegram). Autopilot starts PAUSED: send /resume when ready.
"""
from __future__ import annotations

import datetime as dt
import json
import re

from app import db, jobs

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

DEFAULTS = {
    "enabled": "0",
    "slots": "Daily 20:00",
    "buffer": "3",
    "max_per_day": "1",
    "lang": "balanced",
    "auto_approve": "0",
    "theme": ("original Toto & Mimi preschool learning-song series for ages 2-5: teach one "
              "clear idea per episode through a catchy chorus, simple actions, and a warm "
              "beginning-middle-end; use culturally natural language, never imitate another "
              "channel's characters, music, titles, or scripts"),
}

# Used when no Gemini key is available for fresh ideas. Evergreen, one per video.
TOPIC_BANK = [
    # Top YouTube Preschool Learning Topics (Ranked by High Global Search Volume)
    # 1. Colors & Shapes
    "colours of the rainbow", "shapes circle square triangle", "red yellow blue primary colours",
    "colourful balloons flying high", "shapes all around our home",
    # 2. Numbers & Counting (1 to 10 & 20)
    "counting mangoes 1 to 10", "counting colorful apples 1 to 20", "ten little fingers dancing",
    "counting stars in the night sky", "one two buckle my shoe",
    # 3. Vehicles & Transportation (Hyper-Viral for Toddlers)
    "wheels on the bus go round and round", "vehicles that go vroom", "fire truck to the rescue",
    "excavator and big construction trucks", "train chugga chugga choo choo", "traffic lights red yellow green",
    # 4. Animals & Sounds (Cocomelon & ChuChu TV Core Engagement)
    "wild animals and their sounds", "farm animals on old macdonald farm", "five little ducks swimming away",
    "sea creatures swimming under water", "birds singing in the morning sky", "insects and busy bees in the garden",
    "dinosaur stomp and roar",
    # 5. Daily Habits & Hygiene (High Parent Trust & Repeat Daily Views)
    "brushing teeth every morning", "washing hands with bubbly soap", "bath time fun with rubber duck",
    "clean up toys put them away", "eating yummy fruits and vegetables", "saying please and thank you",
    "bedtime lullaby sleep tight", "morning wake up sunshine habits",
    # 6. Movement, Action & Emotions (High Retention & Loop Sessions)
    "if you are happy and you know it", "head shoulders knees and toes", "freeze dance with toto and mimi",
    "finger family daddy finger mommy finger", "sharing toys with my best friend", "big and small fast and slow opposites",
    "rainy day jumping in mud puddles", "days of the week joyful song", "four seasons spring summer autumn winter",
]


# ── settings ────────────────────────────────────────────────────────────────

def setting(key: str) -> str:
    return db.get_config(f"autopilot_{key}", "") or DEFAULTS[key]


def set_setting(key: str, value: str):
    if key not in DEFAULTS:
        raise KeyError(key)
    if key == "slots":
        parse_slots(value)                       # validate before saving
    if key == "lang":
        import config
        choices = {"balanced", "global_balanced", "mla_top4", *config.ALL_LANGUAGES}
        if value not in choices:
            raise ValueError(f"lang must be 'balanced', 'global_balanced', 'mla_top4' or one of: {', '.join(config.ALL_LANGUAGES)}")
    if key == "auto_approve" and value not in ("0", "1"):
        raise ValueError("auto_approve must be '0' or '1'")
    if key in ("buffer", "max_per_day") and not (value.isdigit() and 0 < int(value) <= 20):
        raise ValueError(f"{key} must be a number from 1 to 20")
    db.set_config(f"autopilot_{key}", value.strip())


def settings() -> dict:
    return {k: setting(k) for k in DEFAULTS}


def _next_language() -> str:
    """Pick the least-represented channel, rotating deterministic ties."""
    import config

    preferred = setting("lang")
    if preferred not in ("balanced", "global_balanced"):
        return preferred

    langs = list(config.ALL_LANGUAGES) if preferred == "global_balanced" else list(config.LANGUAGES)
    counts = {lang: len(db.list_videos(lang=lang)) for lang in langs}
    least = min(counts.values()) if counts else 0
    tied = [lang for lang in langs if counts.get(lang, 0) == least]
    previous = db.get_config("autopilot_last_lang", "")
    start = (langs.index(previous) + 1) % len(langs) if previous in langs else 0
    ordered = langs[start:] + langs[:start]
    selected = next(lang for lang in ordered if lang in tied)
    db.set_config("autopilot_last_lang", selected)
    return selected


def _selected_languages() -> list[str]:
    import config

    preferred = setting("lang")
    if preferred == "global_balanced":
        return list(config.ALL_LANGUAGES)
    if preferred == "mla_top4":
        return ["en", "es", "pt", "hi"]
    return list(config.LANGUAGES) if preferred == "balanced" else [preferred]


# ── publish slots ───────────────────────────────────────────────────────────

def parse_slots(text: str) -> list[tuple[int, int, int]]:
    """'Mon 18:00, Fri 07:30' -> [(0, 18, 0), (4, 7, 30)] (weekday, hour, minute).
    'Daily 18:00' (or 'Everyday 18:00') means that time on all seven days."""
    out = []
    for part in re.split(r"[,;\n]+", text):
        part = part.strip().lower()
        if not part:
            continue
        m = re.fullmatch(r"(daily|every\s*day|[a-z]{3})[a-z]*\s+(\d{1,2}):(\d{2})", part)
        day = m.group(1) if m else ""
        every = day == "daily" or day.startswith("every")
        if not m or not (every or day in DAYS) or int(m.group(2)) > 23 or int(m.group(3)) > 59:
            raise ValueError(f"Bad slot {part!r}; use e.g. 'Mon 18:00, Fri 18:00' or 'Daily 18:00'")
        for wd in (range(7) if every else [DAYS.index(day)]):
            out.append((wd, int(m.group(2)), int(m.group(3))))
    if not out:
        raise ValueError("At least one publish slot is needed")
    return sorted(set(out))


def _taken() -> set[str]:
    with db.connect() as c:
        rows = c.execute("SELECT publish_at FROM videos WHERE publish_at IS NOT NULL AND publish_at != '' "
                         "AND stage IN ('approved', 'scheduled', 'published')").fetchall()
    out = set()
    for r in rows:
        try:
            out.add(dt.datetime.fromisoformat(r["publish_at"]).astimezone(IST).replace(second=0, microsecond=0).isoformat())
        except ValueError:
            pass
    return out


def free_slots(n: int = 1, now: dt.datetime | None = None) -> list[dt.datetime]:
    """The next n slots (IST) that no approved/scheduled video already holds.
    The first 2 hours are skipped so the upload has time to finish."""
    now = (now or dt.datetime.now(IST)).astimezone(IST)
    earliest = now + dt.timedelta(hours=2)
    slots, taken, out = parse_slots(setting("slots")), _taken(), []
    day = earliest.replace(hour=0, minute=0, second=0, microsecond=0)
    for _ in range(400):                         # > a year of days
        for wd, h, m in slots:
            if day.weekday() != wd:
                continue
            t = day.replace(hour=h, minute=m)
            if t > earliest and t.isoformat() not in taken:
                out.append(t)
                if len(out) == n:
                    return out
        day += dt.timedelta(days=1)
    return out


def next_free_slot(now: dt.datetime | None = None) -> dt.datetime:
    return free_slots(1, now)[0]


# ── topics ──────────────────────────────────────────────────────────────────

def short_times() -> list[tuple[int, int]]:
    import config
    try:
        out = sorted({(int(h), int(m)) for h, m in
                      (t.strip().split(":") for t in config.SHORT_TIMES.split(",") if t.strip())})
        if out and all(0 <= h < 24 and 0 <= m < 60 for h, m in out):
            return out
    except ValueError:
        pass
    return [(7, 30), (17, 30)]


def short_slots(after: dt.datetime, n: int) -> list[dt.datetime]:
    """The next n free Shorts times (SHORT_TIMES, IST) at least 12 h after the video,
    never two Shorts at the same time (taken times are read from the shorts table)."""
    with db.connect() as c:
        taken = {dt.datetime.fromisoformat(r["publish_at"]).astimezone(IST).replace(second=0, microsecond=0)
                 for r in c.execute("SELECT publish_at FROM shorts WHERE publish_at IS NOT NULL "
                                    "AND publish_at != ''")}
    start = after.astimezone(IST) + dt.timedelta(hours=12)
    out, day = [], start.date()
    for _ in range(400):
        for h, m in short_times():
            t = dt.datetime.combine(day, dt.time(h, m), tzinfo=IST)
            if t >= start and t not in taken and len(out) < n:
                out.append(t)
        if len(out) >= n:
            break
        day += dt.timedelta(days=1)
    return out


def _slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:40]


def queue_topic(topic: str, source: str = "autopilot") -> int:
    preferred = setting("lang")
    if preferred == "mla_top4":
        langs = ["en", "es", "pt", "hi"]
        primary_lang = "en"
    else:
        primary_lang = _next_language()
        langs = [primary_lang]
    base = _slug(topic) or "song"
    slug, n = base, 2
    existing = {s["slug"] for s in db.list_songs()}
    while slug in existing:
        slug, n = f"{base}-{n}", n + 1
    song_id = db.create_song(slug, topic, "", langs)
    db.audit(source, "topic_queued", f"{slug}: {topic} ({', '.join(langs)})")
    return next(v["id"] for v in db.list_videos(lang=primary_lang) if v["song_id"] == song_id)


def _used_topics() -> set[str]:
    return {s["topic"].strip().lower() for s in db.list_songs()}


def pick_topic() -> str:
    """A fresh idea from Gemini when a key is present, else the next unused bank topic."""
    used = _used_topics()
    try:
        import config
        if config.GEMINI_API_KEY:
            from pipeline import gemini
            raw = gemini.plan_json(
                "You plan a high-growth kids YouTube channel competing with Cocomelon and ChuChu TV. Reply with JSON only.",
                f"Channel theme: {setting('theme')}.\nAlready made (do not repeat or near-repeat): "
                f"{sorted(used)[:200]}.\nSuggest 5 high-CTR, viral, evergreen toddler song topics (ages 2-5). "
                "Focus on universal concepts: counting, colors, vehicles, daily habits, animals, or phonics. "
                'JSON: {"topics": ["...", "..."]}')
            for t in json.loads(raw).get("topics", []):
                if isinstance(t, str) and 3 <= len(t) <= 80 and t.strip().lower() not in used:
                    return t.strip()
    except Exception as e:
        db.log(f"Autopilot: topic idea call failed ({e}); using the topic bank", level="warn",
               stage="autopilot")
    for t in TOPIC_BANK:
        if t.lower() not in used:
            return t
    return f"{TOPIC_BANK[len(used) % len(TOPIC_BANK)]} part {len(used) // len(TOPIC_BANK) + 1}"


# ── operator actions from Telegram ──────────────────────────────────────────

def redo_visuals(video_id: int):
    """Keep the plan and song, throw away images/clips/final so they render again.
    (The shared signature close-up in output/_brand is kept.)"""
    import shutil
    from pipeline import runner
    v = db.get_video(video_id)
    job = runner.job_dir_for(v)
    for d in ("images", "clips", "work", "shots"):
        shutil.rmtree(job / d, ignore_errors=True)
    if (job / "job.json").exists():
        p = runner._load(job)
        for k in ("veo", "veo_report", "qc"):
            p.pop(k, None)
        runner._save(job, p)
    for f in list(job.glob("final*.mp4")) + list(job.glob("short_*.mp4")) + \
            [job / "thumbnail.jpg", job / "preview_480p.mp4"]:
        f.unlink(missing_ok=True)
    with db.connect() as c:
        c.execute("DELETE FROM shorts WHERE video_id=?", (video_id,))
    db.update_video(video_id, video_path="", thumb_path="", error="")
    db.set_stage(video_id, "song_ready")
    allow_retry(video_id)


def wait_for_quota(video_id: int | None, until: dt.datetime):
    """Google's per-day limit is used up: no render starts before `until`, then this
    video is retried by itself (its finished shots are reused, nothing paid twice)."""
    w = quota_wait() or {"videos": []}
    w["until"] = max(until.astimezone(dt.timezone.utc).isoformat(), w.get("until", ""))
    w["videos"] = sorted(set(w["videos"]) | ({int(video_id)} if video_id else set()))
    db.set_config("quota_wait", json.dumps(w))


def quota_wait() -> dict | None:
    try:
        w = json.loads(db.get_config("quota_wait", "") or "null")
        return w if isinstance(w, dict) and w.get("until") else None
    except ValueError:
        return None


# Stops that are not a fault of the video: Google's limits, the prepaid credits
# running out, a server restart. These are retried by themselves (at most a few
# times a day each); finished steps are files on disk, so nothing is paid twice.
TRANSIENT = ("(429)", "(402)", "DailyLimit", "prepayment credits", "stopped unexpectedly",
             "Google busy", "high demand", "try again later", "(500)", "(502)", "(503)", "(504)",
             "no answer from Google")
AUTO_RETRIES_PER_DAY = 3


def auto_retry(now_ist: dt.datetime) -> list[int]:
    from app import notify
    credits_ok = not db.get_config("credits_depleted_at", "")
    day, out = now_ist.date().isoformat(), []
    for v in db.list_videos(stage="failed"):
        why = v.get("error") or ""
        if not any(t in why for t in TRANSIENT):
            continue
        if ("(402)" in why or "prepayment credits" in why) and not credits_ok:
            continue
        last = _last_job(v["id"], "render")
        if last is None or last["status"] != "failed":
            continue
        try:
            mark = json.loads(db.get_config(f"auto_retry_{v['id']}", "") or "{}")
        except ValueError:
            mark = {}
        if mark.get("job") == last["id"]:
            continue                             # already retried after this failure
        n = mark.get("n", 0) if mark.get("day") == day else 0
        if n >= AUTO_RETRIES_PER_DAY:
            continue
        db.set_config(f"auto_retry_{v['id']}", json.dumps({"job": last["id"], "day": day, "n": n + 1}))
        allow_retry(v["id"])
        out.append(v["id"])
    if out:
        notify.telegram(f"🔁 Continuing #{', #'.join(map(str, out))} by itself (it stopped for a Google "
                        "limit, credits or a server restart, not a fault). Finished parts are reused.")
    return out


def allow_retry(video_id: int):
    """Clear the 'do not retry' guard; a failed render goes back to the queue."""
    db.set_config(f"autopilot_retry_ok_{video_id}", db.now())
    v = db.get_video(video_id)
    if v and v["stage"] == "failed":
        from pipeline import runner
        has_song = runner.song_file(runner.job_dir_for(v)) is not None
        db.set_stage(video_id, "song_ready" if has_song else "planned", error="")


# ── the tick ────────────────────────────────────────────────────────────────

RENDER_READY = ("planned", "song_ready")
RENDER_MID = ("timed", "images_done", "clips_done", "assembled")
IN_FLIGHT = ("planned", "song_pending", "song_ready") + RENDER_MID + ("awaiting_approval", "approved")


def _last_job(video_id: int, kind: str) -> dict | None:
    with db.connect() as c:
        r = c.execute("SELECT * FROM jobs WHERE video_id=? AND type=? ORDER BY id DESC LIMIT 1",
                      (video_id, kind)).fetchone()
    return dict(r) if r else None


def _blocked(video_id: int, kind: str) -> bool:
    """A failed/needs-input job stays blocked until Retry (or a newer manual action)."""
    j = _last_job(video_id, kind)
    # a render that stopped for the song is unblocked by the song arriving
    # (stage song_ready); an upload that needs the YouTube token stays blocked
    blocking = ("failed", "cancelled") if kind == "render" else ("failed", "needs_input", "cancelled")
    if not j or j["status"] not in blocking:
        return False
    ok_after = db.get_config(f"autopilot_retry_ok_{video_id}", "")
    return not ok_after or ok_after < j["updated_at"]


def renders_today() -> int:
    """NEW videos the autopilot started today (IST). Retries and continues of a video
    started earlier do not count: the cap limits new videos, not finishing old ones."""
    start = dt.datetime.now(IST).replace(hour=0, minute=0, second=0, microsecond=0)
    with db.connect() as c:
        return c.execute(
            "SELECT COUNT(*) n FROM (SELECT video_id, MIN(created_at) AS first FROM jobs "
            "WHERE type='render' GROUP BY video_id) f WHERE f.first >= ? AND EXISTS ("
            "SELECT 1 FROM jobs j WHERE j.video_id=f.video_id AND j.type='render' "
            "AND j.created_at=f.first AND j.created_by='autopilot')",
            (start.astimezone(dt.timezone.utc).isoformat(),)).fetchone()["n"]


def in_flight(lang: str) -> int:
    now = dt.datetime.now(dt.timezone.utc)
    n = 0
    for v in db.list_videos(lang=lang):
        if v["stage"] in IN_FLIGHT:
            n += 1
        elif v["stage"] == "scheduled" and v.get("publish_at"):
            try:
                if dt.datetime.fromisoformat(v["publish_at"]) > now:
                    n += 1
            except ValueError:
                pass
    return n


def in_flight_selected() -> int:
    return sum(in_flight(lang) for lang in _selected_languages())


def _social(now: dt.datetime | None = None):
    """Shorts whose time has come go to Instagram/Facebook in a background job,
    beside whatever render is running."""
    try:
        from app import social
        if social.due(now) and not jobs.social_running():
            jobs.start("social", None, "autopilot")
    except Exception as e:
        db.log(f"Reels posting not started: {type(e).__name__}: {e}", level="warn", stage="social")


def tick(now: dt.datetime | None = None) -> str:
    """One scheduling decision. Returns what it did (for logs and tests)."""
    _social(now)
    if jobs.busy():
        return "busy" if setting("enabled") == "1" else "paused"
    langs = _selected_languages()
    now_ist = (now or dt.datetime.now(IST)).astimezone(IST)

    # 1. uploads first: approved work should never wait behind new renders.
    # This runs even while paused: /pause stops NEW videos, not ones already approved.
    for v in db.list_videos(stage="approved"):
        if _blocked(v["id"], "publish"):
            continue
        when = dt.datetime.fromisoformat(v["publish_at"]) if v.get("publish_at") else None
        if when is None or when <= now_ist + dt.timedelta(minutes=30):
            slot = next_free_slot(now_ist)
            db.update_video(v["id"], publish_at=slot.isoformat())
        jobs.start("publish", v["id"], "autopilot")
        return f"publish {v['id']}"

    if setting("enabled") != "1":
        return "paused"
    wait = quota_wait()
    if wait:
        if now_ist < dt.datetime.fromisoformat(wait["until"]):
            return "waiting for Google's daily limit"
        db.set_config("quota_wait", "")
        for vid in wait["videos"]:
            allow_retry(vid)
    auto_retry(now_ist)
    under_cap = renders_today() < int(setting("max_per_day"))
    from app import spend
    can_spend, _ = spend.can_continue()

    # 2. finish what is already started (song arrived, or render was interrupted).
    # With automatic songs (SONG_PROVIDER=lyria) a video still waiting for a manual
    # song can be finished too: the render makes the song itself.
    import config
    from pipeline import runner
    song_auto = runner.song_mode() == "lyria"
    renderable = RENDER_READY + RENDER_MID + (("song_pending",) if song_auto else ())
    candidates = [v for lang in langs for v in db.list_videos(lang=lang) if v["stage"] in renderable]
    for v in sorted(candidates, key=lambda x: x["id"]):
        if _blocked(v["id"], "render"):
            continue
        last = _last_job(v["id"], "render")
        # Retry pressed after this video's last render: the operator asked for it, so it
        # runs even past the daily cap (the cap limits NEW videos, not retries).
        retry_ok = db.get_config(f"autopilot_retry_ok_{v['id']}", "")
        retried = last is not None and bool(retry_ok) and retry_ok >= last["updated_at"]
        resuming = (v["stage"] in RENDER_MID or v["stage"] == "song_pending" or retried
                    or (v["stage"] == "song_ready" and last is not None))
        if not resuming and not under_cap:
            continue
        if not can_spend:
            return "budget reached"
        jobs.start("render", v["id"], "autopilot")
        return f"render {v['id']}"

    # 3. keep the pipeline full
    if not under_cap:
        return "daily cap reached"
    if in_flight_selected() >= int(setting("buffer")):
        return "buffer full"
    if not spend.can_start_new()[0]:
        return "budget reached"
    topic = pick_topic()
    vid = queue_topic(topic)
    jobs.start("render", vid, "autopilot")
    return f"new {vid}: {topic}"


def daily_maintenance(now: dt.datetime | None = None):
    """Once a day: subscriber/view stats, retention of published videos, publish promotion."""
    today = (now or dt.datetime.now(IST)).astimezone(IST).date().isoformat()
    if db.get_config("autopilot_last_daily", "") == today:
        return
    db.set_config("autopilot_last_daily", today)
    from app import youtube_stats
    try:
        youtube_stats.mark_published()
        youtube_stats.sync_all()
        youtube_stats.sync_all_retention()
    except Exception as e:
        db.log(f"Daily YouTube sync failed: {e}", level="warn", stage="autopilot")
    try:
        db.prune_stats(30)
    except Exception as e:
        db.log(f"Old statistics not pruned: {e}", level="warn", stage="autopilot")


def make_now(topic: str | None = None) -> tuple[int | None, str]:
    """/make: start a new video right away (past the daily cap; the budget still applies)."""
    from app import spend
    busy = jobs.busy()
    if busy:
        return None, f"⏳ Busy with {busy['type']} #{busy['video_id']}. /status shows progress; try /make after it."
    ok, why = spend.can_start_new()
    if not ok:
        return None, f"⛔ {why}"
    topic = (topic or "").strip() or pick_topic()
    vid = queue_topic(topic, source="telegram")
    jobs.start("render", vid, "telegram")
    db.audit("telegram", "make_now", f"video {vid}: {topic}")
    return vid, (f"🎬 Making #{vid}: {topic}\nSong first (checked for clarity and the channel voice), then "
                 f"animation. About ${spend.typical_video():.2f}. /status shows progress; the review "
                 "comes here in about 30-60 minutes.")



def make_all(topic: str | None = None, langs: list[str] | None = None) -> tuple[list[int], str]:
    """/makeall: queues and starts videos in all key languages."""
    from app import spend
    topic = (topic or "").strip() or pick_topic()
    target_langs = langs or ["te", "en", "hi", "ta", "es", "pt"]
    base = _slug(topic) or "song"
    slug, n = base, 2
    existing = {s["slug"] for s in db.list_songs()}
    while slug in existing:
        slug, n = f"{base}-{n}", n + 1
    song_id = db.create_song(slug, topic, "", target_langs)
    vids = []
    for lg in target_langs:
        match = next((v["id"] for v in db.list_videos(lang=lg) if v["song_id"] == song_id), None)
        if match:
            vids.append(match)
    db.audit("telegram", "make_all", f"song {song_id} ({slug}): {topic} ({', '.join(target_langs)})")

    first_vid = vids[0] if vids else None
    started_note = ""
    if first_vid and not jobs.busy():
        jobs.start("render", first_vid, "telegram")
        started_note = f"\n🚀 Started #{first_vid} ({target_langs[0]}) right now!"

    return vids, (f"🌍 Queued {len(vids)} videos across {len(target_langs)} languages ({', '.join(target_langs)}): {topic}!{started_note}\n"
                  f"Autopilot will render, assemble, and schedule all of them automatically as per slots!")


def _job_line(job: dict | None) -> str:
    if not job:
        return "idle"
    line = f"{job['type']} #{job['video_id']}"
    if job.get("message"):
        line += f" · {job['message']}"
    mins = int(jobs._age_minutes(job.get("updated_at")))
    return line + (f" (last update {mins} min ago)" if mins >= 2 else "")


def status_text() -> str:
    s = settings()
    by = {}
    langs = _selected_languages()
    for lang in langs:
        for v in db.list_videos(lang=lang):
            by[v["stage"]] = by.get(v["stage"], 0) + 1
    busy = jobs.busy()
    slots = ", ".join(t.strftime("%a %d %b %H:%M") for t in free_slots(3))
    lines = [
        f"Autopilot: {'▶️ running' if s['enabled'] == '1' else '⏸ paused'}",
        f"Language strategy: {'balanced rotation (' + ', '.join(langs) + ')' if s['lang'] == 'balanced' else s['lang']}",
        f"Job now: {_job_line(busy)}",
        f"In flight: {in_flight_selected()}/{s['buffer']} · new videos today {renders_today()}/{s['max_per_day']}",
        "Stages: " + (", ".join(f"{k} {n}" for k, n in sorted(by.items())) or "none"),
        f"Next free slots (IST): {slots}",
    ]
    try:
        from app import spend
        spent, cap = spend.month_total(), spend.budget()
        lines.append(f"Spend this month: ${spent:.2f} of ${cap:.0f} ({spend.inr(spent)}) · /cost")
    except Exception:
        pass
    wait = quota_wait()
    if wait:
        from pipeline.gemini import ist_text
        at = ist_text(dt.datetime.fromisoformat(wait["until"]))
        lines.append(f"⏳ Google's daily limit used up; renders wait until {at}"
                     + (f" (#{', #'.join(map(str, wait['videos']))} continues by itself)" if wait["videos"] else ""))
    stuck = [v for lang in langs for v in stopped_videos(lang)
             if not wait or v["id"] not in wait["videos"]]
    for v in stuck[-3:]:
        where = "failed" if v["stage"] == "failed" else f"stopped at '{v['stage']}'"
        lines.append(f"❌ #{v['id']} {where}: {v['why'][:300]}")
    if stuck:
        lines.append("Fix the cause, then send /retry to try again.")
    return "\n".join(lines)


def stopped_videos(lang: str | None = None) -> list[dict]:
    """Videos that will not move until Retry: stage 'failed', or a render that
    stopped mid-way (its last job failed or was cancelled) and is waiting."""
    out = []
    for v in db.list_videos(lang=lang):
        if v["stage"] == "failed":
            why = v.get("error") or (_last_job(v["id"], "render") or {}).get("message") or "see the dashboard"
        elif v["stage"] in RENDER_READY + RENDER_MID + ("song_pending",) and _blocked(v["id"], "render"):
            why = (_last_job(v["id"], "render") or {}).get("message") or "the render stopped"
        else:
            continue
        out.append({**v, "why": why})
    return sorted(out, key=lambda x: x["id"])


async def run_forever():
    import asyncio
    while True:
        try:
            did = await asyncio.to_thread(tick)
            if did not in ("paused", "busy", "buffer full", "daily cap reached", "budget reached",
                           "waiting for Google's daily limit"):
                db.log(f"Autopilot: {did}", stage="autopilot")
            await asyncio.to_thread(daily_maintenance)
        except Exception as e:
            db.log(f"Autopilot tick failed: {type(e).__name__}: {e}", level="error", stage="autopilot")
        await asyncio.sleep(60)
