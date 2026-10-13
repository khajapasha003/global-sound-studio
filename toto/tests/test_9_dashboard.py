"""
TEST 9 - DASHBOARD  --  database, backend API, Instagram, multi-channel config
──────────────────────────────────────────────────────────────────────────────
  9.1  4-language config is complete and internally consistent
  9.2  database schema + CRUD + the overview rollup
  9.3  SQL injection guard on the update whitelist
  9.4  backend REST API answers correctly (via FastAPI's test client)
  9.5  API rejects bad input instead of corrupting state
  9.6  Instagram module: config probe, caption builder, local-path guard
  9.7  mark_published() only promotes uploaded videos whose time has passed
  9.8  every API path the React dashboard calls exists on the server

Fully offline. Uses a throwaway database in a temp folder - your real
totomimi.db is never touched.
Run alone:  python tests/test_9_dashboard.py
"""
import datetime as dt
import tempfile
from pathlib import Path
from _harness import ok, bad, skip, warn

_TMPDB = None


def _fresh_db():
    """Point the db module at a throwaway file and create the schema."""
    global _TMPDB
    from app import db
    _TMPDB = Path(tempfile.mkdtemp(prefix="totomimi_db_")) / "test.db"
    db.DB_PATH = _TMPDB          # connect() reads this module global
    db.init(_TMPDB)
    return db


def test_language_config():
    from config import LANGUAGES, DEFAULT_LANG, lang as lang_cfg
    required = {"name", "native", "channel", "legacy_token", "ig_user_env",
                "lyric_rule", "suno_hint"}
    problems = []

    if set(LANGUAGES) != {"te", "en", "ta", "hi"}:
        problems.append(f"expected te/en/ta/hi, got {sorted(LANGUAGES)}")
    if DEFAULT_LANG not in LANGUAGES:
        problems.append(f"DEFAULT_LANG {DEFAULT_LANG!r} is not a configured language")

    tokens, channels, envs = set(), set(), set()
    for code, cfg in LANGUAGES.items():
        missing = required - cfg.keys()
        if missing:
            problems.append(f"{code} missing {sorted(missing)}")
            continue
        tokens.add(cfg["legacy_token"])
        channels.add(cfg["channel"])
        if cfg["ig_user_env"] in envs:
            problems.append(f"{code} shares an Instagram env var")
        envs.add(cfg["ig_user_env"])

    from pipeline.upload import token_path_for
    if len(tokens) != len(LANGUAGES):
        problems.append("legacy token paths should remain distinct for safe migration")
    if channels != {"Toto & Mimi"}:
        problems.append(f"expected one shared channel, got {sorted(channels)}")
    if len({token_path_for(code) for code in LANGUAGES}) != 1:
        problems.append("localized upload languages do not share one token path")

    try:
        lang_cfg("zz")
        problems.append("lang('zz') should raise KeyError but did not")
    except KeyError:
        pass

    if problems:
        return bad("9.1  language config", "; ".join(problems), "Fix config.py")
    return ok("9.1  language config",
              "one Toto & Mimi channel, one shared OAuth token, four localized video languages")


def test_db_crud():
    db = _fresh_db()
    sid = db.create_song("mangoes", "counting mangoes 1 to 10", "Mango Song")
    vids = db.list_videos()
    problems = []

    if len(vids) != 4:
        problems.append(f"expected 4 videos (one per language), got {len(vids)}")
    if {v["lang"] for v in vids} != {"te", "en", "ta", "hi"}:
        problems.append("languages did not fan out correctly")

    te = next(v for v in vids if v["lang"] == "te")
    db.set_stage(te["id"], "song_pending")
    db.update_video(te["id"], youtube_id="vid_te", tags=["kids", "telugu"],
                    publish_at="2030-01-01T06:30:00+05:30")
    db.record_video_stats(te["id"], views=2500, likes=90, comments=12)
    db.record_channel_stats("te", subscribers=410, total_views=52000, video_count=3)
    db.record_channel_stats("te", subscribers=455, total_views=61000, video_count=3,
                            day=(dt.date.today() + dt.timedelta(days=1)).isoformat())
    # Old multi-channel installations may contain stale totals for localized
    # channel keys. A single-channel overview must not add those as extra channels.
    db.record_channel_stats("en", subscribers=123, total_views=456, video_count=7)

    again = db.get_video(te["id"])
    if again["stage"] != "song_pending":
        problems.append("set_stage did not persist")
    if db.list_videos()[0]["tags"] is None:
        problems.append("tags did not round-trip as JSON")

    # same day twice must overwrite, not duplicate
    db.record_video_stats(te["id"], views=2600, likes=95, comments=12)
    top = db.top_videos()
    if len(top) != 1 or top[0]["views"] != 2600:
        problems.append(f"daily stats should upsert, got {top}")

    ov = db.overview()
    if ov["songs"] != 1 or ov["videos"] != 4:
        problems.append(f"overview counts wrong: {ov['songs']} songs, {ov['videos']} videos")
    if ov["channels"]["te"]["subs_delta"] != 45:
        problems.append(f"subscriber delta wrong: {ov['channels']['te']['subs_delta']} (want 45)")
    if ov["subscribers"] != 455 or ov["total_views"] != 61000:
        problems.append("single-channel overview double-counted stale localized channel stats")
    if ov["channels"]["en"]["subscribers"] != 0:
        problems.append("stale localized channel stats should not be presented as a second channel")
    if len(db.upcoming()) != 1:
        problems.append("upcoming() did not find the scheduled video")

    if problems:
        return bad("9.2  database CRUD", "; ".join(problems), "Check app/db.py")
    return ok("9.2  database CRUD",
              "1 song fanned into 4 videos, stats upsert per day, "
              f"subscriber delta +45 computed correctly")


def test_sql_guard():
    from app import db
    vid = db.list_videos()[0]["id"]
    problems = []
    try:
        db.update_video(vid, **{"stage='published' WHERE 1=1 --": "x"})
        problems.append("update_video accepted an unknown column name")
    except KeyError:
        pass
    try:
        db.set_stage(vid, "'; DROP TABLE videos; --")
        problems.append("set_stage accepted an arbitrary stage string")
    except ValueError:
        pass
    if len(db.list_videos()) != 4:
        problems.append("video rows were damaged")
    if problems:
        return bad("9.3  input guards", "; ".join(problems),
                   "Column whitelist / stage enum in app/db.py is not holding")
    return ok("9.3  input guards", "column whitelist and stage enum both reject bad input")


_CLIENT = None


def _client():
    """A signed-in admin client: every /api route needs a session + CSRF header."""
    global _CLIENT
    if _CLIENT is None:
        from fastapi.testclient import TestClient
        from app import auth, server
        auth.init()
        if auth.get_user("ops@totomimi.com") is None:
            auth.create_user("ops@totomimi.com", "dashboard-test-passphrase", "admin")
        c = TestClient(server.app)
        r = c.post("/api/auth/login", json={"email": "ops@totomimi.com",
                                            "password": "dashboard-test-passphrase"})
        c.headers["X-CSRF-Token"] = r.json()["csrf_token"]
        _CLIENT = c
    return _CLIENT


def test_api_reads():
    try:
        c = _client()
    except Exception as e:
        return bad("9.4  backend API", f"could not start test client: {e}",
                   "pip install fastapi httpx")

    problems = []
    checks = {
        "/api/overview": lambda j: j["videos"] == 4,
        "/api/videos":   lambda j: len(j) == 4,
        "/api/videos?lang=te": lambda j: len(j) == 1,
        "/api/calendar": lambda j: isinstance(j, list),
        "/api/top":      lambda j: isinstance(j, list),
        "/api/events":   lambda j: len(j) >= 1,
        "/api/channels/te/series": lambda j: len(j) == 2,
        "/api/youtube/status": lambda j: (
            j["channel_name"] == "Toto & Mimi"
            and j["languages"] == ["te", "en", "ta", "hi"]
            and isinstance(j["authorized"], bool)
        ),
        "/api/health":   lambda j: "services" in j and "channels" in j,
    }
    for url, valid in checks.items():
        r = c.get(url)
        if r.status_code != 200:
            problems.append(f"{url} -> HTTP {r.status_code}")
        elif not valid(r.json()):
            problems.append(f"{url} -> unexpected body")

    h = c.get("/api/health").json()
    if set(h["channels"]) != {"te", "en", "ta", "hi"}:
        problems.append("health does not report all four localized languages")

    if problems:
        return bad("9.4  backend API", "; ".join(problems), "Check app/server.py")
    return ok("9.4  backend API", f"{len(checks)} endpoints answered correctly")


def test_api_writes():
    c = _client()
    problems = []

    # bad language rejected
    if c.get("/api/videos?lang=zz").status_code != 400:
        problems.append("unknown lang filter was not rejected")
    # bad stage rejected
    if c.get("/api/videos?stage=nonsense").status_code != 400:
        problems.append("unknown stage filter was not rejected")
    # unknown video 404s
    if c.post("/api/videos/99999/stage", json={"stage": "published"}).status_code != 404:
        problems.append("stage change on a missing video did not 404")

    from app import db
    vid = db.list_videos(lang="en")[0]["id"]

    # a past publish time must be refused, not silently accepted
    r = c.post(f"/api/videos/{vid}/schedule", json={"publish_at": "2020-01-01 06:30"})
    if r.status_code != 400:
        problems.append("a publish time in the past was accepted")

    # malformed date refused
    if c.post(f"/api/videos/{vid}/schedule",
              json={"publish_at": "next tuesday"}).status_code != 400:
        problems.append("a malformed publish time was accepted")

    agent_on = c.post("/api/revenue/automation", json={"seo": True})
    if agent_on.status_code != 409:
        problems.append(f"prototype SEO automation was not blocked ({agent_on.status_code})")
    agent_off = c.post("/api/revenue/automation",
                       json={"global": False, "seo": False, "marketing": False, "traffic": False})
    if agent_off.status_code != 200:
        problems.append(f"prototype agent disable request failed ({agent_off.status_code})")
    agent_status = c.get("/api/revenue/metrics")
    if (agent_status.status_code != 200 or agent_status.json().get("agents_enabled") is not False
            or any(agent_status.json().get("settings", {}).values())):
        problems.append("agent status does not accurately report disabled prototypes")

    # a valid future time is stored in IST. The stage only becomes 'scheduled'
    # once the server has actually uploaded the video (POST /publish).
    future = (dt.date.today() + dt.timedelta(days=10)).strftime("%Y-%m-%d") + " 06:30"
    r = c.post(f"/api/videos/{vid}/schedule", json={"publish_at": future})
    if r.status_code != 200:
        problems.append(f"valid schedule rejected: {r.status_code} {r.text[:120]}")
    elif "+05:30" not in (r.json()["publish_at"] or ""):
        problems.append(f"publish_at is not IST: {r.json()['publish_at']}")

    # duplicate production refused
    c.post("/api/songs", json={"topic": "a brand new topic"})
    if c.post("/api/songs", json={"topic": "a brand new topic"}).status_code != 409:
        problems.append("duplicate production slug was not rejected with 409")

    if problems:
        return bad("9.5  API input validation", "; ".join(problems),
                   "Check the write endpoints in app/server.py")
    return ok("9.5  API input validation",
              "past dates, bad dates, unknown ids and duplicate slugs all rejected")


def test_instagram():
    from app import instagram
    problems = []

    probe = instagram.check_config("te")
    if probe["ready"] and not probe["problems"]:
        detail = "credentials present"
    else:
        detail = "not configured yet: " + ", ".join(probe["problems"])

    cap = instagram.caption_for("Counting Mangoes", "te", ["mango", "counting"])
    if "Counting Mangoes" not in cap:
        problems.append("caption is missing the title")
    if "#totomimi" not in cap:
        problems.append("caption is missing the brand hashtag")
    if cap.count("#") > 15:
        problems.append(f"caption has {cap.count('#')} hashtags; Instagram allows 30 "
                        "but more than ~15 reads as spam")

    # the single most likely mistake: handing Instagram a local file path
    try:
        instagram.publish_reel("te", r"F:\TOTMIMI_PROJECT\output\final.mp4", "test")
        problems.append("a local file path was accepted as video_url")
    except instagram.InstagramError as e:
        if "https" not in str(e).lower():
            problems.append("local-path error does not explain the https requirement")
    except Exception as e:
        problems.append(f"unexpected error type {type(e).__name__}: {e}")

    if problems:
        return bad("9.6  Instagram module", "; ".join(problems),
                   "Check app/instagram.py")
    return ok("9.6  Instagram module",
              f"{detail}; caption builder and local-path guard both correct")


def test_mark_published():
    from app import db, youtube_stats
    # One uploaded video is past its time, one uploaded video is in the future,
    # and one due video has no YouTube upload id.
    vids = db.list_videos(lang="ta")
    v = vids[0]["id"]
    past = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=2)).isoformat()
    db.update_video(v, publish_at=past, youtube_id="uploaded-ta")
    db.set_stage(v, "scheduled")

    hi = db.list_videos(lang="hi")[0]["id"]
    future = (dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)).isoformat()
    db.update_video(hi, publish_at=future, youtube_id="uploaded-hi")
    db.set_stage(hi, "scheduled")

    en = db.list_videos(lang="en")[0]["id"]
    db.update_video(en, publish_at=past)
    db.set_stage(en, "scheduled")

    moved = youtube_stats.mark_published()
    problems = []
    if moved != 1:
        problems.append(f"promoted {moved} videos, expected exactly 1")
    if db.get_video(v)["stage"] != "published":
        problems.append("the past-dated video was not promoted")
    if db.get_video(hi)["stage"] != "scheduled":
        problems.append("a future-dated video was promoted early")
    if db.get_video(en)["stage"] != "scheduled":
        problems.append("a due video without a YouTube id was marked published")

    if problems:
        return bad("9.7  publish promotion", "; ".join(problems),
                   "Check mark_published() in app/youtube_stats.py")
    return ok("9.7  publish promotion",
              "only an uploaded, past-dated video is promoted")


def test_dashboard_contract():
    """Every /api path the React dashboard calls must exist on the server."""
    import re
    from config import ROOT
    from app import server
    src = ROOT.parent / "src"
    if not src.exists():
        return skip("9.8  dashboard contract", "frontend source not found next to toto/")
    called = set()
    for f in list(src.rglob("*.tsx")) + list(src.rglob("*.ts")):
        for m in re.finditer(r"/api/[A-Za-z0-9_\-/${}.]*", f.read_text(encoding="utf-8")):
            path = re.sub(r"\$\{[^}]*\}", "{x}", m.group(0)).split("?")[0].rstrip("/")
            if not path.startswith("/api/public"):   # TanStack server routes, served by Node
                called.add(path)
    routes = [re.sub(r"\{[^}]+\}", "{x}", getattr(r, "path", "")) for r in server.app.routes]
    def known(p):
        return any(p == r or (r.endswith("{x}") and p.startswith(r[:-3])) for r in routes)
    missing = sorted(p for p in called if not known(p))
    if missing:
        return bad("9.8  dashboard contract", "frontend calls missing routes: " + ", ".join(missing),
                   "Add the route to app/server.py or fix the frontend path")
    return ok("9.8  dashboard contract", f"{len(called)} frontend API paths all exist on the server")


def run():
    from _harness import timed
    results = [timed(test_language_config), timed(test_db_crud)]
    if results[1].status != "PASS":
        return results + [skip("9.3-9.7", "database failed, later checks would cascade")]
    results += [timed(test_sql_guard), timed(test_api_reads), timed(test_api_writes),
                timed(test_instagram), timed(test_mark_published),
                timed(test_dashboard_contract)]
    return results


if __name__ == "__main__":
    from run_all import report
    report("TEST 9 - DASHBOARD", run())
