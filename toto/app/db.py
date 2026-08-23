"""
app/db.py
─────────
SQLite state for the Toto & Mimi control dashboard.
"""
import sqlite3, json, datetime as dt
from contextlib import contextmanager
from pathlib import Path

from config import DB_PATH, LANGUAGES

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

INSERT OR IGNORE INTO milestones (phase, task, owner, status, updated_at) VALUES 
(10, 'Implement Phase Roadmap UI', 'Agent', 'working', '2026-08-23T07:10:00Z'),
(10, 'Create Revenue Agent', 'Agent', 'pending', '2026-08-23T07:10:00Z'),
(10, 'Harden Social-Feedback Loop', 'Agent', 'pending', '2026-08-23T07:10:00Z'),
(10, 'Multi-Language Monetization Landing', 'Marketing', 'pending', '2026-08-23T07:10:00Z');

CREATE TABLE IF NOT EXISTS audit_logs (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    ts           TEXT NOT NULL,
    user_email   TEXT NOT NULL,
    action       TEXT NOT NULL,
    details      TEXT,
    level        TEXT DEFAULT 'info'
);

INSERT OR IGNORE INTO milestones (phase, task, owner, status, updated_at) VALUES 
(11, 'Advanced Revenue & LTV Prediction', 'RevenueAgent', 'completed', '2026-08-23T07:45:00Z'),
(11, 'Intelligent Assets & Metadata Optimizer', 'Marketing', 'completed', '2026-08-23T07:45:00Z'),
(11, 'Enterprise Operations & Hardened Security', 'Ops', 'completed', '2026-08-23T07:45:00Z');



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

INSERT OR IGNORE INTO milestones (phase, task, owner, status, updated_at) VALUES 
(11, 'Dynamic Pricing Engine', 'RevenueAgent', 'completed', '2026-08-23T07:35:00Z'),
(11, 'AI Thumbnail Agent (A/B Testing)', 'Marketing', 'completed', '2026-08-23T07:35:00Z'),
(11, 'Parent Premium Hub', 'Product', 'completed', '2026-08-23T07:35:00Z'),
(11, 'Multi-Worker VPS Orchestration', 'Ops', 'completed', '2026-08-23T07:35:00Z'),
(12, 'Universal Language Engine', 'Localizer', 'pending', '2026-08-23T08:00:00Z'),
(12, 'Hyper-Global SEO & Metadata', 'Marketing', 'pending', '2026-08-23T08:00:00Z'),
(12, 'Global Market Insight Dashboard', 'Product', 'pending', '2026-08-23T08:00:00Z');

"""


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()

def today() -> str:
    return dt.date.today().isoformat()

@contextmanager
def connect(path: Path | str | None = None):
    conn = sqlite3.connect(str(path or DB_PATH))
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

def init(path: Path | str | None = None):
    with connect(path) as c:
        c.executescript(_SCHEMA)
        # lightweight migrations for existing databases
        cols = {r["name"] for r in c.execute("PRAGMA table_info(health_checks)")}
        if "acked_at" not in cols:
            c.execute("ALTER TABLE health_checks ADD COLUMN acked_at TEXT")
        if "acked_by" not in cols:
            c.execute("ALTER TABLE health_checks ADD COLUMN acked_by TEXT")
        if "escalated_at" not in cols:
            c.execute("ALTER TABLE health_checks ADD COLUMN escalated_at TEXT")
        if "resolved_at" not in cols:
            c.execute("ALTER TABLE health_checks ADD COLUMN resolved_at TEXT")
            
        # Ensure default automation settings
        c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('global', 0)")
        c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('seo', 0)")
        c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('marketing', 0)")
        c.execute("INSERT OR IGNORE INTO automation_settings (key, enabled) VALUES ('traffic', 0)")
    return path or DB_PATH




def get_config(key: str, default: str = "", path=None) -> str:
    with connect(path) as c:
        r = c.execute("SELECT value FROM config WHERE key=?", (key,)).fetchone()
        return r["value"] if r else default

def set_config(key: str, value: str, path=None):
    with connect(path) as c:
        c.execute("INSERT INTO config (key, value) VALUES (?,?) "
                  "ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, str(value)))

def create_song(slug: str, topic: str, title: str = "", langs: list[str] | None = None, path=None) -> int:
    langs = langs or list(LANGUAGES)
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
    return song_id

def list_songs(path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM songs ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]

def set_stage(video_id: int, stage: str, error: str = "", path=None):
    with connect(path) as c:
        c.execute("UPDATE videos SET stage=?, error=?, updated_at=? WHERE id=?", (stage, error, now(), video_id))

def update_video(video_id: int, path=None, **fields):
    allowed = {"title", "description", "tags", "job_dir", "video_path", "thumb_path", "duration_sec", "youtube_id", "publish_at", "published_at", "error", "ig_status"}
    cols = ", ".join(f"{k}=?" for k in fields if k in allowed)
    params = [v for k, v in fields.items() if k in allowed]
    params.extend([now(), video_id])
    with connect(path) as c:
        c.execute(f"UPDATE videos SET {cols}, updated_at=? WHERE id=?", params)

def get_video(video_id: int, path=None) -> dict | None:
    with connect(path) as c:
        r = c.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
    return dict(r) if r else None

def list_videos(lang: str | None = None, stage: str | None = None, path=None) -> list[dict]:
    q = "SELECT v.*, s.topic, s.slug FROM videos v JOIN songs s ON s.id = v.song_id WHERE 1=1"
    args = []
    if lang: q += " AND v.lang=?"; args.append(lang)
    if stage: q += " AND v.stage=?"; args.append(stage)
    with connect(path) as c:
        rows = c.execute(q, args).fetchall()
    return [dict(r) for r in rows]

def latest_channel_stats(path=None) -> dict[str, dict]:
    out = {}
    with connect(path) as c:
        for lg in LANGUAGES:
            r = c.execute("SELECT * FROM channel_stats WHERE lang=? ORDER BY day DESC LIMIT 1", (lg,)).fetchone()
            out[lg] = dict(r) if r else {"subscribers": 0, "total_views": 0, "video_count": 0}
    return out

def overview(path=None) -> dict:
    with connect(path) as c:
        counts = {s: 0 for s in STAGES}
        for r in c.execute("SELECT stage, COUNT(*) n FROM videos GROUP BY stage"):
            counts[r["stage"]] = r["n"]
        total_songs = c.execute("SELECT COUNT(*) n FROM songs").fetchone()["n"]
        total_videos = c.execute("SELECT COUNT(*) n FROM videos").fetchone()["n"]
        published = c.execute("SELECT COUNT(*) n FROM videos WHERE stage='published'").fetchone()["n"]
        blocked = c.execute("SELECT COUNT(*) n FROM videos WHERE stage IN ('failed', 'awaiting_approval')").fetchone()["n"]
        chans = latest_channel_stats(path)
        return {
            "songs": total_songs,
            "videos": total_videos,
            "published": published,
            "needs_you": blocked,
            "subscribers": sum(c["subscribers"] for c in chans.values()),
            "total_views": sum(c["total_views"] for c in chans.values()),
            "by_stage": counts,
            "channels": chans,
            "stage_order": STAGES,
            "stage_label": STAGE_LABEL,
        }

def log_health(service: str, status: str, latency_ms: int = 0, error: str = "", path=None):
    with connect(path) as c:
        c.execute("INSERT INTO health_checks (ts, service, status, latency_ms, error) VALUES (?,?,?,?,?)", (now(), service, status, latency_ms, error))

def get_health_status(path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM health_checks ORDER BY id DESC LIMIT 50").fetchall()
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


def create_job(job_type: str, video_id: int | None = None, message: str = "", path=None) -> int:
    with connect(path) as c:
        res = c.execute("INSERT INTO jobs (type, video_id, status, progress, message, created_at, updated_at) VALUES (?,?,?,?,?,?,?)", (job_type, video_id, "pending", 0, message, now(), now()))
        return res.lastrowid

def get_job(job_id: int, path=None) -> dict | None:
    with connect(path) as c:
        row = c.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
        return dict(row) if row else None

def update_job(job_id: int, status: str = None, progress: int = None, message: str = None, result: str = None, path=None):
    fields = {"updated_at": now()}
    if status: fields["status"] = status
    if progress is not None: fields["progress"] = progress
    if message: fields["message"] = message
    if result: fields["result"] = result
    set_clause = ", ".join([f"{k} = ?" for k in fields.keys()])
    values = list(fields.values())
    values.append(job_id)
    with connect(path) as c:
        c.execute(f"UPDATE jobs SET {set_clause} WHERE id = ?", values)
