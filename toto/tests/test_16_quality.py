"""
tests/test_16_quality.py
────────────────────────
Quality gates and the spend guard.

  16.1  spend ledger: alerts once each at 50/80/100 %, new videos stop at the
        budget, /budget and /cost work from Telegram
  16.2  free key: text work goes to the free key; when it is busy the paid key
        is used and its cost recorded; images never use the free key
  16.3  song check: an unclear Lyria song is replaced (best kept); a retry pays
        for nothing again; if every try is unclear the render stops before a
        single picture is paid for
  16.4  channel voice: /voice + an old song saves a voice profile; new songs are
        asked for in that voice and scored against the reference audio
  16.5  frame check: an off-model first frame is redrawn once before Veo is paid
  16.6  editing: cuts move to the beat (never out of order), repeated shots
        start at different points of their clip
  16.7  signature close-up: made once, reused by the next video at no cost
  16.8  quality gate: a FAIL never reaches the review and the final is rebuilt
  16.9  /make starts a video past the daily cap; busy and budget still refuse
  16.10 FULL render (Lyria + Veo): review carries the QC report and the cost,
        and the ledger matches what was called
  16.11 /check live check: every service once, Veo refusal of the child character
        diagnosed with a Toto-only shot, runs in the background, respects the budget
  16.12 prepaid credits: /credits balance counted down, low alert once, no video
        starts without enough, Google's 402 stops everything with one clear alert,
        /check still runs at $0 and clears the stop once a top-up works
  16.13 Google's daily limit (429 per day): named with its limit, not retried
        uselessly, the render waits and resumes by itself after midnight Pacific
  16.14 hands-free: Google's real 429 (no quota name) becomes a daily wait after
        2 minutes; stops for limits, credits or a restart continue by themselves
        (3 a day), real faults do not; /credits ₹2000
  16.15 posting: 3 Shorts from different parts of the song, each at its own time;
        while the YouTube API project is not audited nothing is uploaded (it would
        be locked Private) and the upload pack comes to Telegram; a retry never
        uploads the video twice; a video needs at most one day of Veo
  16.16 Reels: each Short goes to Instagram and Facebook at its time, once; the
        signed link serves only that Short; retry after 30 min, ❌ after 3 tries
  16.17 Veo "high demand, try again later": the shot is sent again after a wait;
        if Google stays busy the video continues by itself later

Offline, spends nothing.
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from _harness import ok, bad, skip, timed  # noqa: E402
import test_13_providers as t13  # noqa: E402
import test_15_veo as t15  # noqa: E402

_TMP = Path(tempfile.mkdtemp(prefix="totomimi_q_"))
SENT: list = []
ALERTS: list = []


def test_strict_free_mode():
    import config
    from app import autopilot
    from pipeline import gemini, images, lyrics, runner

    db = _db("strict_free")
    saved = {
        "free_only": config.FREE_ONLY,
        "api_key": config.GEMINI_API_KEY,
        "free_key": config.GEMINI_FREE_API_KEY,
        "gemini_api_key": gemini.GEMINI_API_KEY,
        "gemini_free_key": gemini.GEMINI_FREE_API_KEY,
        "client": gemini.client,
        "free_client": gemini.free_client,
        "plan_json": gemini.plan_json,
        "fallback_image": images._generate_fallback_image,
        "claude_key": lyrics.ANTHROPIC_API_KEY,
        "claude": lyrics._claude,
        "song_mode": db.get_config("song_mode", ""),
        "video_mode": db.get_config("video_mode", ""),
        "lang": db.get_config("autopilot_lang", ""),
    }
    paid_calls = []
    try:
        config.FREE_ONLY = True
        config.GEMINI_API_KEY = gemini.GEMINI_API_KEY = "paid-test-key"
        config.GEMINI_FREE_API_KEY = gemini.GEMINI_FREE_API_KEY = None
        gemini.client = lambda: paid_calls.append("text") or None
        gemini.free_client = lambda: None
        db.set_config("song_mode", "lyria")
        db.set_config("video_mode", "veo")
        db.set_config("autopilot_lang", "")
        if [config.resolved_provider(k) for k in ("llm", "image", "video", "song")] != [
                "local", "free", "kenburns", "manual"]:
            return bad("16.18 strict free mode", "paid provider selection was not overridden")
        if runner.song_mode() != "manual" or runner.video_mode() != "kenburns":
            return bad("16.18 strict free mode", "database overrides enabled a paid provider")
        from app import spend
        if not spend.can_start_new()[0] or not spend.can_continue(1000)[0]:
            return bad("16.18 strict free mode", "a $0 render was blocked by the spend guard")
        try:
            gemini.json_reply("system", "prompt")
            return bad("16.18 strict free mode", "text unexpectedly bypassed missing free key")
        except gemini.GeminiError:
            pass
        for operation in (lambda: gemini.image("prompt", [], _TMP / "paid.jpg"),
                          lambda: gemini.song("prompt", _TMP / "paid.mp3"),
                          lambda: gemini.animate(_TMP / "frame.jpg", "prompt", 4,
                                                 _TMP / "paid.mp4")):
            try:
                operation()
                return bad("16.18 strict free mode", "a paid media call was not blocked")
            except gemini.GeminiError:
                pass
        if paid_calls:
            return bad("16.18 strict free mode", f"paid text client used: {paid_calls}")

        images._generate_fallback_image = lambda scene, dest, reference=None: (
            dest.parent.mkdir(parents=True, exist_ok=True), dest.write_bytes(b"free image"), dest)[-1]
        result = images.generate_all([{"id": 1}], _TMP / "strict_free_images")
        report = json.loads((_TMP / "strict_free_images" / "_free_generation.json").read_text(
            encoding="utf-8"))
        if not result[1].exists() or report.get("unverified_scenes") != [1]:
            return bad("16.18 strict free mode", "free fallback report did not mark output unverified")
        if autopilot.DEFAULTS["lang"] != "global_balanced" or \
                autopilot._selected_languages() != list(config.ALL_LANGUAGES):
            return bad("16.18 strict free mode", "autopilot does not cover every configured language")
        if lyrics._fallback_plan("colors", 1, "te").get("generation", {}).get("verified") is not False:
            return bad("16.18 strict free mode", "offline lyrics fallback was not marked unverified")
        config.GEMINI_FREE_API_KEY = gemini.GEMINI_FREE_API_KEY = "free-test-key"
        lyrics.ANTHROPIC_API_KEY = "paid-claude-key"
        claude_calls = []
        def paid_claude(*args, **kwargs):
            claude_calls.append(True)
            raise RuntimeError("paid Claude must stay disabled")
        lyrics._claude = paid_claude
        gemini.plan_json = lambda *a, **k: (_ for _ in ()).throw(
            gemini.GeminiError("free-tier quota exhausted"))
        plan = lyrics.generate("colors", 1, "te")
        if plan.get("generation", {}).get("verified") is not False or claude_calls:
            return bad("16.18 strict free mode", "free quota fell through to paid Claude")
        try:
            lyrics._fallback_plan("colors", 1, "ar")
            return bad("16.18 strict free mode", "unsupported offline locale silently used English lyrics")
        except RuntimeError as e:
            if "no offline lyrics template" not in str(e).lower():
                return bad("16.18 strict free mode", f"unsupported locale error unclear: {e}")
    finally:
        config.FREE_ONLY = saved["free_only"]
        config.GEMINI_API_KEY = saved["api_key"]
        config.GEMINI_FREE_API_KEY = saved["free_key"]
        gemini.GEMINI_API_KEY = saved["gemini_api_key"]
        gemini.GEMINI_FREE_API_KEY = saved["gemini_free_key"]
        gemini.client = saved["client"]
        gemini.free_client = saved["free_client"]
        gemini.plan_json = saved["plan_json"]
        images._generate_fallback_image = saved["fallback_image"]
        lyrics.ANTHROPIC_API_KEY = saved["claude_key"]
        lyrics._claude = saved["claude"]
        db.set_config("song_mode", saved["song_mode"])
        db.set_config("video_mode", saved["video_mode"])
        db.set_config("autopilot_lang", saved["lang"])
    return ok("16.18 strict free mode",
              "paid routes blocked, $0 spend allowed, fallbacks marked, all languages selected")


def test_auto_approval_qc_gate():
    db = _db("auto_approval_gate")
    from app import autopilot, run_job, telegram_bot
    from pipeline import runner

    saved = (runner.render, telegram_bot.send_review, telegram_bot.send_preview_video,
             db.get_config("autopilot_auto_approve", ""))
    sent = []
    runner.render = lambda video_id, progress: {"quality": "WARN"}
    telegram_bot.send_review = lambda video_id: sent.append(("review", video_id))
    telegram_bot.send_preview_video = lambda video_id, text: sent.append(("preview", video_id))
    autopilot.set_setting("auto_approve", "1")
    try:
        db.create_song("warning-video", "qc gate", "QC gate", ["te"])
        warning_video = db.list_videos()[0]
        db.set_stage(warning_video["id"], "awaiting_approval")
        run_job.main(db.create_job("render", warning_video["id"]))
        if db.get_video(warning_video["id"])["stage"] != "awaiting_approval" or \
                ("review", warning_video["id"]) not in sent:
            return bad("16.19 auto-approval QC gate", "WARN render was auto-approved or not reviewed")

        runner.render = lambda video_id, progress: {"quality": "PASS"}
        db.create_song("passing-video", "qc gate pass", "QC gate pass", ["te"])
        passing_video = next(v for v in db.list_videos() if v["slug"] == "passing-video")
        db.set_stage(passing_video["id"], "awaiting_approval")
        run_job.main(db.create_job("render", passing_video["id"]))
        if db.get_video(passing_video["id"])["stage"] != "approved" or \
                ("preview", passing_video["id"]) not in sent:
            return bad("16.19 auto-approval QC gate", "PASS render was not auto-approved")
    finally:
        runner.render, telegram_bot.send_review, telegram_bot.send_preview_video = saved[:3]
        db.set_config("autopilot_auto_approve", saved[3])
    return ok("16.19 auto-approval QC gate", "WARN requires review; only PASS can auto-approve")


class State:
    song_scores: list = []          # clarity per song check, in order
    voice_scores: list = []
    frame_scores: list = []         # per frame check, in order
    lyria_calls = 0
    image_calls = 0
    score_parts = []                # how many audio parts each song check sent


def _install(refuse_words=()):
    models, veo = t15._install(refuse_words)
    base = models.generate_content

    def generate_content(model, contents, config=None):
        prompt = contents[-1] if isinstance(contents, list) else contents
        text = prompt if isinstance(prompt, str) else ""
        if str(model).startswith("lyria"):
            State.lyria_calls += 1
        mods = getattr(config, "response_modalities", None) if config else None
        if mods and "IMAGE" in mods:
            State.image_calls += 1
        if "Listen to the whole new song" in text:
            State.score_parts.append(len(contents) - 1)
            clarity = State.song_scores.pop(0) if State.song_scores else 9
            voice = State.voice_scores.pop(0) if State.voice_scores else (8 if len(contents) > 2 else None)
            heard = t15.LYRICS if clarity >= 7 else "la la la"
            return t13._resp(t13._part(text=json.dumps(
                {"heard": heard, "clarity": clarity, "voice_match": voice,
                 "problems": [] if clarity >= 7 else ["words are slurred"]})))
        if "must sound like the SAME singers" in text:
            return t13._resp(t13._part(text=json.dumps(
                {"singers": "a girl and a boy, about 6, unison and call-and-response",
                 "vocal_prompt": "TEST-VOICE: bright child voices, belted chorus",
                 "arrangement": "dhol, marimba, claps", "tempo_bpm": 106, "mood": "happy"})))
        if 'Reply with {"ok": true' in text:
            return t13._resp(t13._part(text='{"ok": true, "word": "Toto"}'))
        if "How many seconds long is this sound" in text:
            return t13._resp(t13._part(text='{"seconds": 5}'))
        if "official character sheet" in text:
            score = State.frame_scores.pop(0) if State.frame_scores else 9
            return t13._resp(t13._part(text=json.dumps(
                {"score": score, "problems": [] if score >= 7 else ["Mimi's hood is blue"]})))
        return base(model, contents, config)

    models.generate_content = generate_content
    State.song_scores, State.voice_scores, State.frame_scores = [], [], []
    State.lyria_calls = State.image_calls = 0
    State.score_parts = []
    return models, veo


def _db(name):
    from app import db
    import config
    config.FREE_ONLY = False
    db.DB_PATH = _TMP / f"{name}.db"
    db.init(db.DB_PATH)
    return db


def _telegram():
    from app import notify, telegram_bot
    notify.telegram_config = lambda: ("token", "555")
    notify.telegram = lambda text: ALERTS.append(text) or True

    def fake_api(method, files=None, timeout=60, **payload):
        SENT.append((method, payload))
        if method == "getFile":
            return {"file_path": "music/old_song.mp3"}
        return {"message_id": 5000 + len(SENT)}
    telegram_bot._api = fake_api
    return telegram_bot


def _msg(text="", reply_to=None, **extra):
    m = {"message_id": 90, "chat": {"id": 555}, "text": text}
    if reply_to:
        m["reply_to_message"] = {"message_id": reply_to}
    m.update(extra)
    return {"update_id": 1, "message": m}


def _texts(since=0):
    return [p.get("text", "") + p.get("caption", "") for m, p in SENT[since:]]


# ── 16.1 ────────────────────────────────────────────────────────────────────

def test_spend():
    db = _db("spend")
    tg = _telegram()
    from app import spend
    problems = []
    ALERTS.clear()
    spend.set_budget(10)
    for _ in range(6):                       # 6 x $1 = 60 %
        spend.record("image", 1, 1.0, video_id=1)
    if [a for a in ALERTS if "50%" in a] == [] or any("80%" in a for a in ALERTS):
        problems.append(f"50% alert wrong: {ALERTS}")
    for _ in range(5):                       # 110 %
        spend.record("veo", 8, 1.0, video_id=2)
    pcts = [p for p in (50, 80, 100) if sum(f"{p}%" in a for a in ALERTS) != 1]
    if pcts:
        problems.append(f"alerts not exactly once at {pcts}: {ALERTS}")
    if spend.can_start_new()[0] or spend.can_continue(0.5)[0]:
        problems.append("spending allowed past the budget")
    if spend.month_total() != 11.0 or spend.video_total(2) != 5.0:
        problems.append(f"totals {spend.month_total()} / {spend.video_total(2)}")
    n = len(SENT)
    tg.handle_update(_msg("/budget 50"))
    if spend.budget() != 50 or not spend.can_start_new()[0]:
        problems.append("/budget did not raise the budget")
    tg.handle_update(_msg("/cost"))
    report = " ".join(_texts(n))
    if "$11.00 of $50" not in report or "Veo seconds" not in report or "aistudio" not in report:
        problems.append(f"/cost report: {report[:300]!r}")
    tg.handle_update(_msg("/budget lots"))
    if "Example: /budget 60" not in " ".join(_texts(n)):
        problems.append("bad /budget value not explained")
    if problems:
        return bad("16.1 spend ledger and budget", "; ".join(problems))
    return ok("16.1 spend ledger and budget", "alerts 50/80/100 once each, hard stop, /budget, /cost")


# ── 16.2 ────────────────────────────────────────────────────────────────────

def test_free_key():
    _db("freekey")
    from app import spend
    from google.genai import errors
    from pipeline import gemini
    models, _ = _install()
    usage = SimpleNamespace(prompt_token_count=200_000, candidates_token_count=100_000,
                            thoughts_token_count=0)
    paid_calls, free_calls = [], []

    def paid_gc(model, contents, config=None):
        paid_calls.append(model)
        r = models.generate_content(model, contents, config)
        r.usage_metadata = usage
        return r

    busy = {"on": False}

    def free_gc(model, contents, config=None):
        free_calls.append(model)
        if busy["on"]:
            raise errors.APIError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})
        return t13._resp(t13._part(text='{"ok": true}'))

    saved = (gemini._CLIENT, gemini._FREE_CLIENT, gemini.GEMINI_FREE_API_KEY, gemini.on_spend)
    gemini._CLIENT = SimpleNamespace(models=SimpleNamespace(generate_content=paid_gc))
    gemini._FREE_CLIENT = SimpleNamespace(models=SimpleNamespace(generate_content=free_gc))
    gemini.GEMINI_FREE_API_KEY = "free-key"
    gemini.on_spend = lambda kind, units, usd, note="": spend.record(kind, units, usd, 7, note)
    problems = []
    try:
        gemini.json_reply("sys", "hello", what="t1")
        if free_calls != [gemini.GEMINI_TEXT_MODEL] or paid_calls or spend.video_total(7):
            problems.append(f"free key not used first ({free_calls}, {paid_calls})")
        busy["on"] = True
        gemini.json_reply("sys", "hello", what="t2")
        if not paid_calls:
            problems.append("busy free key did not fall back to the paid key")
        cost = spend.video_total(7)
        if abs(cost - (0.2 * 0.75 + 0.1 * 3.75)) > 0.01:
            problems.append(f"paid text cost recorded {cost}")
        gemini.image("a frame", [], _TMP / "free_img.jpg")
        if any("image" in str(m) for m in free_calls):
            problems.append("an image went to the free key")
    finally:
        gemini._CLIENT, gemini._FREE_CLIENT, gemini.GEMINI_FREE_API_KEY, gemini.on_spend = saved
    if problems:
        return bad("16.2 free key for text", "; ".join(problems))
    return ok("16.2 free key for text", "free first, paid when busy (cost recorded), images always paid")


# ── 16.3 ────────────────────────────────────────────────────────────────────

def _plan():
    return {"title": "Clap Song", "lyrics": t15.LYRICS, "suno_style": "kids pop", "scenes": []}


def test_song_check():
    _install()
    from pipeline import songqc
    problems = []
    job = _TMP / "songjob"
    shutil.rmtree(job, ignore_errors=True)
    job.mkdir(parents=True)
    State.song_scores = [4, 8]
    song, rep = songqc.make_song(_plan(), job, "te", lambda *a: None)
    if rep.get("chosen") != 2 or State.lyria_calls != 2 or not song.exists():
        problems.append(f"unclear first song not replaced: chosen {rep.get('chosen')}, "
                        f"{State.lyria_calls} songs")
    song.unlink()
    State.song_scores = []
    songqc.make_song(_plan(), job, "te", lambda *a: None)
    if State.lyria_calls != 2:
        problems.append(f"retry paid for {State.lyria_calls - 2} more songs")

    # every try unclear -> stop before any picture
    _db("songfail")
    from app import db
    import config
    from pipeline import runner
    db.create_song("unclear-song", "unclear song", "Unclear", ["te"])
    vid = db.list_videos()[0]["id"]
    vjob = runner.job_dir_for(db.get_video(vid))
    shutil.rmtree(vjob, ignore_errors=True)
    saved = (config.SONG_PROVIDER, config.VIDEO_PROVIDER, dict(t13.PLAN))
    config.SONG_PROVIDER, config.VIDEO_PROVIDER = "lyria", "veo"
    t13.PLAN["lyrics"] = t15.LYRICS
    State.song_scores = [3, 4, 2]
    images_before, lyria_before = State.image_calls, State.lyria_calls
    try:
        runner.render(vid, lambda *a: None)
        problems.append("render went on with an unclear song")
    except songqc.SongNotClear as e:
        if "Nothing else was paid for" not in str(e) or "/songs suno" not in str(e):
            problems.append(f"message: {e}")
    finally:
        config.SONG_PROVIDER, config.VIDEO_PROVIDER = saved[0], saved[1]
        t13.PLAN.clear()
        t13.PLAN.update(saved[2])
    if State.image_calls != images_before:
        problems.append("pictures were paid for after the song failed")
    if State.lyria_calls - lyria_before != 3:
        problems.append(f"{State.lyria_calls - lyria_before} songs tried, expected 3")
    if (vjob / "song.mp3").exists() or list(vjob.glob("song_try*.mp3")) or not list(vjob.glob("song_rejected_*")):
        problems.append("failed tries not moved aside (a retry must make new ones)")
    shutil.rmtree(vjob, ignore_errors=True)
    if problems:
        return bad("16.3 song check", "; ".join(problems))
    return ok("16.3 song check", "unclear song replaced, retry free, 3 unclear tries stop before pictures")


# ── 16.4 ────────────────────────────────────────────────────────────────────

def test_voice():
    _install()
    _db("voice")
    tg = _telegram()
    from pipeline import songqc
    problems = []
    ref = _TMP / "old_song.mp3"
    t13._song_mp3(ref, seconds=20)
    tg._download = lambda path: ref.read_bytes()
    n = len(SENT)
    tg.handle_update(_msg("/voice"))
    prompt_id = 5000 + len(SENT)
    tg.handle_update(_msg("", reply_to=prompt_id,
                          audio={"file_id": "f1", "file_size": ref.stat().st_size, "file_name": "old.mp3"}))
    texts = " ".join(_texts(n))
    if not songqc.VOICE_REF.exists() or not (songqc.profile() or {}).get("vocal_prompt"):
        problems.append("reference or profile not saved")
    if "Channel voice saved" not in texts or "TEST-VOICE" not in texts:
        problems.append(f"reply: {texts[-300:]!r}")
    if "TEST-VOICE" not in songqc.lyria_prompt(_plan(), "te"):
        problems.append("new songs are not asked for in the saved voice")
    job = _TMP / "voicejob"
    shutil.rmtree(job, ignore_errors=True)
    job.mkdir(parents=True)
    songqc.make_song(_plan(), job, "te", lambda *a: None)
    if not State.score_parts or State.score_parts[-1] != 2:
        problems.append(f"song check did not hear the reference ({State.score_parts})")
    # an audio file that is NOT a reply to /voice (and long after it) is still a song upload
    from app import db
    db.set_config("tg_voice_wait", "2000-01-01T00:00:00+00:00")
    if tg._wants_voice(_msg("", audio={"file_id": "x"})["message"]):
        problems.append("a later audio file was taken as the voice")
    if problems:
        return bad("16.4 channel voice", "; ".join(problems))
    return ok("16.4 channel voice", "/voice saves the profile; songs asked in it and scored against it")


# ── 16.5 ────────────────────────────────────────────────────────────────────

def test_frame_check():
    _install()
    from pipeline import shots
    problems = []
    out = _TMP / "frames"
    shutil.rmtree(out, ignore_errors=True)
    shot_list = [{"id": 1, "action": "Toto and Mimi clap in a garden", "camera": "medium"},
                 {"id": 2, "action": "Ammamma claps with them", "camera": "wide"}]
    State.frame_scores = [4, 9, 3, 2]          # shot 1: bad then good; shot 2: bad, still bad
    clips, frames, rep = shots.make_shots(shot_list, {1: 4, 2: 4}, out)
    if rep["frames_redrawn"] != 2 or rep["images"] != 4:
        problems.append(f"redraws {rep['frames_redrawn']}, images {rep['images']}")
    if rep["frames_off"] != [2]:
        problems.append(f"off-model list {rep['frames_off']}")
    qc = json.loads((out / "frame_qc.json").read_text())
    if qc["1"]["score"] != 9 or qc["2"]["score"] != 3:
        problems.append(f"kept the wrong frame: {qc}")
    if "SILVER-WHITE" not in shots._frame_prompt("Ammamma claps", "wide") or \
            "SILVER" in shots._frame_prompt("Toto claps", "wide"):
        problems.append("Ammamma not cast only when needed")
    if problems:
        return bad("16.5 frame check", "; ".join(problems))
    return ok("16.5 frame check", "off-model frame redrawn once, better one kept, still-bad flagged")


# ── 16.6 ────────────────────────────────────────────────────────────────────

def test_editing():
    from pipeline import shots
    problems = []
    timed = [{"i": 1, "start": 1.9, "end": 3.0}, {"i": 2, "start": 2.6, "end": 4.0},
             {"i": 3, "start": 2.65, "end": 5.0}, {"i": 4, "start": 6.1, "end": 7.0}]
    cut = shots.snap(timed, [1.0, 2.0, 3.0, 4.0, 5.0, 6.0, 7.0])
    got = [c["cut"] for c in cut]
    if got[0] != 2.0 or got[1] != 2.6 or got[2] < got[1] + 0.3 or got[3] != 6.0:
        problems.append(f"cuts {got}")
    if [c["start"] for c in cut] != [1.9, 2.6, 2.65, 6.1]:
        problems.append("sung times were changed")
    slots = [{"scene_id": 5, "duration": 2.0}, {"scene_id": 6, "duration": 2.0},
             {"scene_id": 5, "duration": 2.0}, {"scene_id": 5, "duration": 2.0}]
    offs = [s["offset"] for s in shots.set_speeds(slots, {5: 6, 6: 4}) if s["scene_id"] == 5]
    if offs[0] != 0 or len(set(offs)) != 3:
        problems.append(f"repeat offsets {offs}")
    if problems:
        return bad("16.6 beat cuts and varied repeats", "; ".join(problems))
    return ok("16.6 beat cuts and varied repeats", f"cuts {got}; repeats start at {offs}")


# ── 16.7 ────────────────────────────────────────────────────────────────────

def test_signature():
    _, veo = _install()
    from pipeline import shots
    spike = {"id": shots.SPIKE_ID, "action": shots.SPIKE_ACTION, "camera": "close-up"}
    a, b = _TMP / "sigA", _TMP / "sigB"
    shots.make_shots([spike, {"id": 1, "action": "Toto jumps", "camera": "wide"}], {0: 8, 1: 4}, a)
    calls = len(veo.calls)
    _, frames, rep = shots.make_shots([spike, {"id": 1, "action": "Mimi spins", "camera": "close"}],
                                      {0: 8, 1: 4}, b)
    problems = []
    if len(veo.calls) - calls != 1:
        problems.append(f"second video made {len(veo.calls) - calls} Veo calls, expected 1")
    if not rep["signature_reused"] or frames[shots.SPIKE_ID] != shots.SIGNATURE_FRAME:
        problems.append("signature not reused")
    if rep["veo_seconds"] != 4:
        problems.append(f"veo seconds {rep['veo_seconds']}")
    if problems:
        return bad("16.7 signature close-up", "; ".join(problems))
    return ok("16.7 signature close-up", "made once; next video reuses it free")


# ── 16.8 ────────────────────────────────────────────────────────────────────

def test_quality_gate():
    if not shutil.which("ffmpeg"):
        return skip("16.8 quality gate", "ffmpeg not installed")
    _install()
    _db("gate")
    import config
    from app import db
    from pipeline import qc, runner
    db.create_song("gate-song", "gate song", "Gate", ["te"])
    vid = db.list_videos()[0]["id"]
    job = runner.job_dir_for(db.get_video(vid))
    shutil.rmtree(job, ignore_errors=True)
    saved = (config.SONG_PROVIDER, config.VIDEO_PROVIDER, qc.check)
    config.SONG_PROVIDER, config.VIDEO_PROVIDER = "lyria", "kenburns"
    qc.check = lambda *a, **k: {"overall": "FAIL", "checks": [
        {"name": "length", "status": "FAIL", "detail": "12.0s for a 30.0s song (mismatch)"}]}
    problems = []
    try:
        orig = runner.plan
        runner.plan = lambda video_id, progress, scenes=11: orig(video_id, progress, scenes=4)
        runner.render(vid, lambda *a: None)
        problems.append("a FAIL reached the review")
    except RuntimeError as e:
        if "Quality check failed" not in str(e) or "mismatch" not in str(e):
            problems.append(f"message {e}")
    finally:
        runner.plan = orig
        config.SONG_PROVIDER, config.VIDEO_PROVIDER, qc.check = saved
    if (job / "final_v2.mp4").exists():
        problems.append("the failed final was kept (Retry would reuse it)")
    if db.get_video(vid)["stage"] == "awaiting_approval":
        problems.append("video marked for approval")
    shutil.rmtree(job, ignore_errors=True)
    if problems:
        return bad("16.8 quality gate", "; ".join(problems))
    return ok("16.8 quality gate", "FAIL stops before review and the final is rebuilt on Retry")


# ── 16.9 ────────────────────────────────────────────────────────────────────

def test_make_now():
    db = _db("make")
    db.set_config("video_mode", "veo")          # the budget scenario needs the $6 animation estimate
    tg = _telegram()
    from app import autopilot, jobs, spend
    import config
    config.GEMINI_API_KEY = None                 # topic bank, no network
    started = []

    def fake_start(kind, video_id, created_by):
        jid = db.create_job(kind, video_id, created_by=created_by)
        db.update_job(jid, status="running", pid=0)
        started.append((kind, video_id, created_by))
        return jid
    saved = (jobs.start, autopilot.jobs.start, jobs.busy)
    jobs.start = autopilot.jobs.start = fake_start
    problems = []
    try:
        autopilot.set_setting("max_per_day", "1")
        jid = db.create_job("render", None, created_by="autopilot")   # today's render is used up
        db.update_job(jid, status="completed")
        jobs.busy = autopilot.jobs.busy = lambda: None
        n = len(SENT)
        tg.handle_update(_msg("/make counting mangoes"))
        if not started or started[-1][2] != "telegram" or "Making #" not in " ".join(_texts(n)):
            problems.append(f"/make did not start past the daily cap ({started}, {_texts(n)})")
        jobs.busy = autopilot.jobs.busy = lambda: {"type": "render", "video_id": 9}
        k = len(started)
        tg.handle_update(_msg("/make"))
        if len(started) != k or "Busy" not in " ".join(_texts(n)):
            problems.append("/make started while busy")
        jobs.busy = autopilot.jobs.busy = lambda: None
        spend.set_budget(5)
        spend.record("veo", 60, 3.0)
        tg.handle_update(_msg("/make"))
        if len(started) != k or "⛔" not in " ".join(_texts(n)):
            problems.append("/make started past the budget")
        for v in db.list_videos():                  # nothing in flight, autopilot on, cap free
            db.set_stage(v["id"], "rejected")
        autopilot.set_setting("enabled", "1")
        autopilot.set_setting("max_per_day", "10")
        did = autopilot.tick()
        if did != "budget reached":
            problems.append(f"autopilot tick ignored the budget ({did!r})")
    finally:
        jobs.start, autopilot.jobs.start, jobs.busy = saved
        autopilot.jobs.busy = saved[2]
    if problems:
        return bad("16.9 /make", "; ".join(problems))
    return ok("16.9 /make", "starts now past the daily cap; busy and budget refuse")


# ── 16.10 ───────────────────────────────────────────────────────────────────

def test_full_render():
    if not shutil.which("ffmpeg"):
        return skip("16.10 full render with checks", "ffmpeg not installed")
    _, veo = _install()
    db = _db("full")
    tg = _telegram()
    import config
    from app import spend
    from pipeline import runner
    saved = (config.SONG_PROVIDER, config.VIDEO_PROVIDER, dict(t13.PLAN))
    config.SONG_PROVIDER, config.VIDEO_PROVIDER = "lyria", "veo"
    config.GEMINI_API_KEY = "test-key"
    t13.PLAN["lyrics"] = t15.LYRICS
    db.create_song("clap-full", "clap song", "Clap Song", ["te"])
    vid = db.list_videos()[0]["id"]
    job = runner.job_dir_for(db.get_video(vid))
    shutil.rmtree(job, ignore_errors=True)
    State.song_scores = [5, 9]                  # first song unclear
    problems = []
    try:
        runner.render(vid, lambda *a: None)
        p = runner._load(job)
        q = p.get("qc") or {}
        if q.get("overall") not in ("PASS", "WARN"):
            problems.append(f"qc {q}")
        names = {c["name"] for c in q.get("checks", [])}
        need = {"length", "sound", "loudness", "black frames", "frozen picture", "lyric sync", "song",
                "animation", "characters"}
        if not need <= names:
            problems.append(f"qc misses {need - names}")
        if p["song_qc"].get("chosen") != 2:
            problems.append("unclear song kept")
        expect = round(2 * config.SONG_PRICE + State.image_calls * config.IMAGE_PRICE
                       + sum(c.config.duration_seconds for c in veo.calls) * config.VEO_PRICE_PER_SEC, 2)
        if abs(spend.video_total(vid) - expect) > 0.02:
            problems.append(f"ledger ${spend.video_total(vid)} vs calls ${expect}")
        n = len(SENT)
        tg.send_review(vid)
        texts = " ".join(_texts(n))
        if "Quality check" not in texts or "This video $" not in texts or "lyric sync" not in texts:
            problems.append(f"review lacks the QC report: {texts[-400:]!r}")
    except Exception as e:
        import traceback
        traceback.print_exc()
        problems.append(f"{type(e).__name__}: {e}")
    finally:
        config.SONG_PROVIDER, config.VIDEO_PROVIDER = saved[0], saved[1]
        t13.PLAN.clear()
        t13.PLAN.update(saved[2])
        shutil.rmtree(job, ignore_errors=True)
    if problems:
        return bad("16.10 full render with checks", "; ".join(problems))
    return ok("16.10 full render with checks",
              f"song retried, {q['overall']} report in review, ledger ${spend.video_total(vid):.2f} matches")


# ── 16.11 ───────────────────────────────────────────────────────────────────

def test_live_check():
    """/check: every real service once; a Veo refusal of the Mimi shot is diagnosed."""
    if not shutil.which("ffmpeg"):
        return skip("16.11 live check", "ffmpeg not installed")
    _db("preflight")
    tg = _telegram()
    from app import preflight, spend
    from pipeline import upload
    yt = SimpleNamespace(channels=lambda: SimpleNamespace(list=lambda **k: SimpleNamespace(
        execute=lambda: {"items": [{"snippet": {"title": "Toto & Mimi"}}]})))
    saved = upload._youtube_client
    upload._youtube_client = lambda lang=None: yt
    preflight.WORK = _TMP / "preflight"
    problems = []
    try:
        _, veo = _install()
        lines = []
        r = preflight.run(say=lines.append)
        if r["overall"] != "PASS" or len(r["results"]) != 6:
            problems.append(f"all-good run: {r['overall']} {[(x['name'], x['status'], x['detail']) for x in r['results']]}")
        if abs(r["cost_usd"] - 0.27) > 0.02 or "Toto & Mimi" not in " ".join(lines):
            problems.append(f"cost {r['cost_usd']} / report {lines[-3:]}")
        _, veo = _install(refuse_words=("Mimi",))
        lines = []
        r = preflight.run(say=lines.append)
        v = next(x for x in r["results"] if x["name"] == "Veo animation")
        if v["status"] != "WARN" or "Toto-only shot WAS animated" not in v["detail"]:
            problems.append(f"Mimi refusal not diagnosed: {v}")
        _, veo = _install(refuse_words=("Toto",))
        r = preflight.run(say=lambda *_: None)
        if r["overall"] != "FAIL":
            problems.append("a refusal of every shot did not FAIL the check")
        # /check from Telegram runs in the background and refuses a second one meanwhile
        started = []
        orig_popen = preflight.subprocess.Popen
        preflight.subprocess.Popen = lambda *a, **k: started.append(a[0])
        try:
            n = len(SENT)
            tg.handle_update(_msg("/check"))
            tg.handle_update(_msg("/check"))
        finally:
            preflight.subprocess.Popen = orig_popen
        texts = " ".join(_texts(n))
        if len(started) != 1 or "about 3 minutes" not in texts or "already running" not in texts:
            problems.append(f"/check: {started} {texts[:200]!r}")
        spend.set_budget(1)
        spend.record("veo", 20, 1.0)
        r = preflight.run(say=lambda *_: None)
        if r["overall"] != "FAIL" or r["results"][0]["name"] != "budget":
            problems.append("live check ran past the budget")
    finally:
        upload._youtube_client = saved
    if problems:
        return bad("16.11 live check", "; ".join(problems))
    return ok("16.11 live check", "6 real-service checks, ~$0.27; Mimi refusal diagnosed; /check in background")


# ── 16.12 ───────────────────────────────────────────────────────────────────

def _depleted_402(models):
    """Every paid call answers like Google does at a $0 prepaid balance."""
    from google.genai import errors

    def refuse(*a, **k):
        raise errors.APIError(402, {"error": {"code": 402, "status": "PAYMENT_REQUIRED", "message":
                              "Your prepayment credits are depleted. Please go to AI Studio at "
                              "https://ai.studio/projects to manage your project and billing."}})
    models.generate_content = refuse
    models.generate_videos = refuse


def test_credits():
    """Prepaid credits: counted down, warned early, a 402 stops everything once, /check proves a top-up."""
    db = _db("credits")
    db.set_config("video_mode", "veo")          # $3.50 left is below the next $6 video estimate
    tg = _telegram()
    from app import preflight, run_job, spend
    from pipeline import gemini, runner, upload
    problems = []
    ALERTS.clear()
    if "Prepaid credits: not entered" not in spend.report_text() or not spend.can_start_new()[0]:
        problems.append("unknown balance must not block, and /cost must ask for /credits")
    n = len(SENT)
    tg.handle_update(_msg("/credits 10"))
    if spend.credits_left() != 10 or "Prepaid credits set to $10" not in " ".join(_texts(n)):
        problems.append(f"/credits 10 → {spend.credits_left()} {_texts(n)}")
    spend.record("veo", 60, 3.0, video_id=1)
    spend.record("image", 50, 3.5, video_id=1)        # $3.50 left, a video needs about $6
    spend.record("image", 1, 0.07, video_id=1)
    low = [a for a in ALERTS if "credits low" in a]
    if len(low) != 1 or "$3.50" not in low[0]:
        problems.append(f"low-credit alert not exactly once: {ALERTS}")
    ok1, why = spend.can_start_new()
    spend.can_start_new()
    paused = [a for a in ALERTS if "New videos paused" in a]
    if ok1 or "$3.43 left" not in why or len(paused) != 1:
        problems.append(f"start with too few credits: {ok1} {why!r} alerts {len(paused)}")
    if not spend.can_continue(0.5)[0] or spend.can_continue(4.0)[0] or \
            "Then Retry" not in spend.can_continue(4.0)[1]:
        problems.append("a render step was not checked against the credits left")

    # Google's 402: a clear message, and a failed job marks the credits used up (alert once)
    models, _ = _install()
    _depleted_402(models)
    try:
        gemini.image("a frame", [], _TMP / "c402.jpg")
        problems.append("402 did not raise")
    except gemini.GeminiError as e:
        if e.code != 402 or "Buy credits" not in str(e) or "/credits" not in str(e):
            problems.append(f"402 message: {e}")
    sid = db.create_song("credits", "credits test", "", ["te"])
    vid = db.list_videos()[0]["id"]
    saved_render = runner.render

    def render_402(video_id, progress):
        gemini.image("a frame", [], _TMP / "c402.jpg")
    runner.render = render_402
    try:
        for _ in range(2):
            run_job.main(db.create_job("render", vid))
    finally:
        runner.render = saved_render
    used_up = [a for a in ALERTS if "prepaid credits are used up" in a]
    if len(used_up) != 1 or spend.credits_left() != 0.0:
        problems.append(f"402 in a job: alerts {len(used_up)}, left {spend.credits_left()}")
    ok2, why = spend.can_start_new()
    if ok2 or "used up" not in why or spend.can_continue(0.1)[0]:
        problems.append(f"used-up credits did not stop new work: {why!r}")

    # /check still runs while used up (it proves a top-up), names the cause, then clears it
    yt = SimpleNamespace(channels=lambda: SimpleNamespace(list=lambda **k: SimpleNamespace(
        execute=lambda: {"items": [{"snippet": {"title": "Toto & Mimi"}}]})))
    saved_yt = upload._youtube_client
    upload._youtube_client = lambda lang=None: yt
    preflight.WORK = _TMP / "preflight_credits"
    try:
        if shutil.which("ffmpeg"):
            lines = []
            r = preflight.run(say=lines.append)
            text = " ".join(lines)
            if r["overall"] != "FAIL" or "Cause: Gemini prepaid credits are used up" not in text or \
                    r["results"][0]["name"] == "budget":
                problems.append(f"/check at $0: {r['overall']} {text[-300:]!r}")
            _install()                                # topped up: Google answers again
            lines = []
            r = preflight.run(say=lines.append)
            if r["overall"] != "PASS" or "accepts paid calls again" not in " ".join(lines) or \
                    spend.credits_left() is not None or not spend.can_start_new()[0]:
                problems.append(f"/check after top-up: {r['overall']} {lines[-3:]} {spend.credits_left()}")
        else:
            spend.clear_depleted()
    finally:
        upload._youtube_client = saved_yt
    n = len(SENT)
    tg.handle_update(_msg("/credits 12"))
    tg.handle_update(_msg("/credits lots"))
    if spend.credits_left() != 12 or "Example: /credits 10" not in " ".join(_texts(n)):
        problems.append(f"/credits 12 then a bad value: {spend.credits_left()} {_texts(n)}")
    if problems:
        return bad("16.12 prepaid credits", "; ".join(problems))
    return ok("16.12 prepaid credits", "counted down, low alert once, 402 stops all once, /check clears it")


# ── 16.13 ───────────────────────────────────────────────────────────────────

def _quota_429(per: str, delay: str = ""):
    """A 429 shaped like Google's: QuotaFailure (which limit) + RetryInfo (how long)."""
    from google.genai import errors
    details = [{"@type": "type.googleapis.com/google.rpc.QuotaFailure", "violations": [{
        "quotaMetric": f"generativelanguage.googleapis.com/predict_long_running_requests_per_model_per_{per}",
        "quotaId": f"PredictLongRunningRequestsPer{per.capitalize()}PerProjectPerModel",
        "quotaDimensions": {"location": "global", "model": "veo-3.1-lite"}, "quotaValue": "10"}]}]
    if delay:
        details.append({"@type": "type.googleapis.com/google.rpc.RetryInfo", "retryDelay": delay})
    return errors.APIError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "details": details,
                                           "message": "You exceeded your current quota, please check your "
                                                      "plan and billing details."}})


def test_daily_limit():
    """Google's per-day limit: named clearly, no useless retries, the render waits and resumes itself."""
    import datetime as dt
    import time
    db = _db("daily")
    tg = _telegram()
    from app import autopilot, jobs, preflight, run_job
    from pipeline import gemini, runner, upload
    problems = []
    utc = dt.timezone.utc
    r1 = gemini.next_reset(dt.datetime(2026, 10, 4, 12, 57, tzinfo=utc))     # 18:27 IST, PDT
    r2 = gemini.next_reset(dt.datetime(2026, 12, 1, 10, 0, tzinfo=utc))      # PST
    if r1 != dt.datetime(2026, 10, 5, 7, 0, tzinfo=utc) or gemini.ist_text(r1) != "Mon 05 Oct 12:30 PM IST" \
            or r2 != dt.datetime(2026, 12, 2, 8, 0, tzinfo=utc):
        problems.append(f"reset time {r1} / {gemini.ist_text(r1)} / {r2}")

    models, veo = _install()
    real = models.generate_videos
    calls = {"n": 0}

    def daily(*a, **k):
        calls["n"] += 1
        raise _quota_429("day", "41s")
    models.generate_videos = daily
    frame = _TMP / "dl_frame.jpg"
    from PIL import Image
    Image.new("RGB", (64, 36), "white").save(frame)
    t0 = time.time()
    try:
        gemini.animate(frame, "Toto waves", 4, _TMP / "dl.mp4")
        problems.append("daily 429 did not raise")
    except gemini.DailyLimit as e:
        if calls["n"] != 1 or time.time() - t0 > 2 or "DAILY limit" not in str(e) or \
                "10 a day" not in str(e) or e.resume_at is None or "{'error'" in str(e):
            problems.append(f"daily 429: {calls['n']} calls, {time.time() - t0:.1f}s, {e}")

    def per_minute(*a, **k):                  # busy once, then fine: waits Google's 1 s, not 8
        calls["n"] += 1
        if calls["n"] == 1:
            raise _quota_429("minute", "1s")
        return real(*a, **k)
    calls["n"] = 0
    models.generate_videos = per_minute
    slept, nap = [], gemini.time.sleep          # the test harness makes sleep a no-op
    gemini.time.sleep = slept.append
    try:
        gemini.animate(frame, "Toto waves", 4, _TMP / "pm.mp4")
        if calls["n"] != 2 or not slept or slept[0] != 1.0:
            problems.append(f"per-minute 429: {calls['n']} calls, waits {slept[:3]}")
    except Exception as e:
        problems.append(f"per-minute 429 not retried: {e}")
    finally:
        gemini.time.sleep = nap

    # a render that hits the daily limit waits, says so, and resumes by itself after the reset
    sid = db.create_song("daily", "daily test", "", ["te"])
    vid = db.list_videos()[0]["id"]
    until = dt.datetime.now(utc) + dt.timedelta(hours=10)

    def render_daily(video_id, progress):
        e = gemini.DailyLimit("Veo shot failed (429): Google's DAILY limit for this model is used up "
                              "(PredictLongRunningRequestsPerDayPerProjectPerModel, 10 a day).")
        e.resume_at = until
        raise e
    saved = (runner.render, jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy)
    started = []
    runner.render = render_daily
    jobs.start = autopilot.jobs.start = lambda kind, v, by: started.append((kind, v)) or 0
    jobs.busy = autopilot.jobs.busy = lambda: None
    try:
        n = len(SENT)
        run_job.main(db.create_job("render", vid))
        texts = " ".join(_texts(n))
        if f"⏳ #{vid} paused" not in texts or "automatically at" not in texts or "failed for" in texts:
            problems.append(f"daily-limit message: {texts[:300]!r}")
        autopilot.set_setting("enabled", "1")
        before = autopilot.tick(until - dt.timedelta(minutes=5))
        status = autopilot.status_text()
        after = autopilot.tick(until + dt.timedelta(minutes=1))
        if before != "waiting for Google's daily limit" or after != f"render {vid}" or \
                started != [("render", vid)] or autopilot.quota_wait() is not None:
            problems.append(f"resume: before={before!r} after={after!r} started={started}")
        if "⏳ Google's daily limit used up" not in status or f"#{vid} continues by itself" not in status \
                or "/retry" in status:
            problems.append(f"/status while waiting: {status[-300:]!r}")
    finally:
        runner.render, jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy = saved

    # /check: a daily limit is a wait, not a fault, and holds new renders until the reset
    if shutil.which("ffmpeg"):
        yt = SimpleNamespace(channels=lambda: SimpleNamespace(list=lambda **k: SimpleNamespace(
            execute=lambda: {"items": [{"snippet": {"title": "Toto & Mimi"}}]})))
        saved_yt = upload._youtube_client
        upload._youtube_client = lambda lang=None: yt
        preflight.WORK = _TMP / "preflight_daily"
        try:
            models, _ = _install()
            models.generate_videos = daily
            lines = []
            r = preflight.run(say=lines.append)
            text = " ".join(lines)
            if r["overall"] != "WAIT" or "⏳ Veo animation" not in text or "Nothing to fix" not in text \
                    or autopilot.quota_wait() is None:
                problems.append(f"/check at the daily limit: {r['overall']} {text[-400:]!r}")
            calls["n"] = 0                       # a second /check does not spend a Veo request
            lines = []
            r = preflight.run(say=lines.append)
            if calls["n"] or r["overall"] != "WAIT" or "not tried" not in " ".join(lines):
                problems.append(f"/check during the wait called Veo {calls['n']}x: {lines[-3:]}")
        finally:
            upload._youtube_client = saved_yt
    if problems:
        return bad("16.13 Google daily limit", "; ".join(problems))
    return ok("16.13 Google daily limit", "named with its limit, no useless retries, render waits and "
              "resumes after midnight Pacific, /check shows ⏳")


# ── 16.14 ───────────────────────────────────────────────────────────────────

def test_hands_free():
    """The real 429 (only a Help link, no quota name), automatic continues, rupee credits."""
    import datetime as dt
    db = _db("handsfree")
    tg = _telegram()
    from google.genai import errors
    from app import autopilot, jobs, run_job, spend
    from pipeline import gemini, runner
    problems = []
    ALERTS.clear()

    # exactly what Google sent at 00:03: 429 with a Help link and nothing else
    real_429 = errors.APIError(429, {"error": {"code": 429, "status": "RESOURCE_EXHAUSTED", "message":
        "You exceeded your current quota, please check your plan and billing details. For more "
        "information on this error, head to: https://ai.google.dev/gemini-api/docs/rate-limits.",
        "details": [{"@type": "type.googleapis.com/google.rpc.Help", "links": [{
            "description": "Learn more about Gemini API quotas",
            "url": "https://ai.google.dev/gemini-api/docs/rate-limits"}]}]}})
    models, _ = _install()
    calls = {"n": 0}

    def always(*a, **k):
        calls["n"] += 1
        raise real_429
    models.generate_videos = always
    frame = _TMP / "hf_frame.jpg"
    from PIL import Image
    Image.new("RGB", (64, 36), "white").save(frame)
    slept, nap = [], gemini.time.sleep
    gemini.time.sleep = slept.append
    try:
        gemini.animate(frame, "Toto waves", 4, _TMP / "hf.mp4")
        problems.append("the real 429 did not raise")
    except gemini.DailyLimit as e:
        if calls["n"] != 4 or slept != [20, 45, 60] or "not a per-minute limit" not in str(e) \
                or e.resume_at is None or "{'error'" in str(e):
            problems.append(f"real 429: {calls['n']} calls, waits {slept}, {e}")
    except Exception as e:
        problems.append(f"real 429 raised {type(e).__name__}: {e}")
    finally:
        gemini.time.sleep = nap

    # the daily message says how many Veo shots Google allowed (from the ledger)
    db.create_song("hf", "hands free", "", ["te"])
    vid = db.list_videos()[0]["id"]
    for _ in range(3):
        spend.record("veo", 8, 0.4, vid)
    saved = (runner.render, jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy)

    def render_daily(video_id, progress):
        raise gemini._daily("Veo shot", "Google still refused after 125 s of waiting", None)
    runner.render = render_daily
    started = []
    jobs.start = autopilot.jobs.start = lambda kind, v, by: started.append(v) or 0
    jobs.busy = autopilot.jobs.busy = lambda: None
    try:
        n = len(SENT)
        run_job.main(db.create_job("render", vid))
        if "Google allowed 3 Veo shots since its last reset" not in " ".join(_texts(n)):
            problems.append(f"daily message without the shot count: {_texts(n)}")
        db.set_config("quota_wait", "")

        # stops that are not faults continue by themselves, once per failure, a few times a day
        autopilot.set_setting("enabled", "1")
        now = dt.datetime.now(autopilot.IST)

        def fail(error):
            jid = db.create_job("render", vid, created_by="autopilot")
            db.update_job(jid, status="failed", message=error)
            db.set_stage(vid, "failed", error=error)
        fail("GeminiError: Veo shot failed (402): RESOURCE_EXHAUSTED: Your prepayment credits are depleted.")
        db.set_config("credits_depleted_at", db.now())
        if autopilot.tick(now) == f"render {vid}":
            problems.append("retried a 402 while the credits are still used up")
        db.set_config("credits_depleted_at", "")
        ALERTS.clear()
        if autopilot.tick(now) != f"render {vid}" or not any("by itself" in a for a in ALERTS):
            problems.append(f"402 after a top-up not continued: {ALERTS}")
        db.set_stage(vid, "failed", error=db.get_video(vid)["error"])     # same failure again
        if autopilot.tick(now) == f"render {vid}":
            problems.append("the same failure was retried twice")
        for i in range(3):
            fail("The render process stopped unexpectedly (crash or server restart).")
            r = autopilot.tick(now)
            if (r == f"render {vid}") != (i < 2):          # 1 retry above + 2 here = 3 a day
                problems.append(f"restart #{i + 1}: {r}")
        fail("RuntimeError: Quality check failed: song too short")
        tomorrow = now + dt.timedelta(days=1)
        if autopilot.tick(tomorrow) == f"render {vid}":
            problems.append("a real fault was retried by itself")
    finally:
        runner.render, jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy = saved

    n = len(SENT)
    tg.handle_update(_msg("/credits ₹2000"))
    if abs((spend.credits_left() or 0) - 2000 / 96) > 0.6 or "₹" not in " ".join(_texts(n)):
        problems.append(f"/credits ₹2000 → {spend.credits_left()} {_texts(n)}")
    if problems:
        return bad("16.14 hands-free recovery", "; ".join(problems))
    return ok("16.14 hands-free recovery", "real 429 → daily wait after 2 min, Veo count in the message, "
              "limits/credits/restarts continue by themselves (3 a day), faults do not, /credits ₹")


# ── 16.15 ───────────────────────────────────────────────────────────────────

def test_posting():
    """3 different Shorts on their own times; no locked Private uploads; one video a day of Veo."""
    import datetime as dt
    import config
    db = _db("posting")
    _telegram()
    from app import autopilot, run_job, telegram_bot
    from pipeline import runner, shots, upload
    problems = []
    IST = autopilot.IST

    # Shorts are cut from different parts of the song, the chorus first
    sections = {1: "verse", 2: "chorus", 3: "verse 2", 4: "chorus", 5: "bridge"}
    slots = [{"start": 30.0 * (i - 1), "end": 30.0 * i, "line": i, "scene_id": i} for i in range(1, 6)]
    wins = runner.short_windows(slots, 150.0, [slots[1]], sections)
    starts = [w["start"] for w in wins]
    if len(wins) != 3 or wins[0]["label"] != "Chorus" or wins[0]["start"] != 29.0 or \
            any(abs(a - b) < 30 for i, a in enumerate(starts) for b in starts[i + 1:]) or \
            len({w["label"] for w in wins}) != 3:
        problems.append(f"short windows {wins}")
    titles = {runner.short_title("Colours Song | Telugu", w["label"]) for w in wins}
    if len(titles) != 3 or any(len(t) > 100 or "#shorts" not in t or "|" in t for t in titles):
        problems.append(f"short titles {titles}")

    # their times: SHORT_TIMES, from the day after the video, never two at once
    mon = dt.datetime(2026, 10, 5, 20, 0, tzinfo=IST)
    first = autopilot.short_slots(mon, 3)
    want = [dt.datetime(2026, 10, 6, 17, 30, tzinfo=IST), dt.datetime(2026, 10, 7, 7, 30, tzinfo=IST),
            dt.datetime(2026, 10, 7, 17, 30, tzinfo=IST)]
    if first != want:
        problems.append(f"Monday video's Shorts at {first}")
    db.create_song("taken", "an earlier video", "", ["te"])
    other = db.list_videos()[0]["id"]
    with db.connect() as c:
        for i, t in enumerate(first, 1):
            c.execute("INSERT INTO shorts (video_id, idx, path, publish_at) VALUES (?, ?, '', ?)",
                      (other, i, t.isoformat()))
    second = autopilot.short_slots(dt.datetime(2026, 10, 6, 20, 0, tzinfo=IST), 3)
    if set(second) & set(first) or len(second) != 3:
        problems.append(f"Shorts of two videos share a time: {first} / {second}")

    # one video's animated shots fit one day of Google's Veo limit (10 a day)
    many = {f"l{i}": {"id": i, "lines": [i], "section": "chorus" if i in (5, 6) else "verse",
                      "action": f"line {i}", "camera": ""} for i in range(1, 15)}
    need = {i: 4.0 for i in range(1, 15)}
    fitted = shots.fit_budget(many, need)
    if len(fitted) > config.VEO_MAX_SHOTS or config.VEO_MAX_SHOTS != config.VEO_DAILY_LIMIT - 1 or \
            any(need[s["id"]] > 8 / shots.MIN_SPEED + 0.01 for s in fitted.values()):
        problems.append(f"{len(fitted)} shots for one video (max {config.VEO_MAX_SHOTS}), "
                        f"needs {[need[s['id']] for s in fitted.values()]}")

    # YouTube statistics older than 30 days are deleted (what /privacy promises)
    old_day = (dt.date.today() - dt.timedelta(days=31)).isoformat()
    db.record_channel_stats("te", 10, 100, day=old_day)
    db.record_channel_stats("te", 12, 120)
    if db.prune_stats(30) != 1 or len(db.channel_series("te")) != 1:
        problems.append("statistics older than 30 days were not deleted")

    # an approved video, its thumbnail and 3 Shorts on disk
    db.create_song("posting", "posting test", "", ["te"])
    vid = max(v["id"] for v in db.list_videos())
    v = db.get_video(vid)
    job = runner.job_dir_for(v)
    job.mkdir(parents=True, exist_ok=True)
    (job / "job.json").write_text(json.dumps({
        "title": "Colours Song | Telugu", "youtube_title": "Colours Song for Kids | Toto & Mimi",
        "description": "Sing the colours with Toto and Mimi.", "tags": ["kids", "telugu"],
        "shorts": [{"idx": w["idx"], "label": w["label"]} for w in wins]}))
    for name in ("final.mp4", "thumbnail.jpg", "short_1_29s.mp4", "short_2_59s.mp4", "short_3_120s.mp4"):
        (job / name).write_bytes(b"\0" * 2048)
    with db.connect() as c:
        for i, name in enumerate(("short_1_29s.mp4", "short_2_59s.mp4", "short_3_120s.mp4"), 1):
            c.execute("INSERT INTO shorts (video_id, idx, path) VALUES (?,?,?)",
                      (vid, i, runner.media_path(job / name)))
    when = dt.datetime.now(IST).replace(microsecond=0) + dt.timedelta(days=1)
    db.update_video(vid, video_path=runner.media_path(job / "final.mp4"),
                    thumb_path=runner.media_path(job / "thumbnail.jpg"), publish_at=when.isoformat())
    db.set_stage(vid, "approved")
    calls = []
    saved = (upload.upload, upload.token_path_for, config.YOUTUBE_API_AUDITED, telegram_bot.MAX_UPLOAD)
    upload.upload = lambda path, title, desc, tags, at, *a, **k: calls.append((Path(path).name, title, desc, at)) \
        or f"YT{len(calls)}"
    try:
        # not audited: nothing goes to YouTube (it would be locked Private); the pack comes to Telegram
        config.YOUTUBE_API_AUDITED = False
        telegram_bot.MAX_UPLOAD = 1024             # the main video is "too big": it gets a link
        n = len(SENT)
        run_job.main(db.create_job("publish", vid))
        texts = " ".join(_texts(n))
        docs = [m for m, p in SENT[n:] if m == "sendDocument"]
        if calls or db.get_video(vid)["stage"] != "scheduled":
            problems.append(f"unaudited: uploads {calls}, stage {db.get_video(vid)['stage']}")
        for want in ("YouTube Studio", "made for kids", "Altered or synthetic content: Yes", "Schedule →",
                     "Colours Song for Kids | Toto & Mimi", "Sing the colours", "kids, telugu",
                     "/api/media/", "Short 3 →"):
            if want not in texts:
                problems.append(f"upload pack lacks {want!r}")
        with db.connect() as c:
            times = [r["publish_at"] for r in c.execute("SELECT publish_at FROM shorts WHERE video_id=? "
                                                        "ORDER BY idx", (vid,))]
        if None in times or len(set(times)) != 3 or min(times) <= when.isoformat():
            problems.append(f"Shorts times {times} (video {when.isoformat()})")

        # audited: the server uploads; a retry after a failed Short never uploads the video twice
        config.YOUTUBE_API_AUDITED = True
        upload.token_path_for = lambda lang: job / "final.mp4"     # "a token exists"
        db.set_stage(vid, "approved")
        boom = {"left": 1}

        def flaky(path, title, desc, tags, at, *a, **k):
            if Path(path).name.startswith("short_2") and boom["left"]:
                boom["left"] -= 1
                raise RuntimeError("upload interrupted")
            calls.append((Path(path).name, title, desc, at))
            return f"YT{len(calls)}"
        upload.upload = flaky
        run_job.main(db.create_job("publish", vid))
        db.set_stage(vid, "approved")
        run_job.main(db.create_job("publish", vid))
        names = [c[0] for c in calls]
        short_calls = [c for c in calls if c[0].startswith("short_")]
        if names.count("final.mp4") != 1 or len(short_calls) != 3 or len({c[1] for c in short_calls}) != 3 \
                or not all("Full song: https://youtu.be/YT1" in c[2] for c in short_calls):
            problems.append(f"audited uploads: {[(c[0], c[1]) for c in calls]}")
        if db.get_video(vid)["stage"] != "scheduled":
            problems.append("audited publish did not finish")
    finally:
        upload.upload, upload.token_path_for, config.YOUTUBE_API_AUDITED, telegram_bot.MAX_UPLOAD = saved
        shutil.rmtree(job, ignore_errors=True)
    if problems:
        return bad("16.15 Shorts and posting", "; ".join(problems))
    return ok("16.15 Shorts and posting", "3 different Shorts at their own times; upload pack while "
              "unaudited; no double upload; ≤9 Veo shots per video")


# ── 16.16 ───────────────────────────────────────────────────────────────────

class _Resp:
    def __init__(self, body, status=200):
        self._body, self.status_code, self.text = body, status, json.dumps(body)

    def json(self):
        return self._body


def test_reels():
    """Each Short goes to Instagram and Facebook as a Reel at its time, once; failures retry, then alert."""
    import datetime as dt
    import os
    import time
    import config
    import requests
    db = _db("reels")
    _telegram()
    from app import autopilot, instagram, jobs, server, social
    from pipeline import runner
    problems = []
    ALERTS.clear()
    utc = dt.timezone.utc

    # the signed link Instagram downloads from: only this Short, only until it expires
    db.create_song("reels", "reels test", "", ["te"])
    vid = db.list_videos()[0]["id"]
    v = db.get_video(vid)
    job = runner.job_dir_for(v)
    job.mkdir(parents=True, exist_ok=True)
    (job / "job.json").write_text(json.dumps({"title": "Colours Song | Telugu", "tags": ["colours"],
                                              "shorts": [{"idx": 1, "label": "Chorus"}]}))
    short = job / "short_1_29s.mp4"
    short.write_bytes(b"\0" * 4096)
    (job / "final.mp4").write_bytes(b"\0" * 10)
    rel = runner.media_path(short)
    url = social.share_url(rel)
    exp, sig = url.split("/api/share/")[1].split("/")[:2]
    if social.shared_file(int(exp), sig, rel) != short.resolve() or \
            social.shared_file(int(exp), "0" * 32, rel) is not None or \
            social.shared_file(int(time.time()) - 5, social._sig(int(time.time()) - 5, rel), rel) is not None:
        problems.append("share link accepted a wrong or expired signature")
    other = runner.media_path(job / "final.mp4")
    if social.shared_file(int(exp), social._sig(int(exp), other), other) is not None or \
            social.shared_file(int(exp), social._sig(int(exp), "../x.mp4"), "../x.mp4") is not None:
        problems.append("share link served a file that is not a Short")
    try:
        server.share(int(exp), "bad", rel)
        problems.append("/api/share served a bad signature")
    except Exception as e:
        if getattr(e, "status_code", None) != 404:
            problems.append(f"/api/share bad signature: {e}")
    if Path(server.share(int(exp), sig, rel).path).resolve() != short.resolve():
        problems.append("/api/share did not serve the Short")

    # a scheduled video whose Short's time has come
    db.set_stage(vid, "scheduled")
    at = dt.datetime.now(utc) - dt.timedelta(minutes=1)
    with db.connect() as c:
        c.execute("INSERT INTO shorts (video_id, idx, path, publish_at) VALUES (?,?,?,?)",
                  (vid, 1, rel, at.isoformat()))
    calls, fail = [], {"fb_finish": 0}

    def fake_post(u, data=None, json=None, headers=None, timeout=None, params=None):
        calls.append(("POST", u, dict(data or {}) if not isinstance(data, bytes) else {"bytes": len(data)},
                      dict(headers or {})))
        if u.endswith("/media"):
            return _Resp({"id": "C1"})
        if u.endswith("/media_publish"):
            return _Resp({"id": "M1"})
        if "rupload.facebook.com" in u:
            return _Resp({"success": True})
        if u.endswith("/video_reels") and (data or {}).get("upload_phase") == "start":
            return _Resp({"video_id": "V1", "upload_url": "https://rupload.facebook.com/video-upload/v25.0/V1"})
        if u.endswith("/video_reels") and (data or {}).get("upload_phase") == "finish":
            if fail["fb_finish"]:
                fail["fb_finish"] -= 1
                return _Resp({"error": {"code": 100, "message": "Invalid parameter"}}, 400)
            return _Resp({"success": True})
        return _Resp({"error": {"message": f"unexpected POST {u}"}}, 400)

    def fake_get(u, params=None, timeout=None):
        calls.append(("GET", u, dict(params or {}), {}))
        if u.endswith("/C1"):
            return _Resp({"status_code": "FINISHED"})
        if u.endswith("/M1"):
            return _Resp({"permalink": "https://www.instagram.com/reel/abc/"})
        if u.endswith("/oauth/access_token"):
            return _Resp({"access_token": "LONGUSER"})
        if u.endswith("/me/accounts"):
            return _Resp({"data": [{"id": "9", "name": "Other page", "access_token": "P9"},
                                   {"id": "111", "name": "Toto & Mimi", "access_token": "PAGETOKEN",
                                    "instagram_business_account": {"id": "178", "username": "totomimikids"}}]})
        return _Resp({"error": {"message": f"unexpected GET {u}"}}, 400)

    saved = (requests.post, requests.get, config.META_PAGE_ID, config.META_PAGE_TOKEN,
             config.SOCIAL_AUTOPUBLISH, instagram.IG_ACCESS_TOKEN,
             os.environ.get("IG_USER_ID_TE"), jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy)
    requests.post, requests.get = fake_post, fake_get
    try:
        config.SOCIAL_AUTOPUBLISH = False
        if social.due():
            problems.append("posted before Instagram/Facebook were connected")
        config.META_PAGE_ID, config.META_PAGE_TOKEN = "111", "PAGETOKEN"
        instagram.IG_ACCESS_TOKEN = "PAGETOKEN"
        os.environ["IG_USER_ID_TE"] = "178"
        if social.due():
            problems.append("Meta credentials enabled posting without explicit opt-in")
        config.SOCIAL_AUTOPUBLISH = True
        if sorted(p for _, p in social.due()) != ["facebook", "instagram"]:
            problems.append(f"due: {social.due()}")

        # the autopilot starts one Reels job even while a render is running
        started = []
        jobs.start = autopilot.jobs.start = lambda kind, v, by: started.append(kind) or 0
        jobs.busy = autopilot.jobs.busy = lambda: {"id": 1, "type": "render", "video_id": 5}
        if autopilot.tick() not in ("busy", "paused") or started != ["social"]:
            problems.append(f"tick with a Short due started {started}")
        jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy = saved[7:11]

        fail["fb_finish"] = 1
        done = social.run_due()
        ig = next((c for c in calls if c[1].endswith("/media")), None)
        if len(done) != 1 or not done[0].startswith("instagram "):
            problems.append(f"first run posted {done}")
        if not ig or ig[2].get("media_type") != "REELS" or "/api/share/" not in ig[2].get("video_url", "") \
                or "#totomimi" not in ig[2].get("caption", ""):
            problems.append(f"Instagram container request {ig}")
        up = next((c for c in calls if "rupload" in c[1]), None)
        if not up or up[2].get("bytes") != 4096 or up[3].get("Authorization") != "OAuth PAGETOKEN":
            problems.append(f"Facebook upload request {up}")
        with db.connect() as c:
            row = dict(c.execute("SELECT * FROM shorts WHERE video_id=?", (vid,)).fetchone())
        if row["ig_id"] != "M1" or row["fb_id"] or row["fb_tries"] != 1 or "Invalid parameter" not in row["fb_error"]:
            problems.append(f"after a Facebook failure: {row}")
        if not any("📱 Short 1" in a and "Instagram" in a and "instagram.com/reel" in a for a in ALERTS):
            problems.append(f"Instagram post not told: {ALERTS}")
        if social.due():
            problems.append("a failed post was retried within 30 minutes")
        later = dt.datetime.now(utc) + dt.timedelta(minutes=31)
        if [p for _, p in social.due(later)] != ["facebook"]:
            problems.append(f"retry after 30 min: {social.due(later)}")
        social.run_due(later)
        with db.connect() as c:
            row = dict(c.execute("SELECT * FROM shorts WHERE video_id=?", (vid,)).fetchone())
        if row["fb_id"] != "V1" or not any("Facebook" in a and "facebook.com/reel/V1" in a for a in ALERTS):
            problems.append(f"Facebook retry: {row['fb_id']} {ALERTS[-1:]}")
        if social.due(later + dt.timedelta(hours=1)):
            problems.append("a posted Short was posted again")

        # three failures: one ❌ in Telegram, then it stops trying
        with db.connect() as c:
            c.execute("UPDATE shorts SET fb_id=NULL, fb_tries=0, fb_at=NULL WHERE video_id=?", (vid,))
        fail["fb_finish"] = 5
        t = dt.datetime.now(utc)
        for k in range(4):
            social.run_due(t + dt.timedelta(minutes=31 * k))
        if sum("could not be posted on Facebook" in a for a in ALERTS) != 1 or \
                social.due(t + dt.timedelta(hours=5)):
            problems.append("3 failed Facebook tries did not end with exactly one ❌")

        # too late (3 days) or not scheduled: nothing
        with db.connect() as c:
            c.execute("UPDATE shorts SET ig_id=NULL, ig_tries=0, publish_at=? WHERE video_id=?",
                      ((dt.datetime.now(utc) - dt.timedelta(days=3)).isoformat(), vid))
        if social.due():
            problems.append("a Short from 3 days ago would be posted now")

        # setup: Explorer token → long-lived Page token, Page id, Instagram id
        r = social.exchange("app", "secret", "short")
        if (r["page_id"], r["page_token"], r["ig_id"], r["ig_username"]) != ("111", "PAGETOKEN", "178", "totomimikids"):
            problems.append(f"exchange picked {r}")
        checks = social.check()
        if [s for _, s, _ in checks] != ["FAIL", "FAIL"] and not all(s in ("PASS", "FAIL") for _, s, _ in checks):
            problems.append(f"check {checks}")
    finally:
        (requests.post, requests.get, config.META_PAGE_ID, config.META_PAGE_TOKEN) = saved[:4]
        config.SOCIAL_AUTOPUBLISH, instagram.IG_ACCESS_TOKEN = saved[4:6]
        if saved[6] is None:
            os.environ.pop("IG_USER_ID_TE", None)
        else:
            os.environ["IG_USER_ID_TE"] = saved[6]
        jobs.start, autopilot.jobs.start, jobs.busy, autopilot.jobs.busy = saved[7:11]
        shutil.rmtree(job, ignore_errors=True)
    if problems:
        return bad("16.16 Instagram + Facebook Reels", "; ".join(problems))
    return ok("16.16 Instagram + Facebook Reels", "signed link only to the Short; posted once each at its "
              "time; retry after 30 min, ❌ after 3; setup turns the Explorer token into the Page token")


# ── 16.17 ───────────────────────────────────────────────────────────────────

def test_veo_busy():
    """'High demand, try again later' inside a finished Veo operation: the shot is sent
    again after a wait; if Google stays busy the video continues by itself later."""
    import datetime as dt
    db = _db("busy")
    _telegram()
    from app import autopilot, jobs
    from pipeline import gemini
    problems = []
    models, veo = _install()
    real = models.generate_videos
    busy_op = SimpleNamespace(done=True, response=None, result=None, error={
        "code": 14, "message": "This model is currently experiencing high demand. Spikes in demand are "
                               "usually temporary. Please try again later."})
    left = {"n": 1}

    def flaky(*a, **k):
        if left["n"]:
            left["n"] -= 1
            return busy_op
        return real(*a, **k)
    models.generate_videos = flaky
    frame = _TMP / "busy_frame.jpg"
    from PIL import Image
    Image.new("RGB", (64, 36), "white").save(frame)
    slept, nap = [], gemini.time.sleep
    gemini.time.sleep = slept.append
    try:
        gemini.animate(frame, "Toto waves", 4, _TMP / "busy.mp4")
        if 60 not in slept or not (_TMP / "busy.mp4").exists():
            problems.append(f"busy once: waits {slept}")
        left["n"], slept[:] = 9, []
        try:
            gemini.animate(frame, "Toto waves", 4, _TMP / "busy2.mp4")
            problems.append("always busy did not raise")
        except gemini.GeminiError as e:
            if "Google busy" not in str(e) or [w for w in slept if w >= 60] != [60, 180] \
                    or isinstance(e, gemini.VeoFiltered):
                problems.append(f"always busy: {e} waits {slept}")
    finally:
        gemini.time.sleep = nap

    # the exact message #3 stopped with continues by itself
    db.create_song("busy", "busy test", "", ["te"])
    vid = db.list_videos()[0]["id"]
    msg = ("GeminiError: Veo shot failed: This model is currently experiencing high demand. "
           "Spikes in demand are usually temporary. Please try again later.")
    jid = db.create_job("render", vid, created_by="autopilot")
    db.update_job(jid, status="failed", message=msg)
    db.set_stage(vid, "failed", error=msg)
    if autopilot.auto_retry(dt.datetime.now(autopilot.IST)) != [vid]:
        problems.append("a 'high demand' stop was not continued by itself")
    if problems:
        return bad("16.17 Veo busy", "; ".join(problems))
    return ok("16.17 Veo busy", "shot sent again after 60 s; still busy → continues by itself later")


def run():
    try:
        import google.genai  # noqa: F401
    except Exception as e:
        return [skip("quality suite", f"google-genai not installed: {e}", "pip install google-genai")]
    return [timed(t) for t in (test_strict_free_mode, test_auto_approval_qc_gate, test_spend, test_free_key, test_song_check, test_voice, test_frame_check,
                               test_editing, test_signature, test_quality_gate, test_make_now,
                               test_full_render, test_live_check, test_credits, test_daily_limit, test_hands_free,
                               test_posting, test_reels, test_veo_busy)]


if __name__ == "__main__":
    from run_all import report
    rs = run()
    report("Quality gates and spend guard", rs)
    sys.exit(1 if any(r.status == "FAIL" for r in rs) else 0)
