"""
tests/test_13_providers.py
──────────────────────────
The low-cost production stack: Gemini (plan + images + optional Lyria song)
and the free Ken Burns clips made with ffmpeg.

  13.1  Ken Burns makes a real 5 s 1920x1080 clip from a still image
  13.2  camera move is read from the scene's motion text
  13.3  lyrics plan via Gemini (mocked client) parses into a valid plan
  13.4  Gemini image call sends the character references and saves a JPEG
  13.5  a 429 from Gemini becomes a plain-English error, after retries
  13.6  Lyria song (mocked) is saved as song.mp3
  13.7  FULL server render: plan -> Lyria song -> timing -> Gemini images ->
        Ken Burns clips -> assemble -> thumbnail -> shorts -> awaiting_approval
        Only the Gemini network calls are mocked; everything else is real.

Offline, spends nothing. Uses a throwaway database.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from io import BytesIO
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from _harness import ok, bad, skip, timed  # noqa: E402

_TMP = Path(tempfile.mkdtemp(prefix="totomimi_prov_"))


def _png(w=1280, h=720, colour=(250, 180, 60), text="scene") -> bytes:
    from PIL import Image, ImageDraw
    img = Image.new("RGB", (w, h), colour)
    d = ImageDraw.Draw(img)
    for i in range(0, w, 80):
        d.line([(i, 0), (i, h)], fill=(255, 255, 255), width=3)
    d.text((40, 40), text, fill=(0, 0, 0))
    buf = BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def _song_mp3(path: Path, seconds: int = 30):
    """A beat (kick every ~0.57 s = 106 BPM) over a tone, so timing finds beats."""
    expr = ("0.25*sin(2*PI*330*t)+if(lt(mod(t\\,0.566)\\,0.07)\\,0.9*sin(2*PI*55*t)\\,0)")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                    f"aevalsrc={expr}:s=22050:d={seconds}", "-ac", "2", "-b:a", "128k",
                    str(path)], check=True)


def _part(text=None, data=None, mime=None):
    inline = SimpleNamespace(data=data, mime_type=mime) if data is not None else None
    return SimpleNamespace(text=text, thought=None, inline_data=inline)


def _resp(*parts):
    return SimpleNamespace(candidates=[SimpleNamespace(content=SimpleNamespace(parts=list(parts)),
                                                       finish_reason="STOP")])


PLAN = {
    "title": "Magic Box | మ్యాజిక్ బాక్స్",
    "youtube_title": "Magic Box Colours Song | Toto & Mimi Telugu",
    "description": "A colours song.",
    "tags": ["kids", "telugu", "colours"],
    "lyrics": "[Verse 1]\nఎరుపు red\n[Chorus]\nమ్యాజిక్ బాక్స్ open!",
    "suno_style": "upbeat kids pop, 106 BPM, marimba, claps",
    "scenes": [
        {"id": 1, "role": "intro", "title": "Box appears", "prompt": "a glowing box",
         "motion": "slow zoom in", "lyric": "ఎరుపు"},
        {"id": 2, "role": "verse", "title": "Red", "prompt": "red apples",
         "motion": "pan left across the table", "lyric": "red"},
        {"id": 3, "role": "chorus_hero", "title": "Box opens", "prompt": "box opens, colours fly",
         "motion": "zoom out as colours burst", "lyric": "open"},
        {"id": 4, "role": "outro", "title": "Wave", "prompt": "Toto and Mimi wave",
         "motion": "gentle tilt up", "lyric": "bye"},
    ],
}


class FakeModels:
    def __init__(self):
        self.calls = []
        self.fail_first = 0

    def generate_content(self, model, contents, config=None):
        self.calls.append(SimpleNamespace(model=model, contents=contents, config=config))
        if self.fail_first:
            self.fail_first -= 1
            from google.genai import errors
            raise errors.APIError(429, {"error": {"code": 429, "message": "quota", "status": "RESOURCE_EXHAUSTED"}})
        modalities = getattr(config, "response_modalities", None) if config else None
        if modalities and "IMAGE" in modalities:
            n = len(self.calls)
            return _resp(_part(data=_png(colour=(40 * n % 255, 160, 200), text=f"scene {n}"),
                               mime="image/png"))
        if str(model).startswith("lyria"):
            mp3 = _TMP / "lyria_src.mp3"
            if not mp3.exists():
                _song_mp3(mp3)
            return _resp(_part(text="[lyrics]"), _part(data=mp3.read_bytes(), mime="audio/mpeg"))
        return _resp(_part(text=json.dumps(PLAN, ensure_ascii=False)))


def _install_fake():
    import config
    from pipeline import gemini
    config.FREE_ONLY = False
    config.GEMINI_API_KEY = "test-key"
    fake = SimpleNamespace(models=FakeModels())
    gemini._CLIENT = fake
    gemini.time.sleep = lambda s: None          # no real backoff waits in tests
    return fake.models


def test_kenburns_clip():
    if not shutil.which("ffmpeg"):
        return skip("13.1 Ken Burns clip", "ffmpeg not installed")
    from pipeline import kenburns
    img = _TMP / "still.png"
    img.write_bytes(_png())
    out = kenburns.make_clip(img, _TMP / "kb.mp4", "zoom_in")
    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                            "stream=width,height:format=duration", "-of", "json", str(out)],
                           capture_output=True, text=True)
    info = json.loads(probe.stdout)
    w, h = info["streams"][0]["width"], info["streams"][0]["height"]
    dur = float(info["format"]["duration"])
    if (w, h) != (1920, 1080) or not 4.8 <= dur <= 5.2:
        return bad("13.1 Ken Burns clip", f"{w}x{h}, {dur:.2f}s", "expected 1920x1080, 5 s")
    return ok("13.1 Ken Burns clip", f"{w}x{h}, {dur:.2f}s, {out.stat().st_size // 1024} KB")


def test_move_choice():
    from pipeline.kenburns import pick_move
    cases = {"slow zoom in": "zoom_in", "camera pulls back": "zoom_out",
             "pan left across": "pan_left", "tilt up to the sky": "pan_up"}
    wrong = [f"{m!r}->{pick_move(m, 0)}" for m, want in cases.items() if pick_move(m, 0) != want]
    varied = {pick_move("characters dance", i) for i in range(4)}
    if wrong or len(varied) < 3:
        return bad("13.2 camera move choice", "; ".join(wrong) or f"only {varied}")
    return ok("13.2 camera move choice", "motion text honoured, defaults vary")


def test_plan_via_gemini():
    models = _install_fake()
    import config
    from pipeline import lyrics
    if config.resolved_provider("llm") != "gemini":
        return bad("13.3 plan via Gemini", f"provider is {config.resolved_provider('llm')}")
    plan = lyrics.generate("magic box colours", 4, "te")
    call = models.calls[-1]
    if call.config.response_mime_type != "application/json":
        return bad("13.3 plan via Gemini", "JSON mode not requested")
    if plan["lang"] != "te" or sum(s["role"] == "chorus_hero" for s in plan["scenes"]) != 1:
        return bad("13.3 plan via Gemini", "plan not normalised")
    return ok("13.3 plan via Gemini", f"{len(plan['scenes'])} scenes, model {call.model}")


def test_image_refs():
    models = _install_fake()
    from pipeline import gemini
    ref = _TMP / "ref.png"
    ref.write_bytes(_png(text="character sheet"))
    dest = gemini.image("Toto and Mimi at the beach", [ref], _TMP / "img.jpg")
    call = models.calls[-1]
    has_ref = any(getattr(c, "inline_data", None) is not None for c in call.contents)
    if not has_ref or call.config.image_config.aspect_ratio != "16:9":
        return bad("13.4 Gemini image", "reference image or 16:9 missing from the request")
    from PIL import Image
    if Image.open(dest).format != "JPEG":
        return bad("13.4 Gemini image", "not saved as JPEG")
    return ok("13.4 Gemini image", "reference sent, 16:9 requested, JPEG saved")


def test_rate_limit_message():
    models = _install_fake()
    from pipeline import gemini
    models.fail_first = 10
    try:
        gemini.plan_json("sys", "prompt")
        return bad("13.5 rate-limit handling", "no error raised")
    except gemini.GeminiError as e:
        tries = len(models.calls)
        models.fail_first = 0
        # still refused after ~2 minutes of waiting: a per-day limit (details in test 16.14)
        if not isinstance(e, gemini.DailyLimit) or "aistudio.google.com/rate-limit" not in str(e) \
                or tries != 4:
            return bad("13.5 rate-limit handling", f"{tries} tries, message: {e}")
        return ok("13.5 rate-limit handling", "4 attempts with waits, then a clear daily-limit message")


def test_lyria_song():
    models = _install_fake()
    from pipeline import gemini
    dest = gemini.song("kids pop", _TMP / "song.mp3")
    if dest.stat().st_size < 10_000:
        return bad("13.6 Lyria song", "audio file too small")
    return ok("13.6 Lyria song", f"{dest.stat().st_size // 1024} KB mp3 saved")


def test_full_render():
    if not shutil.which("ffmpeg"):
        return skip("13.7 full server render", "ffmpeg not installed")
    _install_fake()
    import config
    config.SONG_PROVIDER = "lyria"
    config.VIDEO_PROVIDER = "kenburns"
    from app import db
    db.DB_PATH = _TMP / "render.db"
    db.init(db.DB_PATH)
    song_id = db.create_song("magic-box-e2e", "magic box colours", "Magic Box", ["te"])
    vid = db.list_videos()[0]["id"]

    from pipeline import runner
    job_dir = runner.job_dir_for(db.get_video(vid))
    shutil.rmtree(job_dir, ignore_errors=True)
    steps = []
    try:
        # same entry point the background job uses, with a 4-scene plan
        orig_plan = runner.plan
        runner.plan = lambda video_id, progress, scenes=11: orig_plan(video_id, progress, scenes=4)
        result = runner.render(vid, lambda pct, msg: steps.append((pct, msg)))
    finally:
        runner.plan = orig_plan
        config.SONG_PROVIDER = "manual"

    v = db.get_video(vid)
    final = config.OUTPUT / v["video_path"]
    problems = []
    if v["stage"] != "awaiting_approval":
        problems.append(f"stage is {v['stage']}")
    if not final.exists() or final.stat().st_size < 100_000:
        problems.append("final.mp4 missing or tiny")
    else:
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type",
                                "-of", "json", str(final)], capture_output=True, text=True)
        info = json.loads(probe.stdout)
        kinds = {s["codec_type"] for s in info["streams"]}
        dur = float(info["format"]["duration"])
        if kinds != {"video", "audio"}:
            problems.append(f"streams {kinds}")
        if not 25 <= dur <= 35:
            problems.append(f"duration {dur:.1f}s (song is 30 s)")
    if result.get("shorts", 0) < 1:
        problems.append("no shorts cut")
    if not (config.OUTPUT / v["thumb_path"]).exists():
        problems.append("thumbnail missing")
    shutil.rmtree(job_dir, ignore_errors=True)
    if problems:
        return bad("13.7 full server render", "; ".join(problems))
    return ok("13.7 full server render",
              f"{len(steps)} progress steps, {dur:.0f}s video with audio, "
              f"{result['shorts']} shorts, stage awaiting_approval")


def run():
    try:
        import google.genai  # noqa: F401
    except Exception as e:
        return [skip("providers suite", f"google-genai not installed: {e}", "pip install google-genai")]
    return [timed(test_kenburns_clip), timed(test_move_choice), timed(test_plan_via_gemini),
            timed(test_image_refs), timed(test_rate_limit_message), timed(test_lyria_song),
            timed(test_full_render)]


if __name__ == "__main__":
    from run_all import report
    rs = run()
    report("Providers - Gemini + Ken Burns", rs)
    shutil.rmtree(_TMP, ignore_errors=True)
    sys.exit(1 if any(r.status == "FAIL" for r in rs) else 0)
