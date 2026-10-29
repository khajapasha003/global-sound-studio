"""
app/db.py
─────────
SQLite state for the Toto & Mimi control dashboard.
"""
import sqlite3, json, datetime as dt
from contextlib import contextmanager
from pathlib import Path

from config import DB_PATH, DEFAULT_LANG, LANGUAGES

# ── pipeline stages, in order ────────────────────────────────────────────────
STAGES = [
    "planned",            # 1. lyrics + scene plan written
    "song_pending",       # 2. waiting for you to paste into Suno
    "song_ready",         # 2. WAV saved
    "timed",              # 3. timing map built
    "images_done",        # 4. Leonardo scenes generated
    "clips_done",         # 5. Kling clips generated
    "assembled",          # 6/7. final.mp4 + thumbnail + shorts
    "awaiting_approval",  # 8. sent to Telegram
    "approved",           # 8. you tapped Approve
    "scheduled",          # 9. uploaded with a future publishAt
    "published",          # 9. live on YouTube
    "failed",
    "rejected",           # you rejected it in Telegram; autopilot moves on
]

STAGE_LABEL = {
    "planned":           "Plan written",
    "song_pending":      "Waiting for Suno",
    "song_ready":        "Song ready",
    "timed":             "Timing map built",
    "images_done":       "Scene images done",
    "clips_done":        "Clips animated",
    "assembled":         "Video assembled",
    "awaiting_approval": "Waiting for your approval",
    "approved":          "Approved",
    "scheduled":         "Scheduled",
    "published":         "Published",
    "failed":            "Failed",
    "rejected":          "Rejected",
}

_SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS songs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    slug        TEXT    NOT NULL UNIQUE,
    topic       TEXT    NOT NULL,
    title       TEXT    NOT NULL DEFAULT '',
    created_at  TEXT    NOT NULL,
    notes       TEXT    NOT NULL DEFAULT ''
);

CREATE TABLE IF NOT EXISTS videos (
    id             INTEGER PRIMARY KEY AUTOINCREMENT,
    song_id        INTEGER NOT NULL REFERENCES songs(id) ON DELETE CASCADE,
    lang           TEXT    NOT NULL,
    stage          TEXT    NOT NULL DEFAULT 'planned',
    title          TEXT    NOT NULL DEFAULT '',
    description    TEXT    NOT NULL DEFAULT '',
    tags           TEXT    NOT NULL DEFAULT '[]',
    job_dir        TEXT    NOT NULL DEFAULT '',
    video_path     TEXT    NOT NULL DEFAULT '',
    thumb_path     TEXT    NOT NULL DEFAULT '',
    duration_sec   REAL    NOT NULL DEFAULT 0,
    youtube_id     TEXT,
    publish_at     TEXT,
    published_at   TEXT,
    error          TEXT    NOT NULL DEFAULT '',
    ig_status      TEXT    NOT NULL DEFAULT 'pending',
    updated_at     TEXT    NOT NULL,
    UNIQUE (song_id, lang)
);

CREATE TABLE IF NOT EXISTS shorts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id     INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    idx          INTEGER NOT NULL,
    path         TEXT    NOT NULL DEFAULT '',
    youtube_id   TEXT,
    publish_at   TEXT,
    UNIQUE (video_id, idx)
);

CREATE TABLE IF NOT EXISTS ig_posts (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id     INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    ig_media_id  TEXT,
    permalink    TEXT    NOT NULL DEFAULT '',
    status       TEXT    NOT NULL DEFAULT 'pending',
    error        TEXT    NOT NULL DEFAULT '',
    posted_at    TEXT
);

CREATE TABLE IF NOT EXISTS video_stats (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id     INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    day          TEXT    NOT NULL,
    views        INTEGER NOT NULL DEFAULT 0,
    likes        INTEGER NOT NULL DEFAULT 0,
    comments     INTEGER NOT NULL DEFAULT 0,
    UNIQUE (video_id, day)
);

CREATE TABLE IF NOT EXISTS channel_stats (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    lang          TEXT    NOT NULL,
    day           TEXT    NOT NULL,
    subscribers   INTEGER NOT NULL DEFAULT 0,
    total_views   INTEGER NOT NULL DEFAULT 0,
    video_count   INTEGER NOT NULL DEFAULT 0,
    UNIQUE (lang, day)
);

CREATE TABLE IF NOT EXISTS events (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        TEXT NOT NULL,
    level     TEXT NOT NULL DEFAULT 'info',
    stage     TEXT NOT NULL DEFAULT '',
    lang      TEXT NOT NULL DEFAULT '',
    song_id   INTEGER,
    message   TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_videos_stage    ON videos(stage);
CREATE INDEX IF NOT EXISTS idx_videos_song     ON videos(song_id);
CREATE INDEX IF NOT EXISTS idx_vstats_video    ON video_stats(video_id, day);
CREATE INDEX IF NOT EXISTS idx_cstats_lang     ON channel_stats(lang, day);
CREATE TABLE IF NOT EXISTS jobs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    type        TEXT    NOT NULL,
    video_id    INTEGER REFERENCES videos(id),
    status      TEXT    NOT NULL DEFAULT 'pending',
    progress    INTEGER NOT NULL DEFAULT 0,
    message     TEXT    NOT NULL DEFAULT '',
    result      TEXT    NOT NULL DEFAULT '{}',
    created_at  TEXT    NOT NULL,
    updated_at  TEXT    NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_events_ts       ON events(ts DESC);

CREATE TABLE IF NOT EXISTS health_checks (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    ts          TEXT    NOT NULL,
    service     TEXT    NOT NULL,
    status      TEXT    NOT NULL,
    latency_ms  INTEGER,
    error       TEXT,
    acked_at    TEXT,
    acked_by    TEXT,
    escalated_at TEXT,
    resolved_at TEXT
);


CREATE TABLE IF NOT EXISTS config (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS deployments (
    id      INTEGER PRIMARY KEY AUTOINCREMENT,
    ts      TEXT NOT NULL,
    rev     TEXT,
    status  TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS video_performance (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id     INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    platform     TEXT NOT NULL, -- 'youtube', 'instagram', 'tiktok'
    views        INTEGER NOT NULL DEFAULT 0,
    likes        INTEGER NOT NULL DEFAULT 0,
    shares       INTEGER NOT NULL DEFAULT 0,
    comments     INTEGER NOT NULL DEFAULT 0,
    retention_30s REAL DEFAULT 0,
    ts           TEXT NOT NULL,
    UNIQUE (video_id, platform, ts)
);

CREATE TABLE IF NOT EXISTS qc_reviews (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id     INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    stage        TEXT NOT NULL,
    status       TEXT NOT NULL, -- 'approved', 'changes_requested'
    notes        TEXT,
    reviewer     TEXT,
    ts           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS monetization_metrics (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    date         TEXT NOT NULL,
    platform     TEXT NOT NULL,
    revenue_usd  REAL DEFAULT 0,
    leads        INTEGER DEFAULT 0,
    conversions  INTEGER DEFAULT 0,
    UNIQUE (date, platform)
);

CREATE TABLE IF NOT EXISTS agent_tasks (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_name   TEXT NOT NULL, -- 'seo', 'marketing', 'traffic'
    task_type    TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'working', 'completed', 'failed'
    retry_count  INTEGER DEFAULT 0,
    result       TEXT,
    agent_reasoning TEXT,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS analytics_events (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    event_type   TEXT NOT NULL, -- 'click', 'view', 'conversion'
    page         TEXT NOT NULL,
    element_id   TEXT,
    metadata     TEXT, -- JSON
    ts           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS automation_settings (
    key          TEXT PRIMARY KEY,
    enabled      INTEGER DEFAULT 0 -- 0=false, 1=true
);
CREATE TABLE IF NOT EXISTS milestones (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    phase        INTEGER NOT NULL,
    task         TEXT NOT NULL,
    owner        TEXT NOT NULL,
    status       TEXT NOT NULL DEFAULT 'pending', -- 'pending', 'working', 'completed'
    updated_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS milestone_logs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    milestone_id INTEGER NOT NULL REFERENCES milestones(id) ON DELETE CASCADE,
    changed_by   TEXT    NOT NULL,
    old_status   TEXT,
    new_status   TEXT    NOT NULL,
    ts           TEXT    NOT NULL
);


CREATE TABLE IF NOT EXISTS spend (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    ts        TEXT NOT NULL,
    month     TEXT NOT NULL,          -- YYYY-MM in IST
    video_id  INTEGER,
    kind      TEXT NOT NULL,          -- song | image | veo | text
    units     REAL NOT NULL DEFAULT 0,
    usd       REAL NOT NULL DEFAULT 0,
    note      TEXT NOT NULL DEFAULT ''
);
CREATE INDEX IF NOT EXISTS idx_spend_month ON spend(month);

CREATE TABLE IF NOT EXISTS audit_logs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           TEXT NOT NULL,
    user_email   TEXT NOT NULL,
    action       TEXT NOT NULL,
    details      TEXT,
    level        TEXT DEFAULT 'info'
);




CREATE TABLE IF NOT EXISTS product_pricing (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    product_slug TEXT NOT NULL UNIQUE,
    base_price   REAL NOT NULL,
    current_price REAL NOT NULL,
    region_multipliers TEXT NOT NULL DEFAULT '{}', -- JSON map of region code to multiplier
    last_optimized TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS premium_subscriptions (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_email   TEXT NOT NULL UNIQUE,
    stripe_sub_id TEXT,
    status       TEXT NOT NULL, -- 'active', 'canceled', 'past_due'
    current_period_end TEXT,
    created_at   TEXT NOT NULL,
    updated_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS thumbnails (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    video_id     INTEGER NOT NULL REFERENCES videos(id) ON DELETE CASCADE,
    variant_name TEXT NOT NULL, -- 'A', 'B', 'C'
    image_path   TEXT NOT NULL,
    prompt       TEXT,
    ctr          REAL DEFAULT 0,
    impressions  INTEGER DEFAULT 0,
    clicks       INTEGER DEFAULT 0,
    is_winner    INTEGER DEFAULT 0, -- 0=false, 1=true
    created_at   TEXT NOT NULL
);


"""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

def today() -> str:
    return dt.date.today().isoformat()

@contextmanager
def connect(path: Path | str | None = None):
    conn = sqlite3.connect(str(path or DB_PATH), timeout=30)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


# The real plan from README.md section 6. Every gate is a number, not a feeling.
ROADMAP = [
    (0, "Deploy totomimi.com on Lightsail (login, HTTPS, backups)", "You"),
    (0, "Render the Magic Box video on the server", "You"),
    (0, "Publish Magic Box and measure 30-day retention (target 35%)", "You"),
    (1, "Produce 8-10 more Telugu videos on the proven format", "You"),
    (2, "Verify multi-language audio eligibility in YouTube Studio", "You"),
    (2, "Add Hindi/English/Tamil audio tracks on the same channel", "You"),
    (3, "Instagram: parents-first content", "You"),
    (4, "Separate language channels (only if stage 2 data demands it)", "You"),
]


def _migrate(c):
    """Lightweight, idempotent migrations for databases created by older code."""
    cols = {r["name"] for r in c.execute("PRAGMA table_info(health_checks)")}
    for col in ("acked_at", "acked_by", "escalated_at", "resolved_at"):
        if col not in cols:
            c.execute(f"ALTER TABLE health_checks ADD COLUMN {col} TEXT")

    cols = {r["name"] for r in c.execute("PRAGMA table_info(agent_tasks)")}
    if "agent_reasoning" not in cols:
        c.execute("ALTER TABLE agent_tasks ADD COLUMN agent_reasoning TEXT")

    cols = {r["name"] for r in c.execute("PRAGMA table_info(jobs)")}
    for col, ddl in (("log_path", "TEXT NOT NULL DEFAULT ''"),
                     ("pid", "INTEGER"),
                     ("created_by", "TEXT NOT NULL DEFAULT ''")):
        if col not in cols:
            c.execute(f"ALTER TABLE jobs ADD COLUMN {col} {ddl}")

    # each Short is also posted as an Instagram Reel and a Facebook Reel (app/social.py)
    cols = {r["name"] for r in c.execute("PRAGMA table_info(shorts)")}
    for key in ("ig", "fb"):
        for col, ddl in ((f"{key}_id", "TEXT"), (f"{key}_error", "TEXT"),
                         (f"{key}_tries", "INTEGER NOT NULL DEFAULT 0"), (f"{key}_at", "TEXT")):
            if col not in cols:
                c.execute(f"ALTER TABLE shorts ADD COLUMN {col} {ddl}")

    # older code re-inserted the milestone seed on every init(); collapse dupes
    c.execute("DELETE FROM milestones WHERE id NOT IN "
              "(SELECT MIN(id) FROM milestones GROUP BY phase, task)")
    c.execute("CREATE UNIQUE INDEX IF NOT EXISTS ux_milestones ON milestones(phase, task)")
    if c.execute("SELECT COUNT(*) n FROM milestones").fetchone()["n"] == 0:
        for phase, task, owner in ROADMAP:
            c.execute("INSERT OR IGNORE INTO milestones (phase, task, owner, status, updated_at) "
                      "VALUES (?,?,?,?,?)", (phase, task, owner, "pending", now()))


def init(path: Path | str | None = None):
    with connect(path) as c:
        c.executescript(_SCHEMA)
        _migrate(c)
        for key in ("global", "seo", "marketing", "traffic"):
            c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES (?, 0)", (key,))
    return path or DB_PATH


# ── config ──────────────────────────────────────────────────────────────────

def get_config(key: str, default: str = "", path=None) -> str:
    with connect(path) as c:
        r = c.execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

def set_config(key: str, value: str, path=None):
    with connect(path) as c:
        c.execute("INSERT INTO config (key, value) VALUES (?,?) "
                  "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))


# ── events / audit ──────────────────────────────────────────────────────────

def log(message: str, level: str = "info", stage: str = "", lang: str = "",
        song_id: int | None = None, path=None):
    with connect(path) as c:
        c.execute("INSERT INTO events (ts, level, stage, lang, song_id, message) "
                  "VALUES (?,?,?,?,?,?)", (now(), level, stage, lang, song_id, message))

def recent_events(limit: int = 50, path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
    return [dict(r) for r in rows]

def audit(user_email: str, action: str, details: str = "", level: str = "info", path=None):
    """Every admin write lands here: one audit row plus one event naming the actor."""
    with connect(path) as c:
        c.execute("INSERT INTO audit_logs (ts, user_email, action, details, level) VALUES (?,?,?,?,?)",
                  (now(), user_email, action, details, level))
    log(f"{user_email}: {action} {details}".strip(), level=level, stage="audit", path=path)

def list_audit(limit: int = 200, since: str | None = None, user: str = "", path=None) -> list[dict]:
    q, args = "SELECT * FROM audit_logs WHERE 1=1", []
    if since:
        q += " AND ts >= ?"; args.append(since)
    if user:
        q += " AND user_email LIKE ?"; args.append(f"%{user}%")
    q += " ORDER BY id DESC LIMIT ?"; args.append(int(limit))
    with connect(path) as c:
        rows = c.execute(q, args).fetchall()
    return [dict(r) for r in rows]


# ── songs / videos ──────────────────────────────────────────────────────────

VIDEO_COLUMNS = {"title", "description", "tags", "job_dir", "video_path", "thumb_path",
                 "duration_sec", "youtube_id", "publish_at", "published_at", "error",
                 "ig_status"}


def _video(row) -> dict:
    d = dict(row)
    if isinstance(d.get("tags"), str):
        try:
            d["tags"] = json.loads(d["tags"] or "[]")
        except ValueError:
            d["tags"] = []
    return d

def create_song(slug: str, topic: str, title: str = "", langs: list[str] | None = None, path=None) -> int:
    from config import ALL_LANGUAGES
    langs = langs or list(LANGUAGES)
    unknown = [lg for lg in langs if lg not in ALL_LANGUAGES]
    if unknown:
        raise ValueError(f"Unknown language(s): {', '.join(unknown)}")
    with connect(path) as c:
        cur = c.execute(
            "INSERT INTO songs (slug, topic, title, created_at) VALUES (?,?,?,?)",
            (slug, topic, title, now()),
        )
        song_id = cur.lastrowid
        for lg in langs:
            c.execute(
                "INSERT INTO videos (song_id, lang, stage, title, updated_at) VALUES (?,?,?,?,?)",
                (song_id, lg, "planned", title, now()),
            )
    log(f"Production '{slug}' created: {topic} ({', '.join(langs)})", stage="planned",
        song_id=song_id, path=path)
    return song_id

def get_song(song_id: int, path=None) -> dict | None:
    with connect(path) as c:
        r = c.execute("SELECT * FROM songs WHERE id=?", (song_id,)).fetchone()
    return dict(r) if r else None

def list_songs(path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM songs ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]

def set_stage(video_id: int, stage: str, error: str = "", path=None):
    if stage not in STAGES:
        raise ValueError(f"Unknown stage {stage!r}")
    with connect(path) as c:
        c.execute("UPDATE videos SET stage=?, error=?, updated_at=? WHERE id=?",
                  (stage, error, now(), video_id))

def update_video(video_id: int, path=None, **fields):
    unknown = set(fields) - VIDEO_COLUMNS
    if unknown:
        raise KeyError(f"Unknown video column(s): {', '.join(sorted(unknown))}")
    if not fields:
        return
    if "tags" in fields and not isinstance(fields["tags"], str):
        fields["tags"] = json.dumps(list(fields["tags"] or []), ensure_ascii=False)
    cols = ", ".join(f"{k}=?" for k in fields)
    params = list(fields.values()) + [now(), video_id]
    with connect(path) as c:
        c.execute(f"UPDATE videos SET {cols}, updated_at=? WHERE id=?", params)

def get_video(video_id: int, path=None) -> dict | None:
    with connect(path) as c:
        r = c.execute("SELECT v.*, s.topic, s.slug FROM videos v JOIN songs s ON s.id = v.song_id "
                      "WHERE v.id=?", (video_id,)).fetchone()
    return _video(r) if r else None

def list_videos(lang: str | None = None, stage: str | None = None, path=None) -> list[dict]:
    q = "SELECT v.*, s.topic, s.slug FROM videos v JOIN songs s ON s.id = v.song_id WHERE 1=1"
    args = []
    if lang: q += " AND v.lang=?"; args.append(lang)
    if stage: q += " AND v.stage=?"; args.append(stage)
    q += " ORDER BY v.updated_at DESC, v.id DESC"
    with connect(path) as c:
        rows = c.execute(q, args).fetchall()
    return [_video(r) for r in rows]

def upcoming(limit: int = 20, path=None) -> list[dict]:
    """Videos with a publish time still ahead of us - the release calendar."""
    with connect(path) as c:
        rows = c.execute(
            "SELECT v.*, s.topic, s.slug FROM videos v JOIN songs s ON s.id = v.song_id "
            "WHERE v.publish_at IS NOT NULL AND v.publish_at != '' AND v.stage != 'published' "
            "ORDER BY v.publish_at ASC LIMIT ?", (int(limit),)).fetchall()
    out = []
    current = dt.datetime.now(dt.timezone.utc)
    for r in rows:
        try:
            when = dt.datetime.fromisoformat(r["publish_at"])
        except ValueError:
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        if when > current:
            out.append(_video(r))
    return out


# ── stats ───────────────────────────────────────────────────────────────────

def record_video_stats(video_id: int, views: int, likes: int = 0, comments: int = 0,
                       day: str | None = None, path=None):
    with connect(path) as c:
        c.execute(
            "INSERT INTO video_stats (video_id, day, views, likes, comments) VALUES (?,?,?,?,?) "
            "ON CONFLICT(video_id, day) DO UPDATE SET views=excluded.views, "
            "likes=excluded.likes, comments=excluded.comments",
            (video_id, day or today(), int(views), int(likes), int(comments)))

def record_channel_stats(lang: str, subscribers: int, total_views: int, video_count: int = 0,
                         day: str | None = None, path=None):
    with connect(path) as c:
        c.execute(
            "INSERT INTO channel_stats (lang, day, subscribers, total_views, video_count) "
            "VALUES (?,?,?,?,?) ON CONFLICT(lang, day) DO UPDATE SET "
            "subscribers=excluded.subscribers, total_views=excluded.total_views, "
            "video_count=excluded.video_count",
            (lang, day or today(), int(subscribers), int(total_views), int(video_count)))

def prune_stats(days: int = 30, path=None) -> int:
    """YouTube API data (our own channel's statistics) is not kept longer than 30
    days without being refreshed (YouTube Developer Policies; stated on /privacy)."""
    cutoff = (dt.date.today() - dt.timedelta(days=days)).isoformat()
    with connect(path) as c:
        n = c.execute("DELETE FROM video_stats WHERE day < ?", (cutoff,)).rowcount
        n += c.execute("DELETE FROM channel_stats WHERE day < ?", (cutoff,)).rowcount
    return n

def channel_series(lang: str, days: int = 30, path=None) -> list[dict]:
    if lang != DEFAULT_LANG:
        return []
    with connect(path) as c:
        rows = c.execute(
            "SELECT day, subscribers, total_views, video_count FROM channel_stats "
            "WHERE lang=? ORDER BY day DESC LIMIT ?", (lang, int(days))).fetchall()
    return [dict(r) for r in reversed(rows)]

def top_videos(limit: int = 10, path=None) -> list[dict]:
    """Each video's latest daily snapshot, highest views first."""
    with connect(path) as c:
        rows = c.execute(
            "SELECT v.id, v.lang, v.title, v.youtube_id, s.topic, vs.views, vs.likes, "
            "vs.comments, vs.day FROM video_stats vs "
            "JOIN (SELECT video_id, MAX(day) d FROM video_stats GROUP BY video_id) last "
            "  ON last.video_id = vs.video_id AND last.d = vs.day "
            "JOIN videos v ON v.id = vs.video_id JOIN songs s ON s.id = v.song_id "
            "ORDER BY vs.views DESC LIMIT ?", (int(limit),)).fetchall()
    return [dict(r) for r in rows]

def latest_channel_stats(path=None) -> dict[str, dict]:
    out = {}
    with connect(path) as c:
        for lg in LANGUAGES:
            if lg != DEFAULT_LANG:
                out[lg] = {"subscribers": 0, "total_views": 0, "video_count": 0,
                           "subs_delta": 0, "views_delta": 0, "day": None}
                continue
            rows = c.execute("SELECT * FROM channel_stats WHERE lang=? ORDER BY day DESC LIMIT 2",
                             (lg,)).fetchall()
            if rows:
                cur = dict(rows[0])
                prev = dict(rows[1]) if len(rows) > 1 else None
                cur["subs_delta"] = cur["subscribers"] - prev["subscribers"] if prev else 0
                cur["views_delta"] = cur["total_views"] - prev["total_views"] if prev else 0
                out[lg] = cur
            else:
                out[lg] = {"subscribers": 0, "total_views": 0, "video_count": 0,
                           "subs_delta": 0, "views_delta": 0, "day": None}
    return out

def overview(path=None) -> dict:
    with connect(path) as c:
        counts = {s: 0 for s in STAGES}
        for r in c.execute("SELECT stage, COUNT(*) n FROM videos GROUP BY stage"):
            counts[r["stage"]] = r["n"]
        total_songs = c.execute("SELECT COUNT(*) n FROM songs").fetchone()["n"]
        total_videos = c.execute("SELECT COUNT(*) n FROM videos").fetchone()["n"]
    chans = latest_channel_stats(path)
    return {
        "songs": total_songs,
        "videos": total_videos,
        "published": counts.get("published", 0),
        "needs_you": sum(counts.get(s, 0) for s in ("failed", "awaiting_approval", "song_pending")),
        "subscribers": sum(ch["subscribers"] for ch in chans.values()),
        "total_views": sum(ch["total_views"] for ch in chans.values()),
        "by_stage": counts,
        "channels": chans,
        "stage_order": STAGES,
        "stage_label": STAGE_LABEL,
    }


# ── health ──────────────────────────────────────────────────────────────────

def log_health(service: str, status: str, latency_ms: int = 0, error: str = "", path=None):
    with connect(path) as c:
        c.execute("INSERT INTO health_checks (ts, service, status, latency_ms, error) VALUES (?,?,?,?,?)",
                  (now(), service, status, latency_ms, error))

def get_health_status(limit: int = 50, path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM health_checks ORDER BY id DESC LIMIT ?", (int(limit),)).fetchall()
    return [dict(r) for r in rows]

def ack_health_check(check_id: int, acked_by: str, path=None) -> dict | None:
    """Mark a single FAIL health check as acknowledged by an admin."""
    with connect(path) as c:
        row = c.execute("SELECT * FROM health_checks WHERE id=?", (check_id,)).fetchone()
        if not row:
            return None
        if row["acked_at"]:
            return dict(row)
        c.execute("UPDATE health_checks SET acked_at=?, acked_by=? WHERE id=?",
                  (now(), acked_by, check_id))
        row = c.execute("SELECT * FROM health_checks WHERE id=?", (check_id,)).fetchone()
    return dict(row)

def ack_all_health_failures(acked_by: str, path=None) -> int:
    """Acknowledge every outstanding failure. Returns the number acknowledged."""
    with connect(path) as c:
        cur = c.execute(
            "UPDATE health_checks SET acked_at=?, acked_by=? "
            "WHERE status != 'ok' AND (acked_at IS NULL OR acked_at = '')",
            (now(), acked_by))
        return cur.rowcount or 0


# ── jobs (server-side render / upload) ─────────────────────────────────────

def create_job(job_type: str, video_id: int | None = None, message: str = "",
               created_by: str = "", path=None) -> int:
    with connect(path) as c:
        res = c.execute(
            "INSERT INTO jobs (type, video_id, status, progress, message, created_at, updated_at, created_by) "
            "VALUES (?,?,?,?,?,?,?,?)",
            (job_type, video_id, "pending", 0, message, now(), now(), created_by))
        return res.lastrowid

def get_job(job_id: int, path=None) -> dict | None:
    with connect(path) as c:
        row = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

def list_jobs(video_id: int | None = None, limit: int = 20, path=None) -> list[dict]:
    q, args = "SELECT * FROM jobs", []
    if video_id is not None:
        q += " WHERE video_id = ?"; args.append(video_id)
    q += " ORDER BY id DESC LIMIT ?"; args.append(int(limit))
    with connect(path) as c:
        return [dict(r) for r in c.execute(q, args).fetchall()]

def active_job_for(video_id: int, path=None) -> dict | None:
    with connect(path) as c:
        row = c.execute("SELECT * FROM jobs WHERE video_id = ? AND status IN ('pending', 'running') "
                        "ORDER BY id DESC LIMIT 1", (video_id,)).fetchone()
    return dict(row) if row else None

def update_job(job_id: int, status: str = None, progress: int = None, message: str = None,
               result: str = None, path=None, **extra):
    fields = {"updated_at": now()}
    if status: fields["status"] = status
    if progress is not None: fields["progress"] = progress
    if message: fields["message"] = message
    if result: fields["result"] = result
    for k in ("log_path", "pid"):
        if k in extra:
            fields[k] = extra[k]
    set_clause = ", ".join(f"{k} = ?" for k in fields)
    values = list(fields.values()) + [job_id]
    with connect(path) as c:
        c.execute(f"UPDATE jobs SET {set_clause} WHERE id = ?", values)
