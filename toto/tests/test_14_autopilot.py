"""
tests/test_14_autopilot.py
──────────────────────────
Continuous posting with Telegram as the only gateway.

  14.1  publish slots: parsing, next free slot, 2-hour lead, taken slots skipped
  14.2  paused autopilot does nothing; running autopilot starts a new song
  14.3  spend guards: daily render cap and pipeline buffer
  14.4  approved videos upload first, and get a slot if theirs has passed
  14.5  a failed upload is not retried until Retry is pressed in Telegram
  14.6  Telegram updates from any other chat are ignored
  14.7  Approve / Reject / Redo visuals buttons
  14.8  /pause /resume /topic /status commands
  14.9  song sent as a Telegram reply lands on the right video and unblocks it
  14.10 review message: thumbnail, 480p preview, approval buttons
  14.11 retention at 30 s from a YouTube Analytics curve
  14.12 YouTube upload body: AI disclosure on, only writable status fields
  14.13 FULL loop: autopilot -> song by Telegram -> render -> Approve -> YouTube
  14.14 a refused Telegram poll (second reader, bad token, webhook) is reported and backed off
  14.15 SONG_PROVIDER=lyria finishes a video that was waiting for a manual song
  14.16 /slots <times> from Telegram changes the publish slots ('daily 20:00')
  14.17 /status shows a failure's reason; /retry re-renders the same day past the daily cap
  14.18 a crashed (zombie) or frozen render is failed, stopped and reported with Retry
  14.19 Gemini calls time out and are retried instead of hanging forever
  14.20 a render that stopped mid-way shows in /status and /retry resumes it
  14.21 /pause stops new videos, but approved videos still upload

Offline. Telegram, YouTube and the job processes are replaced by recorders.
"""
import datetime as dt
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from _harness import ok, bad, skip, timed  # noqa: E402

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
CHAT = "555"
SENT: list = []
STARTED: list = []


def _setup():
    import config
    from app import db, notify, telegram_bot, jobs, autopilot
    config.FREE_ONLY = False
    tmp = Path(tempfile.mkdtemp(prefix="totomimi_auto_"))
    db.DB_PATH = tmp / "auto.db"
    db.init(db.DB_PATH)
    config.GEMINI_API_KEY = None                  # topic bank, no network
    notify.telegram_config = lambda: ("token", CHAT)

    def fake_api(method, files=None, timeout=60, **payload):
        SENT.append((method, payload, sorted(files or {})))
        if method == "getFile":
            return {"file_path": "music/file_1.mp3"}
        return {"message_id": 1000 + len(SENT)}

    telegram_bot._api = fake_api
    telegram_bot._download = lambda path: b"ID3" + b"\0" * 5000

    def fake_start(kind, video_id, created_by):
        jid = db.create_job(kind, video_id, created_by=created_by)
        db.update_job(jid, status="completed")
        STARTED.append((kind, video_id))
        return jid

    jobs.start = fake_start
    autopilot.jobs.start = fake_start
    return db, telegram_bot, autopilot


def _cb(data, chat=CHAT):
    return {"update_id": 1, "callback_query": {"id": "cb1", "data": data,
                                               "message": {"message_id": 77, "chat": {"id": int(chat)}}}}


def _msg(text="", chat=CHAT, **extra):
    m = {"message_id": 90, "chat": {"id": int(chat)}, "text": text}
    m.update(extra)
    return {"update_id": 2, "message": m}


def test_slots(db, tg, ap):
    ap.set_setting("slots", "Mon 18:00, Fri 07:30")
    now = dt.datetime(2026, 10, 5, 17, 0, tzinfo=IST)          # Monday 17:00
    first = ap.next_free_slot(now)
    problems = []
    if first != dt.datetime(2026, 10, 9, 7, 30, tzinfo=IST):    # Mon 18:00 is < 2h away
        problems.append(f"first slot {first}")
    sid = db.create_song("slot-hold", "slot hold", "", ["te"])
    v = [x for x in db.list_videos() if x["song_id"] == sid][0]
    db.update_video(v["id"], publish_at=first.isoformat())
    db.set_stage(v["id"], "scheduled")
    second = ap.next_free_slot(now)
    if second != dt.datetime(2026, 10, 12, 18, 0, tzinfo=IST):
        problems.append(f"taken slot not skipped: {second}")
    try:
        ap.set_setting("slots", "Funday 25:00")
        problems.append("bad slot accepted")
    except ValueError:
        pass
    db.set_stage(v["id"], "published")
    ap.set_setting("slots", ap.DEFAULTS["slots"])
    if problems:
        return bad("14.1 publish slots", "; ".join(problems))
    return ok("14.1 publish slots", "2 h lead, taken slots skipped, bad input rejected")


def test_balanced_language_rotation(db, tg, ap):
    import config

    original = db.get_config("autopilot_last_lang", "")
    original_list_videos = db.list_videos
    original_in_flight = ap.in_flight
    ap.set_setting("lang", "balanced")
    db.set_config("autopilot_last_lang", "")
    db.list_videos = lambda **kwargs: [] if kwargs.get("lang") else original_list_videos(**kwargs)
    try:
        selected = [ap._next_language() for _ in config.LANGUAGES]
        problems = []
        if selected != list(config.LANGUAGES):
            problems.append(f"tied channels did not rotate deterministically: {selected}")
        ap.in_flight = lambda lang: {"te": 1, "en": 2, "ta": 3, "hi": 4}[lang]
        if ap.in_flight_selected() != 10:
            problems.append("balanced in-flight count did not aggregate all four languages")
        ap.set_setting("lang", "ta")
        if ap._next_language() != "ta":
            problems.append("single-language selection was not respected")
        try:
            ap.set_setting("lang", "unsupported")
            problems.append("unsupported channel was accepted")
        except ValueError:
            pass
    finally:
        db.list_videos = original_list_videos
        ap.in_flight = original_in_flight
        db.set_config("autopilot_last_lang", original)
        ap.set_setting("lang", "balanced")
    if problems:
        return bad("14.22 balanced language rotation", "; ".join(problems))
    return ok("14.22 balanced language rotation", "tie rotation, four-language flight count, single-language choice, and validation")


def test_paused_then_new(db, tg, ap):
    ap.set_setting("enabled", "0")
    if ap.tick() != "paused":
        return bad("14.2 pause / new song", "paused autopilot acted")
    ap.set_setting("enabled", "1")
    did = ap.tick()
    if not did.startswith("new ") or STARTED[-1][0] != "render":
        return bad("14.2 pause / new song", f"tick did {did!r}")
    return ok("14.2 pause / new song", did)


def test_guards(db, tg, ap):
    # cap is 1/day and the previous test used it
    did = ap.tick()
    if did != "daily cap reached":
        return bad("14.3 spend guards", f"expected cap, got {did!r}")
    ap.set_setting("max_per_day", "10")
    ap.set_setting("buffer", "2")
    # the new song from 14.2 is in flight (planned); one more fits, then the buffer is full
    for v in db.list_videos():
        if v["stage"] == "planned":
            db.set_stage(v["id"], "awaiting_approval")
    ap.tick()
    for v in db.list_videos():
        if v["stage"] == "planned":
            db.set_stage(v["id"], "awaiting_approval")
    did = ap.tick()
    ap.set_setting("buffer", "3")
    if did != "buffer full":
        return bad("14.3 spend guards", f"expected buffer full, got {did!r}")
    return ok("14.3 spend guards", "daily cap and buffer both stop new renders")


def test_publish_first(db, tg, ap):
    v = [x for x in db.list_videos() if x["stage"] == "awaiting_approval"][0]
    past = (dt.datetime.now(IST) - dt.timedelta(hours=1)).isoformat()
    db.update_video(v["id"], publish_at=past)
    db.set_stage(v["id"], "approved")
    did = ap.tick()
    after = db.get_video(v["id"])
    if did != f"publish {v['id']}":
        return bad("14.4 uploads first", f"tick did {did!r}")
    if dt.datetime.fromisoformat(after["publish_at"]) <= dt.datetime.now(IST):
        return bad("14.4 uploads first", "a past slot was kept")
    return ok("14.4 uploads first", "approved video uploaded before new renders, past slot replaced")


def test_failed_publish_blocked(db, tg, ap):
    v = [x for x in db.list_videos() if x["stage"] == "approved"][0]
    with db.connect() as c:
        c.execute("UPDATE jobs SET status='failed' WHERE video_id=? AND type='publish'", (v["id"],))
    did = ap.tick()
    if did.startswith("publish"):
        return bad("14.5 no blind retries", "failed upload retried automatically")
    tg.handle_update(_cb(f"rt:{v['id']}"))
    did = ap.tick()
    if did != f"publish {v['id']}":
        return bad("14.5 no blind retries", f"Retry did not re-queue: {did!r}")
    db.set_stage(v["id"], "scheduled")
    return ok("14.5 no blind retries", "blocked until Retry, then uploaded")


def test_foreign_chat(db, tg, ap):
    v = [x for x in db.list_videos() if x["stage"] == "awaiting_approval"][0]
    tg.handle_update(_cb(f"ap:{v['id']}", chat="999"))
    tg.handle_update(_msg("/pause", chat="999"))
    if db.get_video(v["id"])["stage"] != "awaiting_approval" or ap.setting("enabled") != "1":
        return bad("14.6 other chats ignored", "a stranger changed state")
    return ok("14.6 other chats ignored", "approve and /pause from chat 999 had no effect")


def test_buttons(db, tg, ap):
    from pipeline import runner
    problems = []
    waiting = [x for x in db.list_videos() if x["stage"] == "awaiting_approval"]
    a = waiting[0]
    tg.handle_update(_cb(f"ap:{a['id']}"))
    av = db.get_video(a["id"])
    if av["stage"] != "approved" or not av["publish_at"]:
        problems.append("approve did not schedule")
    tg.handle_update(_cb(f"ap:{a['id']}"))           # double press is harmless
    sid = db.create_song("btn-test", "button test", "", ["te"])
    b = [x for x in db.list_videos() if x["song_id"] == sid][0]
    db.set_stage(b["id"], "awaiting_approval")
    job = runner.job_dir_for(b)
    (job / "images").mkdir(parents=True, exist_ok=True)
    (job / "images" / "scene_01.jpg").write_bytes(b"x")
    (job / "final.mp4").write_bytes(b"x")
    (job / "song.mp3").write_bytes(b"x")
    db.update_video(b["id"], job_dir=str(job))
    tg.handle_update(_cb(f"rd:{b['id']}"))
    if db.get_video(b["id"])["stage"] != "song_ready" or (job / "final.mp4").exists() \
            or (job / "images").exists() or not (job / "song.mp3").exists():
        problems.append("redo did not reset visuals while keeping the song")
    db.set_stage(b["id"], "awaiting_approval")
    tg.handle_update(_cb(f"rj:{b['id']}"))
    if db.get_video(b["id"])["stage"] != "rejected":
        problems.append("reject did not reject")
    shutil.rmtree(job, ignore_errors=True)
    db.set_stage(a["id"], "scheduled")
    if problems:
        return bad("14.7 Telegram buttons", "; ".join(problems))
    return ok("14.7 Telegram buttons", "approve→slot, redo keeps song, reject, double press safe")


def test_commands(db, tg, ap):
    SENT.clear()
    tg.handle_update(_msg("/pause"))
    paused = ap.setting("enabled") == "0"
    tg.handle_update(_msg("/resume"))
    tg.handle_update(_msg("/topic Bathukamma flowers song"))
    tg.handle_update(_msg("/status"))
    queued = any(s["topic"] == "Bathukamma flowers song" for s in db.list_songs())
    texts = " ".join(p.get("text", "") for m, p, f in SENT if m == "sendMessage")
    if not (paused and ap.setting("enabled") == "1" and queued and "In flight" in texts):
        return bad("14.8 Telegram commands", f"paused={paused} queued={queued}")
    return ok("14.8 Telegram commands", "/pause, /resume, /topic queued, /status answered")


def test_song_reply(db, tg, ap):
    from pipeline import runner
    sid = db.create_song("song-reply", "song reply test", "", ["te"])
    v = [x for x in db.list_videos() if x["song_id"] == sid][0]
    job = runner.job_dir_for(v)
    job.mkdir(parents=True, exist_ok=True)
    (job / "lyrics.txt").write_text("la la", encoding="utf-8")
    (job / "suno_style.txt").write_text("pop", encoding="utf-8")
    db.update_video(v["id"], job_dir=str(job))
    db.set_stage(v["id"], "song_pending")
    jid = db.create_job("render", v["id"], created_by="autopilot")
    db.update_job(jid, status="needs_input")
    SENT.clear()
    tg.ask_for_song(v["id"])
    lyrics_msg = [p for m, p, f in SENT if m == "sendMessage"][-1]
    mid = 1000 + len(SENT)
    tg.handle_update(_msg("", audio={"file_id": "F1", "file_size": 4_000_000, "file_name": "Song.mp3"},
                          reply_to_message={"message_id": mid}))
    problems = []
    if "Reply to THIS message" not in lyrics_msg["text"]:
        problems.append("lyrics message has no reply instruction")
    if db.get_video(v["id"])["stage"] != "song_ready" or not (job / "song.mp3").exists():
        problems.append("song not attached")
    if ap._blocked(v["id"], "render"):
        problems.append("render still blocked after the song arrived")
    shutil.rmtree(job, ignore_errors=True)
    db.set_stage(v["id"], "rejected")
    if problems:
        return bad("14.9 song by Telegram reply", "; ".join(problems))
    return ok("14.9 song by Telegram reply", "saved to the right video, stage song_ready, render unblocked")


def test_review_message(db, tg, ap):
    if not shutil.which("ffmpeg"):
        return skip("14.10 review message", "ffmpeg missing")
    import config
    from pipeline import runner
    sid = db.create_song("review-msg", "review message", "Review Song", ["te"])
    v = [x for x in db.list_videos() if x["song_id"] == sid][0]
    job = runner.job_dir_for(v)
    job.mkdir(parents=True, exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "testsrc=s=1920x1080:d=3",
                    "-f", "lavfi", "-i", "sine=d=3", "-shortest", str(job / "final.mp4")], check=True)
    from PIL import Image
    Image.new("RGB", (1280, 720), (200, 50, 50)).save(job / "thumbnail.jpg")
    db.update_video(v["id"], job_dir=str(job), video_path=runner.media_path(job / "final.mp4"),
                    thumb_path=runner.media_path(job / "thumbnail.jpg"), duration_sec=3)
    db.set_stage(v["id"], "awaiting_approval")
    SENT.clear()
    tg.send_review(v["id"])
    methods = [m for m, p, f in SENT]
    buttons = SENT[-1][1].get("reply_markup", {}).get("inline_keyboard", [])
    datas = {b["callback_data"] for row in buttons for b in row}
    preview = job / "preview_480p.mp4"
    shutil.rmtree(job, ignore_errors=True)
    db.set_stage(v["id"], "rejected")
    if methods[:2] != ["sendPhoto", "sendVideo"] or datas != {f"ap:{v['id']}", f"rd:{v['id']}", f"rj:{v['id']}"}:
        return bad("14.10 review message", f"sent {methods}, buttons {datas}")
    return ok("14.10 review message", "thumbnail + 480p preview + Approve/Redo/Reject")


def test_retention_math(db, tg, ap):
    from app.youtube_stats import retention_at
    rows = [[i / 100, 1.2 - i / 100] for i in range(1, 101)]
    at_20 = retention_at(rows, 30, 150)                   # 30 s of 150 s = 0.20 -> 1.00
    capped = retention_at([[0.2, 1.3]], 30, 150)          # rewinds push it over 1
    nearest = retention_at([[0.1, 0.9], [0.2, 0.4], [0.3, 0.3]], 30, 150)
    if (at_20, capped, nearest) != (100.0, 100.0, 40.0) or retention_at([], 30, 150) is not None:
        return bad("14.11 retention at 30 s", f"got {at_20}, {capped}, {nearest}")
    return ok("14.11 retention at 30 s", "nearest curve point, capped at 100%, empty -> none")


def test_upload_body(db, tg, ap):
    from pipeline import upload

    class Req:
        def next_chunk(self):
            return None, {"id": "YT123"}

    class Videos:
        body = None

        def insert(self, part, body, media_body):
            Videos.body = body
            return Req()

    class YT:
        def videos(self):
            return Videos()

    f = Path(tempfile.mkdtemp()) / "v.mp4"
    f.write_bytes(b"\0" * 1024)
    when = dt.datetime(2030, 1, 1, 18, 0, tzinfo=IST)
    vid = upload._upload_video(YT(), f, "t", "d", ["a"], when, "te")
    st = Videos.body["status"]
    problems = []
    if st.get("containsSyntheticMedia") is not True:
        problems.append("AI disclosure not set")
    if st.get("selfDeclaredMadeForKids") is not True or "madeForKids" in st:
        problems.append("made-for-kids field wrong")
    if {"categoryId", "language"} & set(st):
        problems.append("snippet fields leaked into status")
    if st.get("privacyStatus") != "private" or not st.get("publishAt") or vid != "YT123":
        problems.append("schedule fields wrong")
    if problems:
        return bad("14.12 YouTube upload body", "; ".join(problems))
    return ok("14.12 YouTube upload body", "AI disclosure on, made for kids, private + publishAt")


def test_full_loop(db, tg, ap):
    """Autopilot -> lyrics -> song by Telegram reply -> render -> review ->
    Approve button -> YouTube upload. Jobs run in-process; only Gemini,
    Telegram and YouTube network calls are faked."""
    if not shutil.which("ffmpeg"):
        return skip("14.13 full posting loop", "ffmpeg missing")
    try:
        import google.genai  # noqa: F401
    except Exception:
        return skip("14.13 full posting loop", "google-genai not installed")
    import config
    import test_13_providers as t13
    from app import run_job, jobs
    from pipeline import runner, upload

    t13._install_fake()                           # Gemini plan + images
    config.SONG_PROVIDER = "manual"
    for v in db.list_videos():                    # start from an empty pipeline
        if v["stage"] not in ("published", "scheduled", "rejected"):
            db.set_stage(v["id"], "rejected")
    ap.set_setting("enabled", "1")
    ap.set_setting("lang", "te")
    ap.set_setting("max_per_day", "10")

    def run_inline(kind, video_id, created_by):
        jid = db.create_job(kind, video_id, created_by=created_by)
        db.update_job(jid, status="running")
        run_job.main(jid)
        return jid
    jobs.start = run_inline
    ap.jobs.start = run_inline
    orig_plan = runner.plan
    runner.plan = lambda video_id, progress, scenes=11: orig_plan(video_id, progress, scenes=4)
    song = Path(tempfile.mkdtemp()) / "suno.mp3"
    t13._song_mp3(song, seconds=12)
    tg._download = lambda path: song.read_bytes()
    token = upload.token_path_for("te")
    made_token = not token.exists()
    if made_token:
        token.parent.mkdir(parents=True, exist_ok=True)
        token.write_text("{}")
    uploads = []
    orig_upload = upload.upload
    upload.upload = lambda *a, **k: uploads.append(a) or f"YT{len(uploads)}"
    audited = config.YOUTUBE_API_AUDITED
    config.YOUTUBE_API_AUDITED = True             # the server uploads (16.15 covers the unaudited pack)
    steps, vid = [], None
    try:
        SENT.clear()
        did = ap.tick()                                       # new topic -> plan -> needs song
        vid = int(did.split()[1].rstrip(":"))
        steps.append(f"tick1 {did} -> {db.get_video(vid)['stage']}")
        ask = [i for i, (m, p, f) in enumerate(SENT) if "Reply to THIS message" in p.get("text", "")]
        tg.handle_update(_msg("", audio={"file_id": "F", "file_size": song.stat().st_size,
                                         "file_name": "suno.mp3"},
                              reply_to_message={"message_id": 1001 + ask[-1]}))
        steps.append(f"song -> {db.get_video(vid)['stage']}")
        SENT.clear()
        did = ap.tick()                                       # full render -> review
        review = [m for m, p, f in SENT]
        steps.append(f"tick2 {did} -> {db.get_video(vid)['stage']}, telegram {review}")
        tg.handle_update(_cb(f"ap:{vid}"))
        steps.append(f"approve -> {db.get_video(vid)['stage']}")
        SENT.clear()
        did = ap.tick()                                       # upload
        v = db.get_video(vid)
        steps.append(f"tick3 {did} -> {v['stage']} {v['youtube_id']}")
        posted = any("Uploaded" in p.get("text", "") for m, p, f in SENT)
        with db.connect() as c:
            n_shorts = c.execute("SELECT COUNT(*) n FROM shorts WHERE video_id=? AND youtube_id IS NOT NULL",
                                 (vid,)).fetchone()["n"]
    finally:
        runner.plan = orig_plan
        upload.upload = orig_upload
        config.YOUTUBE_API_AUDITED = audited
        if made_token:
            token.unlink(missing_ok=True)
        if vid:
            shutil.rmtree(runner.job_dir_for(db.get_video(vid)), ignore_errors=True)
    v = db.get_video(vid)
    good = (v["stage"] == "scheduled" and v["youtube_id"] == "YT1" and posted
            and n_shorts >= 1 and len(uploads) == 1 + n_shorts and "sendVideo" in review)
    if not good:
        return bad("14.13 full posting loop", " | ".join(steps) +
                   f" | posted={posted} uploads={len(uploads)} shorts={n_shorts}")
    return ok("14.13 full posting loop",
              f"#{vid}: needs song → song_ready → rendered + reviewed → approved → "
              f"uploaded (1 video + {n_shorts} shorts), Telegram told, live {v['publish_at'][:16]}")


def test_poll_errors(db, tg, ap):
    """A refused getUpdates must raise, back off and be visible - never look like 'no messages'."""
    import types

    class Reply:
        def __init__(self, status, data):
            self.status_code, self._data = status, data

        def json(self):
            return self._data

    def refused(code, desc):
        return Reply(code, {"ok": False, "error_code": code, "description": desc})

    replies = []
    real = tg.requests
    tg.requests = types.SimpleNamespace(get=lambda *a, **k: replies.pop(0))
    tg._last_status = None
    problems = []
    cases = [
        (refused(409, "Conflict: terminated by other getUpdates request"), "another program", 30),
        (refused(401, "Unauthorized"), "BotFather", 300),
        (refused(409, "Conflict: can't use getUpdates method while webhook is active"), "webhook", 120),
        (refused(429, "Too Many Requests"), "rate limit", 30),
    ]
    try:
        for reply, words, wait in cases:
            replies.append(reply)
            try:
                tg.poll_once(timeout=0)
                problems.append(f"{reply._data['description']}: swallowed")
                continue
            except tg.PollError as e:
                if words not in str(e) or e.wait != wait:
                    problems.append(f"{reply._data['description']}: '{e}' wait {e.wait}")
            if words not in db.get_config(tg.POLL_STATUS_KEY, ""):
                problems.append(f"status not saved for {words}")
        replies.append(Reply(200, {"ok": True, "result": []}))
        if tg.poll_once(timeout=0) != 0 or db.get_config(tg.POLL_STATUS_KEY) != "ok":
            problems.append("good poll did not reset the status to ok")
        msgs = [e["message"] for e in db.recent_events(20) if e["stage"] == "telegram"]
        if sum("polling failed" in m for m in msgs) != 4 or "Telegram polling is working again" not in msgs:
            problems.append(f"events: {msgs[:6]}")
    finally:
        tg.requests = real
    if problems:
        return bad("14.14 Telegram poll errors", "; ".join(problems))
    return ok("14.14 Telegram poll errors", "conflict / bad token / webhook / rate limit reported and backed off")


def test_auto_song(db, tg, ap):
    """SONG_PROVIDER=lyria: a video left waiting for a manual song is finished automatically."""
    import config
    from app import jobs
    for v in db.list_videos():
        if v["stage"] not in ("scheduled", "published", "rejected"):
            db.set_stage(v["id"], "rejected")
    ap.set_setting("enabled", "1")
    vid = ap.queue_topic("auto song test", source="test")
    db.set_stage(vid, "song_pending")
    started = []

    def record(kind, video_id, created_by):     # 14.13 leaves a real runner installed
        jid = db.create_job(kind, video_id, created_by=created_by)
        db.update_job(jid, status="completed")
        started.append((kind, video_id))
        return jid
    saved = (config.SONG_PROVIDER, jobs.start, ap.jobs.start)
    jobs.start = ap.jobs.start = record
    try:
        config.SONG_PROVIDER = "manual"
        ap.tick()
        manual_started = ("render", vid) in started
        config.SONG_PROVIDER = "lyria"
        did_auto = ap.tick()
    finally:
        config.SONG_PROVIDER, jobs.start, ap.jobs.start = saved
    if manual_started:
        return bad("14.15 automatic songs", "manual mode re-rendered a video still waiting for its song")
    if did_auto != f"render {vid}":
        return bad("14.15 automatic songs", f"lyria mode tick did {did_auto!r}")
    return ok("14.15 automatic songs", "waits for the MP3 in manual mode, renders it with Lyria in lyria mode")


def test_set_slots(db, tg, ap):
    """/slots <times> from Telegram changes the publish slots; 'daily' means all seven days."""
    saved = ap.setting("slots")
    problems = []
    try:
        if len(ap.parse_slots("Daily 20:00")) != 7 or len(ap.parse_slots("everyday 07:30, Sat 20:00")) != 8:
            problems.append("daily did not expand to all seven days")
        n = len(SENT)
        tg.handle_update(_msg("/slots daily 20:00"))
        if ap.setting("slots") != "daily 20:00":
            problems.append(f"slots not saved: {ap.setting('slots')!r}")
        texts = [p.get("text", "") for m, p, f in SENT[n:]]
        if not any("Publish slots set" in t for t in texts) or not any("20:00" in t for t in texts):
            problems.append(f"reply: {texts}")
        sat = dt.datetime(2026, 10, 3, 8, 0, tzinfo=IST)        # a Saturday morning
        if ap.free_slots(1, sat)[0] != sat.replace(hour=20):
            problems.append(f"next slot {ap.free_slots(1, sat)[0]} is not the same evening")
        n = len(SENT)
        tg.handle_update(_msg("/slots someday 25:00"))
        if ap.setting("slots") != "daily 20:00" or not any("Bad slot" in p.get("text", "") for m, p, f in SENT[n:]):
            problems.append("a bad value was saved or not explained")
    finally:
        ap.set_setting("slots", saved)
    if problems:
        return bad("14.16 /slots from Telegram", "; ".join(problems))
    return ok("14.16 /slots from Telegram", "daily 20:00 saved, same-evening slot, bad value refused")


def test_retry_past_cap(db, tg, ap):
    """Retry on a failed render runs today even when the daily cap is used up."""
    from app import jobs
    for v in db.list_videos():
        if v["stage"] not in ("scheduled", "published", "rejected"):
            db.set_stage(v["id"], "rejected")
    ap.set_setting("enabled", "1")
    saved = (ap.setting("max_per_day"), jobs.start, ap.jobs.start)
    started = []

    def record(kind, video_id, created_by):
        jid = db.create_job(kind, video_id, created_by=created_by)
        db.update_job(jid, status="completed")
        started.append((kind, video_id))
        return jid
    jobs.start = ap.jobs.start = record
    try:
        ap.set_setting("max_per_day", "1")
        vid = ap.queue_topic("retry past cap test", source="test")
        jid = db.create_job("render", vid, created_by="autopilot")      # today's one render...
        # ...failed for a real fault (a Google limit or credits would continue by itself, 16.14)
        db.update_job(jid, status="failed", message="Quality check failed: song too short")
        db.set_stage(vid, "failed", error="Quality check failed: song too short")
        blocked = ap.tick()
        status = ap.status_text()
        n = len(SENT)
        tg.handle_update(_msg("/retry"))                                  # operator sends /retry
        retried_msg = any(f"#{vid} will be retried" in p.get("text", "") for m, p, f in SENT[n:])
        did = ap.tick()
    finally:
        ap.set_setting("max_per_day", saved[0])
        jobs.start, ap.jobs.start = saved[1], saved[2]
    if blocked.startswith("render") or ("render", vid) in started[:-1]:
        return bad("14.17 retry past the daily cap", f"failed render re-ran without Retry: {blocked!r}")
    if f"#{vid} failed: Quality check failed: song too short" not in status or "/retry" not in status:
        return bad("14.17 retry past the daily cap", f"/status does not show the failure: {status!r}")
    if not retried_msg:
        return bad("14.17 retry past the daily cap", "/retry was not acknowledged")
    if did != f"render {vid}":
        return bad("14.17 retry past the daily cap", f"after /retry the tick did {did!r}")
    return ok("14.17 retry past the daily cap", "/status shows why; /retry re-renders the same day")


def test_stuck_jobs(db, tg, ap):
    """A dead (zombie) or frozen job is failed, its process stopped, and Telegram gets Retry."""
    import os
    import subprocess
    import time as _time
    from app import jobs
    if os.name != "posix":
        return skip("14.18 stuck jobs", "process-group and zombie checks require the Linux deployment environment")
    problems = []

    def job_for(pid, minutes_ago=0):
        vid = ap.queue_topic(f"stuck job test {pid}", source="test")
        db.set_stage(vid, "timed")
        jid = db.create_job("render", vid, created_by="autopilot")
        db.update_job(jid, status="running", message="Scene image 3/11", pid=pid)
        if minutes_ago:
            old = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=minutes_ago)).isoformat()
            with db.connect() as c:
                c.execute("UPDATE jobs SET updated_at=? WHERE id=?", (old, jid))
        return vid, jid

    for v in db.list_videos():
        if v["stage"] not in ("scheduled", "published", "rejected"):
            db.set_stage(v["id"], "rejected")
    with db.connect() as c:
        c.execute("UPDATE jobs SET status='completed' WHERE status IN ('pending', 'running')")

    # 1. a child that crashed: it exits but nobody waits for it, so it stays a zombie
    dead = subprocess.Popen(["true"])
    for _ in range(200):
        _time.sleep(0.05)
        with open(f"/proc/{dead.pid}/stat") as f:
            if f.read().rsplit(")", 1)[1].split()[0] == "Z":
                break
    vid1, jid1 = job_for(dead.pid)
    n = len(SENT)
    if jobs.busy() is not None:
        problems.append("zombie job still counted as running")
    if db.get_job(jid1)["status"] != "failed" or db.get_video(vid1)["stage"] != "failed":
        problems.append("zombie job/video not marked failed")
    if not any("failed for #%d" % vid1 in p.get("text", "") and "rt:" in json.dumps(p)
               for m, p, f in SENT[n:]):
        problems.append("no Telegram failure message with Retry for the dead job")

    # 2. a live process that stopped reporting progress two hours ago
    hung = subprocess.Popen(["sleep", "300"], start_new_session=True)
    vid2, jid2 = job_for(hung.pid, minutes_ago=120)
    if jobs.busy() is not None:
        problems.append("frozen job still counted as running")
    _time.sleep(0.3)
    if hung.poll() is None:
        problems.append("frozen process was not stopped")
        hung.kill()
    msg = db.get_job(jid2)["message"]
    if "No progress" not in msg or "Scene image 3/11" not in msg:
        problems.append(f"frozen job message: {msg!r}")
    if db.get_video(vid2)["stage"] != "failed":
        problems.append("frozen job's video not failed")

    # 3. a healthy job (recent progress, process alive) is left alone
    ok_proc = subprocess.Popen(["sleep", "300"], start_new_session=True)
    vid3, jid3 = job_for(ok_proc.pid, minutes_ago=5)
    if (jobs.busy() or {}).get("id") != jid3 or "last update 5 min ago" not in ap.status_text():
        problems.append("a healthy job was touched or /status lacks its progress")
    ok_proc.kill(); ok_proc.wait()
    with db.connect() as c:
        c.execute("UPDATE jobs SET status='completed' WHERE id=?", (jid3,))
    for v in (vid1, vid2, vid3):
        db.set_stage(v, "rejected")
    if problems:
        return bad("14.18 stuck jobs", "; ".join(problems))
    return ok("14.18 stuck jobs", "crashed and frozen renders fail with a Retry message; healthy ones run on")


def test_gemini_timeouts(db, tg, ap):
    """Gemini calls have a timeout and a timeout is retried, then reported (never a silent hang)."""
    import httpx
    import config
    from pipeline import gemini
    saved = (gemini._CLIENT, gemini.GEMINI_API_KEY, gemini.time.sleep)
    try:
        gemini._CLIENT, gemini.GEMINI_API_KEY = None, "test-key"
        timeout = gemini.client()._api_client._http_options.timeout
        calls = []

        def stalls():
            calls.append(1)
            raise httpx.ReadTimeout("read timed out")
        gemini.time.sleep = lambda s: None
        try:
            gemini._call(stalls, "Gemini image")
            err = ""
        except gemini.GeminiError as e:
            err = str(e)
    finally:
        gemini._CLIENT, gemini.GEMINI_API_KEY, gemini.time.sleep = saved
    if not timeout or timeout > 600_000:
        return bad("14.19 Gemini timeouts", f"client timeout is {timeout!r}")
    if len(calls) != 4 or "no answer from Google" not in err:
        return bad("14.19 Gemini timeouts", f"{len(calls)} tries, error {err!r}")
    return ok("14.19 Gemini timeouts", f"{timeout // 1000}s per call, timeouts retried then reported")


def test_retry_mid_stage(db, tg, ap):
    """A render that died mid-way (stage stays 'clips_done') shows in /status and /retry resumes it."""
    from app import jobs
    for v in db.list_videos():
        if v["stage"] not in ("scheduled", "published", "rejected"):
            db.set_stage(v["id"], "rejected")
    saved = (jobs.start, ap.jobs.start)
    started = []

    def record(kind, video_id, created_by):
        jid = db.create_job(kind, video_id, created_by=created_by)
        db.update_job(jid, status="completed")
        started.append((kind, video_id))
        return jid
    jobs.start = ap.jobs.start = record
    try:
        vid = ap.queue_topic("mid stage retry test", source="test")
        db.set_stage(vid, "clips_done")
        jid = db.create_job("render", vid, created_by="autopilot")
        db.update_job(jid, status="failed", message="Stopped unexpectedly (server restart?)")
        before = ap.tick()
        status = ap.status_text()
        n = len(SENT)
        tg.handle_update(_msg("/retry"))
        acked = any(f"#{vid} will be retried" in p.get("text", "") for m, p, f in SENT[n:])
        after = ap.tick()
    finally:
        jobs.start, ap.jobs.start = saved
    if before.startswith("render"):
        return bad("14.20 retry a stopped render", f"re-ran without Retry: {before!r}")
    if f"#{vid} stopped at 'clips_done'" not in status:
        return bad("14.20 retry a stopped render", f"/status: {status!r}")
    if not acked or after != f"render {vid}" or db.get_video(vid)["stage"] != "clips_done":
        return bad("14.20 retry a stopped render", f"ack={acked} tick={after!r} stage={db.get_video(vid)['stage']}")
    return ok("14.20 retry a stopped render", "shown in /status; /retry resumes from clips_done")


def test_paused_still_uploads(db, tg, ap):
    """/pause stops new videos, but an approved video still uploads."""
    for v in db.list_videos():
        if v["stage"] not in ("scheduled", "published", "rejected"):
            db.set_stage(v["id"], "rejected")
    with db.connect() as c:
        c.execute("UPDATE jobs SET status='completed' WHERE status IN ('pending', 'running')")
    vid = ap.queue_topic("paused upload test", source="test")
    db.set_stage(vid, "approved")
    ap.set_setting("enabled", "0")
    try:
        first = ap.tick()
        with db.connect() as c:
            c.execute("UPDATE jobs SET status='completed' WHERE status IN ('pending', 'running')")
        db.set_stage(vid, "scheduled")
        second = ap.tick()
    finally:
        ap.set_setting("enabled", "1")
    if first != f"publish {vid}" or second != "paused":
        return bad("14.21 paused still uploads", f"ticks {first!r}, {second!r}")
    return ok("14.21 paused still uploads", "approved video uploaded while paused; nothing new started")


def run():
    try:
        db, tg, ap = _setup()
    except Exception as e:
        return [bad("autopilot setup", f"{type(e).__name__}: {e}")]
    tests = [test_slots, test_balanced_language_rotation, test_paused_then_new, test_guards, test_publish_first,
             test_failed_publish_blocked, test_foreign_chat, test_buttons, test_commands,
             test_song_reply, test_review_message, test_retention_math, test_upload_body,
             test_full_loop, test_poll_errors, test_auto_song, test_set_slots, test_retry_past_cap, test_stuck_jobs, test_gemini_timeouts, test_retry_mid_stage,
             test_paused_still_uploads]
    return [timed(lambda t=t: t(db, tg, ap)) for t in tests]


if __name__ == "__main__":
    from run_all import report
    rs = run()
    report("Autopilot + Telegram gateway", rs)
    sys.exit(1 if any(r.status == "FAIL" for r in rs) else 0)
