"""
app/db.py
─────────
SQLite state for the Toto & Mimi control dashboard.

One production ("song") fans out into one video PER LANGUAGE, because each
language has its own YouTube channel. So the shape is:

    song  (topic: "counting mangoes")
      └── video[te]  → YouTube (Telugu channel) + Instagram
      └── video[en]  → YouTube (English channel) + Instagram
      └── video[ta]  → ...
      └── video[hi]  → ...
            └── shorts[]        (3 per video)
            └── stats_daily[]   (one row per day, so growth is a real curve)

Everything is stdlib sqlite3 - no ORM, no migrations framework. Schema is
created on demand and is safe to run repeatedly.
"""
import sqlite3, json, datetime as dt
from contextlib import contextmanager
from pathlib import Path

from config import DB_PATH, LANGUAGES

# ── pipeline stages, in order ────────────────────────────────────────────────
# These mirror the 9 steps in the README so the dashboard can show exactly
# where a video is stuck.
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
    status      TEXT    NOT NULL, -- 'ok', 'fail'
    latency_ms  INTEGER,
    error       TEXT
);



def now() -> str:
    """UTC timestamp, second precision, always sortable as a string."""
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def today() -> str:
    return dt.date.today().isoformat()


@contextmanager
def connect(path: Path | str | None = None):
    """Short-lived connection with dict rows and foreign keys enforced."""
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
    """Create the schema. Safe to call on every start."""
    with connect(path) as c:
        c.executescript(_SCHEMA)
    return path or DB_PATH


# ── songs ───────────────────────────────────────────────────────────────────

def create_song(slug: str, topic: str, title: str = "",
                langs: list[str] | None = None, path=None) -> int:
    """
    Register a production and fan it out into one video row per language.
    Returns the song id. Re-running with the same slug is an error, which is
    deliberate - it stops you silently producing the same topic twice.
    """
    langs = langs or list(LANGUAGES)
    for lg in langs:
        if lg not in LANGUAGES:
            raise KeyError(f"Unknown language {lg!r}")

    with connect(path) as c:
        cur = c.execute(
            "INSERT INTO songs (slug, topic, title, created_at) VALUES (?,?,?,?)",
            (slug, topic, title, now()),
        )
        song_id = cur.lastrowid
        for lg in langs:
            c.execute(
                "INSERT INTO videos (song_id, lang, stage, title, updated_at) "
                "VALUES (?,?,?,?,?)",
                (song_id, lg, "planned", title, now()),
            )
        c.execute(
            "INSERT INTO events (ts, level, stage, song_id, message) VALUES (?,?,?,?,?)",
            (now(), "info", "planned", song_id,
             f"Created '{topic}' for {len(langs)} language(s)"),
        )
    return song_id


def list_songs(path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM songs ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]


# ── videos ──────────────────────────────────────────────────────────────────

def set_stage(video_id: int, stage: str, error: str = "", path=None):
    if stage not in STAGES:
        raise ValueError(f"Unknown stage {stage!r}. Valid: {', '.join(STAGES)}")
    with connect(path) as c:
        row = c.execute("SELECT song_id, lang FROM videos WHERE id=?",
                        (video_id,)).fetchone()
        if row is None:
            raise LookupError(f"No video with id {video_id}")
        c.execute("UPDATE videos SET stage=?, error=?, updated_at=? WHERE id=?",
                  (stage, error, now(), video_id))
        c.execute(
            "INSERT INTO events (ts, level, stage, lang, song_id, message) "
            "VALUES (?,?,?,?,?,?)",
            (now(), "error" if stage == "failed" else "info", stage,
             row["lang"], row["song_id"],
             error or STAGE_LABEL.get(stage, stage)),
        )


def update_video(video_id: int, path=None, **fields):
    """Update whitelisted columns only - never interpolate caller keys into SQL."""
    allowed = {"title", "description", "tags", "job_dir", "video_path",
               "thumb_path", "duration_sec", "youtube_id", "publish_at",
               "published_at", "error", "ig_status"}
    bad = set(fields) - allowed
    if bad:
        raise KeyError(f"Not updatable: {sorted(bad)}")
    if not fields:
        return
    if isinstance(fields.get("tags"), (list, tuple)):
        fields["tags"] = json.dumps(list(fields["tags"]))

    cols = ", ".join(f"{k}=?" for k in fields)
    params = list(fields.values())
    params.append(now())
    params.append(video_id)
    with connect(path) as c:
        c.execute(f"UPDATE videos SET {cols}, updated_at=? WHERE id=?", params)


def get_video(video_id: int, path=None) -> dict | None:
    with connect(path) as c:
        r = c.execute("SELECT * FROM videos WHERE id=?", (video_id,)).fetchone()
    return dict(r) if r else None


def list_videos(lang: str | None = None, stage: str | None = None,
                path=None) -> list[dict]:
    q = ("SELECT v.*, s.topic, s.slug, s.created_at AS song_created "
         "FROM videos v JOIN songs s ON s.id = v.song_id WHERE 1=1")
    args = []
    if lang:
        q += " AND v.lang=?"; args.append(lang)
    if stage:
        q += " AND v.stage=?"; args.append(stage)
    q += " ORDER BY v.id DESC"
    with connect(path) as c:
        rows = c.execute(q, args).fetchall()

    out = []
    for r in rows:
        d = dict(r)
        try:
            d["tags"] = json.loads(d["tags"] or "[]")
        except json.JSONDecodeError:
            d["tags"] = []
        d["stage_label"] = STAGE_LABEL.get(d["stage"], d["stage"])
        d["lang_name"] = LANGUAGES.get(d["lang"], {}).get("name", d["lang"])
        out.append(d)
    return out


def upcoming(limit: int = 20, path=None) -> list[dict]:
    """Scheduled but not yet published, soonest first - the release calendar."""
    with connect(path) as c:
        rows = c.execute(
            "SELECT v.*, s.topic FROM videos v JOIN songs s ON s.id=v.song_id "
            "WHERE v.publish_at IS NOT NULL AND v.published_at IS NULL "
            "ORDER BY v.publish_at ASC LIMIT ?", (limit,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["lang_name"] = LANGUAGES.get(d["lang"], {}).get("name", d["lang"])
        d["stage_label"] = STAGE_LABEL.get(d["stage"], d["stage"])
        out.append(d)
    return out


# ── stats ───────────────────────────────────────────────────────────────────

def record_video_stats(video_id: int, views: int, likes: int = 0,
                       comments: int = 0, day: str | None = None, path=None):
    """One row per video per day. Re-running the same day overwrites it."""
    with connect(path) as c:
        c.execute(
            "INSERT INTO video_stats (video_id, day, views, likes, comments) "
            "VALUES (?,?,?,?,?) "
            "ON CONFLICT(video_id, day) DO UPDATE SET "
            "views=excluded.views, likes=excluded.likes, comments=excluded.comments",
            (video_id, day or today(), views, likes, comments),
        )


def record_channel_stats(lang: str, subscribers: int, total_views: int,
                         video_count: int = 0, day: str | None = None, path=None):
    with connect(path) as c:
        c.execute(
            "INSERT INTO channel_stats (lang, day, subscribers, total_views, video_count) "
            "VALUES (?,?,?,?,?) "
            "ON CONFLICT(lang, day) DO UPDATE SET "
            "subscribers=excluded.subscribers, total_views=excluded.total_views, "
            "video_count=excluded.video_count",
            (lang, day or today(), subscribers, total_views, video_count),
        )


def channel_series(lang: str, days: int = 30, path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute(
            "SELECT day, subscribers, total_views, video_count FROM channel_stats "
            "WHERE lang=? ORDER BY day DESC LIMIT ?", (lang, days)).fetchall()
    return [dict(r) for r in reversed(rows)]


def latest_channel_stats(path=None) -> dict[str, dict]:
    """Most recent snapshot per language, for the dashboard header tiles."""
    out = {}
    with connect(path) as c:
        for lg in LANGUAGES:
            r = c.execute(
                "SELECT * FROM channel_stats WHERE lang=? ORDER BY day DESC LIMIT 1",
                (lg,)).fetchone()
            prev = c.execute(
                "SELECT * FROM channel_stats WHERE lang=? ORDER BY day DESC "
                "LIMIT 1 OFFSET 1", (lg,)).fetchone()
            cur = dict(r) if r else {"subscribers": 0, "total_views": 0,
                                     "video_count": 0, "day": None}
            cur["subs_delta"] = (cur["subscribers"] - prev["subscribers"]) if prev else 0
            cur["views_delta"] = (cur["total_views"] - prev["total_views"]) if prev else 0
            cur["name"] = LANGUAGES[lg]["name"]
            out[lg] = cur
    return out


def top_videos(limit: int = 10, path=None) -> list[dict]:
    """Published videos ranked by their most recent view count."""
    with connect(path) as c:
        rows = c.execute(
            "SELECT v.id, v.title, v.lang, v.youtube_id, v.published_at, "
            "       COALESCE(latest.views, 0)    AS views, "
            "       COALESCE(latest.likes, 0)    AS likes, "
            "       COALESCE(latest.comments, 0) AS comments "
            "FROM videos v "
            "LEFT JOIN ( "
            "   SELECT vs.* FROM video_stats vs "
            "   JOIN (SELECT video_id, MAX(day) AS d FROM video_stats GROUP BY video_id) m "
            "     ON m.video_id = vs.video_id AND m.d = vs.day "
            ") latest ON latest.video_id = v.id "
            "WHERE v.youtube_id IS NOT NULL "
            "ORDER BY views DESC LIMIT ?", (limit,)).fetchall()
    out = []
    for r in rows:
        d = dict(r)
        d["lang_name"] = LANGUAGES.get(d["lang"], {}).get("name", d["lang"])
        out.append(d)
    return out


# ── events ──────────────────────────────────────────────────────────────────

def log(message: str, level: str = "info", stage: str = "",
        lang: str = "", song_id: int | None = None, path=None):
    with connect(path) as c:
        c.execute(
            "INSERT INTO events (ts, level, stage, lang, song_id, message) "
            "VALUES (?,?,?,?,?,?)", (now(), level, stage, lang, song_id, message))


def recent_events(limit: int = 50, path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM events ORDER BY id DESC LIMIT ?",
                         (limit,)).fetchall()
    return [dict(r) for r in rows]


# ── dashboard rollup ────────────────────────────────────────────────────────

def overview(path=None) -> dict:
    """Everything the dashboard header needs, in one call."""
    with connect(path) as c:
        counts = {s: 0 for s in STAGES}
        for r in c.execute("SELECT stage, COUNT(*) n FROM videos GROUP BY stage"):
            counts[r["stage"]] = r["n"]
        total_songs = c.execute("SELECT COUNT(*) n FROM songs").fetchone()["n"]
        total_videos = c.execute("SELECT COUNT(*) n FROM videos").fetchone()["n"]
        published = c.execute(
            "SELECT COUNT(*) n FROM videos WHERE stage='published'").fetchone()["n"]
        blocked = c.execute(
            "SELECT COUNT(*) n FROM videos WHERE stage IN ('failed', 'awaiting_approval')").fetchone()["n"]

    return {
        "counts": counts,
        "total_songs": total_songs,
        "total_videos": total_videos,
        "published": published,
        "blocked": blocked
    }

def get_job(job_id: int, path=None) -> dict | None:
    with connect(path) as c:
        r = c.execute("SELECT * FROM jobs WHERE id=?", (job_id,)).fetchone()
    return dict(r) if r else None

def log_health(service: str, status: str, latency_ms: int = 0, error: str = "", path=None):
    with connect(path) as c:
        c.execute(
            "INSERT INTO health_checks (ts, service, status, latency_ms, error) VALUES (?,?,?,?,?)",
            (now(), service, status, latency_ms, error)
        )

def get_health_status(path=None) -> list[dict]:
    with connect(path) as c:
        rows = c.execute("SELECT * FROM health_checks ORDER BY id DESC LIMIT 50").fetchall()
    return [dict(r) for r in rows]

            "('failed','awaiting_approval','song_pending')").fetchone()["n"]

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


# ── jobs ──────────────────────────────────────────────────────────────────

def create_job(job_type: str, video_id: int | None = None, message: str = "", path=None) -> int:
    with connect(path) as c:
        res = c.execute(
            "INSERT INTO jobs (type, video_id, status, progress, message, created_at, updated_at) "
            "VALUES (?,?,?,?,?,?,?)",
            (job_type, video_id, "pending", 0, message, now(), now())
        )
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

