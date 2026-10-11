"""
tests/test_15_veo.py
────────────────────
VIDEO_PROVIDER=veo: one animated shot per lyric line, cut on the song.

  15.1  lyric lines: section labels are not lines, sections are remembered
  15.2  lyric timing from Gemini is checked: good answers kept, out-of-order and
        missing lines repaired, garbage rejected (then estimated in order)
  15.3  shots: a repeated chorus line reuses its shot; the cost cap merges
        neighbouring verse lines; every line still has a shot
  15.4  timeline: covers the whole song, every line's shot starts exactly when
        the line starts, intro and long breaks use the yellow close-up
  15.5  Veo call: waits for the operation, downloads the video; a refusal is
        VeoFiltered (fallback), other errors fail
  15.6  FULL render with Veo (Google mocked, ffmpeg real): line-synced final
        video, a refused shot becomes a still, Telegram review reports it,
        and a retry does not pay for any shot again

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

_TMP = Path(tempfile.mkdtemp(prefix="totomimi_veo_"))

LYRICS = """[Verse 1]
Toto wakes up, sun is high
Mimi waves to birds in the sky
[Chorus]
Clap clap clap, jump jump jump
Clap clap clap, jump jump jump
[Verse 2]
Red apple, yellow banana
Green leaves dancing everywhere
[Chorus]
Clap clap clap, jump jump jump
Clap clap clap, jump jump jump"""

# when each line is "sung" in the 30 s test song (one long break after line 4)
TIMES = [(2.0, 4.5), (4.6, 7.0), (7.2, 9.4), (9.6, 11.8),
         (17.0, 19.4), (19.6, 22.0), (22.2, 24.4), (24.6, 26.8)]


def _clip_bytes(seconds=8) -> bytes:
    out = _TMP / f"veo_src_{seconds}.mp4"
    if not out.exists():
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
                        f"testsrc2=size=1280x720:rate=24:duration={seconds}", "-f", "lavfi", "-i",
                        f"sine=frequency=500:duration={seconds}", "-shortest", "-c:v", "libx264",
                        "-preset", "ultrafast", "-c:a", "aac", str(out)], check=True)
    return out.read_bytes()


class FakeVeo:
    """generate_videos / operations.get / files.download, like the real SDK.
    Like the real veo-3.1-lite, it refuses settings the model does not support
    (negativePrompt, and anything listed in `unsupported`) with HTTP 400."""

    def __init__(self, refuse_words=()):
        self.calls, self.polls, self.refuse_words = [], 0, refuse_words
        self.unsupported = {"negative_prompt": "negativePrompt"}
        self.rejected = []

    def generate_videos(self, model, prompt=None, image=None, config=None, **_):
        for field, api_name in self.unsupported.items():
            if getattr(config, field, None) is not None:
                self.rejected.append(api_name)
                from google.genai import errors
                raise errors.APIError(400, {"error": {
                    "code": 400, "status": "INVALID_ARGUMENT",
                    "message": f"`{api_name}` isn't supported by this model. Please remove it or "
                               "refer to the Gemini API documentation for supported usage."}})
        self.calls.append(SimpleNamespace(model=model, prompt=prompt, image=image, config=config))
        return SimpleNamespace(done=False, name=f"op{len(self.calls)}", error=None,
                               response=None, result=None, _prompt=prompt, _secs=config.duration_seconds)

    def get(self, op):
        self.polls += 1
        if any(w in (op._prompt or "") for w in self.refuse_words):
            res = SimpleNamespace(generated_videos=[], rai_media_filtered_reasons=["child safety"])
        else:
            res = SimpleNamespace(generated_videos=[SimpleNamespace(
                video=SimpleNamespace(video_bytes=None, uri="files/x", _secs=op._secs))],
                rai_media_filtered_reasons=None)
        return SimpleNamespace(done=True, error=None, response=res, result=res,
                               _prompt=op._prompt, _secs=op._secs)

    def download(self, file):
        return _clip_bytes(file._secs)


def _isolate_brand():
    """The shared signature shot and channel voice live in output/_brand on the server;
    tests use a throwaway folder so they never touch (or depend on) real ones."""
    from pipeline import shots, songqc
    brand = Path(tempfile.mkdtemp(prefix="totomimi_brand_"))
    shots.BRAND, shots.SIGNATURE_FRAME, shots.SIGNATURE_CLIP = (
        brand, brand / "signature.jpg", brand / "signature.mp4")
    songqc.BRAND, songqc.VOICE_REF, songqc.VOICE_PROFILE = (
        brand, brand / "voice_reference.mp3", brand / "voice_profile.json")
    return brand


def _install(refuse_words=()):
    """Fake Gemini (text, images, Lyria, timing, shot plan) + fake Veo."""
    models = t13._install_fake()
    _isolate_brand()
    from pipeline import gemini
    veo = FakeVeo(refuse_words)
    base = models.generate_content

    def generate_content(model, contents, config=None):
        prompt = contents[-1] if isinstance(contents, list) else contents
        if isinstance(prompt, str) and "lyric lines, in the order they are sung" in prompt:
            models.calls.append(SimpleNamespace(model=model, contents=contents, config=config))
            ans = {"lines": [{"i": i + 1, "start": a, "end": b} for i, (a, b) in enumerate(TIMES)]}
            return t13._resp(t13._part(text=json.dumps(ans)))
        if isinstance(prompt, str) and "write ONE short animated shot" in prompt:
            models.calls.append(SimpleNamespace(model=model, contents=contents, config=config))
            nums = [int(ln.split(".")[0]) for ln in prompt.splitlines() if ln[:1].isdigit()]
            ans = {"shots": [{"line": n, "action": f"Toto and Mimi act out line {n}",
                              "setting": "a sunny garden", "camera": "medium shot, push in"} for n in nums]}
            return t13._resp(t13._part(text=json.dumps(ans)))
        return base(model, contents, config)

    models.generate_content = generate_content
    models.generate_videos = veo.generate_videos
    gemini._CLIENT.operations = SimpleNamespace(get=veo.get)
    gemini._CLIENT.files = SimpleNamespace(download=veo.download)
    return models, veo


def test_lines():
    from pipeline import shots
    lines = shots.lyric_lines(LYRICS)
    problems = []
    if len(lines) != 8:
        problems.append(f"{len(lines)} lines, expected 8")
    if [ln["section"] for ln in lines][:4] != ["verse", "verse", "chorus", "chorus"]:
        problems.append(f"sections {[ln['section'] for ln in lines]}")
    if any(ln["text"].startswith("[") for ln in lines):
        problems.append("a label became a line")
    if problems:
        return bad("15.1 lyric lines", "; ".join(problems))
    return ok("15.1 lyric lines", "8 sung lines, labels skipped, sections kept")


def test_timing_check():
    from pipeline import shots
    lines = shots.lyric_lines(LYRICS)
    problems = []
    good = {"lines": [{"i": i + 1, "start": a, "end": b} for i, (a, b) in enumerate(TIMES)]}
    t = shots.check_timing(lines, good, 30.0)
    if not t or [round(x["start"], 1) for x in t] != [a for a, _ in TIMES]:
        problems.append("a good answer was changed")
    messy = {"lines": [e for e in good["lines"] if e["i"] not in (3, 6)]
             + [{"i": 7, "start": 1.0, "end": 2.0}, {"i": "x"}]}   # 3 and 6 missing, 7 out of order
    t = shots.check_timing(lines, messy, 30.0)
    if not t or len(t) != 8:
        problems.append("missing lines were not filled")
    else:
        starts = [x["start"] for x in t]
        if starts != sorted(starts):
            problems.append(f"repaired timing not in order: {starts}")
        if not TIMES[1][1] <= t[2]["start"] <= TIMES[3][0]:
            problems.append(f"line 3 filled at {t[2]['start']}, outside its neighbours")
    if shots.check_timing(lines, {"lines": [{"i": 1, "start": 50, "end": 60}]}, 30.0) is not None:
        problems.append("garbage accepted")
    est = shots._estimate(lines, 30.0)
    if [x["start"] for x in est] != sorted(x["start"] for x in est) or est[-1]["end"] > 30:
        problems.append("estimate out of order or past the end")
    if problems:
        return bad("15.2 lyric timing check", "; ".join(problems))
    return ok("15.2 lyric timing check", "kept, repaired, rejected and estimated as expected")


def test_shots_and_budget():
    _install()
    from pipeline import shots
    timed_lines = shots.check_timing(shots.lyric_lines(LYRICS),
                                     {"lines": [{"i": i + 1, "start": a, "end": b}
                                                for i, (a, b) in enumerate(TIMES)]}, 30.0)
    plan = shots.plan_shots("clap song", timed_lines, [{"prompt": "x", "motion": "y"}])
    problems = []
    chorus = [s for s in plan.values() if "clap" in s["action"] or 3 in s["lines"]]
    if len(plan) != 5:
        problems.append(f"{len(plan)} shots for 5 distinct lines")
    if not any(sorted(s["lines"]) == [3, 4, 7, 8] for s in plan.values()):
        problems.append(f"repeated chorus lines do not share one shot: {[s['lines'] for s in plan.values()]}")
    slots = shots.timeline(timed_lines, plan, 30.0)
    need = shots.shot_needs(slots)
    before = 8 + sum(shots._veo_len(need[s["id"]]) for s in plan.values())
    merged = shots.fit_budget({k: dict(v, lines=list(v["lines"])) for k, v in plan.items()},
                              dict(need), cap=before - 4)
    covered = sorted(i for s in merged.values() for i in s["lines"])
    if len(merged) >= len(plan):
        problems.append("cost cap did not merge any shots")
    if covered != list(range(1, 9)):
        problems.append(f"lines lost after merging: {covered}")
    if any("chorus" in s["section"] and len(s["lines"]) > 4 for s in merged.values()):
        problems.append("chorus merged before verses")
    if problems:
        return bad("15.3 shots and cost cap", "; ".join(problems))
    return ok("15.3 shots and cost cap",
              f"{len(plan)} shots (chorus shared); cap {before - 4}s -> {len(merged)} shots, all lines kept")


def test_timeline():
    from pipeline import shots
    timed_lines = shots.check_timing(shots.lyric_lines(LYRICS),
                                     {"lines": [{"i": i + 1, "start": a, "end": b}
                                                for i, (a, b) in enumerate(TIMES)]}, 30.0)
    plan = {f"k{n}": {"id": n, "lines": [n], "section": "verse", "action": "a", "camera": "c"}
            for n in range(1, 9)}
    slots = shots.timeline(timed_lines, plan, 30.0)
    problems = []
    if slots[0]["start"] != 0 or abs(slots[-1]["end"] - 30.0) > 0.01:
        problems.append("does not cover the song")
    if any(abs(a["end"] - b["start"]) > 0.01 for a, b in zip(slots, slots[1:])):
        problems.append("gaps or overlaps between slots")
    starts = {s["line"]: s["start"] for s in slots if s.get("line")}
    off = [i for i, (a, _) in enumerate(TIMES, 1) if abs(starts.get(i, -9) - a) > 0.01]
    if off:
        problems.append(f"lines {off} do not start on their sung time")
    if slots[0]["scene_id"] != shots.SPIKE_ID:
        problems.append("intro is not the yellow close-up")
    brk = [s for s in slots if s["scene_id"] == shots.SPIKE_ID and 12 <= s["start"] <= 17]
    if not brk:
        problems.append("the instrumental break has no close-up")
    if problems:
        return bad("15.4 line-synced timeline", "; ".join(problems))
    return ok("15.4 line-synced timeline",
              f"{len(slots)} slots, all 8 lines cut on their start, intro + break = close-up")


def test_veo_call():
    _, veo = _install(refuse_words=("REFUSE",))
    from pipeline import gemini
    frame = _TMP / "frame.png"
    frame.write_bytes(t13._png())
    problems = []
    out = gemini.animate(frame, "Toto dances", 6, _TMP / "veo_ok.mp4", negative="face morphing")
    info = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                                      "-of", "json", str(out)], capture_output=True, text=True).stdout)
    if abs(float(info["format"]["duration"]) - 6) > 0.5:
        problems.append("downloaded clip has the wrong length")
    c = veo.calls[-1]
    if c.config.duration_seconds != 6 or c.config.aspect_ratio != "16:9" or not c.image.image_bytes:
        problems.append("request lacks the first frame, 16:9 or the length")
    if not str(c.model).startswith("veo"):
        problems.append(f"model {c.model}")
    if veo.rejected or c.config.negative_prompt is not None or "Avoid: face morphing" not in c.prompt:
        problems.append("negativePrompt sent to Veo (Lite rejects it) instead of the prompt text")
    if c.config.number_of_videos is not None:
        problems.append("sampleCount sent (not a documented Lite setting)")
    # a setting the model stops supporting later is dropped, the shot still goes out
    veo.unsupported["aspect_ratio"] = "aspectRatio"
    try:
        gemini.animate(frame, "Toto waves", 4, _TMP / "veo_drop.mp4")
        if veo.rejected != ["aspectRatio"] or veo.calls[-1].config.aspect_ratio is not None:
            problems.append(f"unsupported setting not dropped ({veo.rejected})")
    except gemini.GeminiError as e:
        problems.append(f"unsupported setting failed the shot: {e}")
    del veo.unsupported["aspect_ratio"]
    if gemini._API_NAMES.get("sampleCount") != "number_of_videos":
        problems.append("sampleCount is not mapped to number_of_videos")
    try:
        gemini.animate(frame, "REFUSE this", 4, _TMP / "veo_no.mp4")
        problems.append("a refused shot did not raise")
    except gemini.VeoFiltered:
        pass
    if (_TMP / "veo_no.mp4").exists():
        problems.append("a refused shot left a file")
    if problems:
        return bad("15.5 Veo call", "; ".join(problems))
    return ok("15.5 Veo call", "first frame + 16:9 + length sent, no negativePrompt (Lite rejects it), "
              "unsupported settings dropped, polled, downloaded; refusal -> VeoFiltered")


def test_full_render_veo():
    if not shutil.which("ffmpeg"):
        return skip("15.6 full render with Veo", "ffmpeg not installed")
    models, veo = _install(refuse_words=("line 5",))
    import config
    from app import db, telegram_bot, notify
    from pipeline import runner
    saved = (config.SONG_PROVIDER, config.VIDEO_PROVIDER, dict(t13.PLAN))
    config.SONG_PROVIDER, config.VIDEO_PROVIDER = "lyria", "veo"
    t13.PLAN["lyrics"] = LYRICS
    db.DB_PATH = _TMP / "veo.db"
    db.init(db.DB_PATH)
    db.create_song("clap-veo", "clap song", "Clap Song", ["te"])
    vid = db.list_videos()[0]["id"]
    job_dir = runner.job_dir_for(db.get_video(vid))
    shutil.rmtree(job_dir, ignore_errors=True)
    problems = []
    try:
        runner.render(vid, lambda pct, msg: None)
        first_calls = len(veo.calls)
        p = runner._load(job_dir)
        v = db.get_video(vid)
        final = config.OUTPUT / v["video_path"]
        dur = float(json.loads(subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(final)],
            capture_output=True, text=True).stdout)["format"]["duration"])
        r = p.get("veo_report", {})
        if v["stage"] != "awaiting_approval":
            problems.append(f"stage {v['stage']}")
        if not 28 <= dur <= 32:
            problems.append(f"final is {dur:.1f}s for a 30 s song")
        if first_calls != 6:      # the close-up + 5 distinct lines (the refused one was asked too)
            problems.append(f"{first_calls} Veo requests, expected 6")
        if r.get("shots") != 6 or r.get("still") != 1 or r.get("animated") != 5:
            problems.append(f"report {r}")
        if r.get("timing") != "audio":
            problems.append("timing did not come from the audio")
        starts = {s.get("line"): s["start"] for s in p["slots"] if s.get("line")}
        from pipeline import shots as shot_mod
        if any(abs(starts.get(i, -9) - a) > shot_mod.SNAP_WINDOW + 0.01 for i, (a, _) in enumerate(TIMES, 1)
               if i not in (4, 8)):          # 4 and 8 repeat 3 and 7: the same shot plays on
                                             # (cuts may move to the beat, at most SNAP_WINDOW)
            problems.append(f"shots not cut on line starts: {starts}")
        # Telegram review mentions the animation and the refused shot
        notify.telegram_config = lambda: ("token", "555")
        sent = []
        telegram_bot._api = lambda method, files=None, timeout=60, **pl: (
            sent.append((method, pl)) or {"message_id": 1})
        telegram_bot.send_review(vid)
        caption = next((pl.get("caption", "") for m, pl in sent if m == "sendPhoto"), "")
        if "Animated shots 5/6" not in caption or "still" not in caption or "$" not in caption:
            problems.append(f"review caption: {caption!r}")
        # a retry (e.g. after a crash in assembly) pays for nothing again
        (job_dir / "final_v2.mp4").unlink()
        db.set_stage(vid, "song_ready")
        runner.render(vid, lambda pct, msg: None)
        if len(veo.calls) != first_calls:
            problems.append(f"retry called Veo {len(veo.calls) - first_calls} more times")
    except Exception as e:
        import traceback
        traceback.print_exc()
        problems.append(f"{type(e).__name__}: {e}")
    finally:
        config.SONG_PROVIDER, config.VIDEO_PROVIDER = saved[0], saved[1]
        t13.PLAN.clear()
        t13.PLAN.update(saved[2])
        shutil.rmtree(job_dir, ignore_errors=True)
    if problems:
        return bad("15.6 full render with Veo", "; ".join(problems))
    return ok("15.6 full render with Veo",
              f"{dur:.0f}s line-synced video, 5 animated + 1 still shot, review reports it, retry free")


def run():
    try:
        import google.genai  # noqa: F401
    except Exception as e:
        return [skip("Veo suite", f"google-genai not installed: {e}", "pip install google-genai")]
    return [timed(t) for t in (test_lines, test_timing_check, test_shots_and_budget, test_timeline,
                               test_veo_call, test_full_render_veo)]


if __name__ == "__main__":
    from run_all import report
    rs = run()
    report("Veo animated shots", rs)
    sys.exit(1 if any(r.status == "FAIL" for r in rs) else 0)
