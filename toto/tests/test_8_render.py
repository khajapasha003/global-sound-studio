"""
TEST 8 - RENDER CHAIN  --  pipeline steps 6 & 7, assembly + thumbnail
─────────────────────────────────────────────────────────────────────
Proves ffmpeg, moviepy and Pillow can actually produce the deliverables,
using tiny synthetic clips instead of real Kling output.

  8.1  assemble.build()     - clips + song -> final.mp4 with audio
  8.2  assemble.make_short() - 9:16 vertical Short cut from the final video
  8.3  thumbnail.build()     - 1280x720 JPEG with title + badges

Fully offline. Takes roughly 15-40 seconds. No API keys needed.
Run alone:  python tests/test_8_render.py
"""
import math, struct, tempfile, wave, shutil, io, sys, contextlib, subprocess
from pathlib import Path
from _harness import ok, bad, skip

_TMP = None
_FINAL = None


@contextlib.contextmanager
def _quiet():
    """
    moviepy writes progress bars straight to stdout/stderr and would bury the
    test report. Swallow both unless something raises.
    """
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(buf):
            yield buf
    except Exception:
        sys.stdout.write(buf.getvalue())
        raise


def _setup():
    """Make a temp workspace with 3 tiny colour clips and a short WAV."""
    global _TMP
    _TMP = Path(tempfile.mkdtemp(prefix="totomimi_render_"))
    from moviepy import ColorClip

    clips = {}
    for sid, colour in [(1, (220, 90, 60)), (2, (60, 160, 220)), (3, (250, 205, 60))]:
        p = _TMP / f"clip_{sid:02d}.mp4"
        with _quiet():
            ColorClip(size=(320, 180), color=colour, duration=5).with_fps(24) \
                .write_videofile(str(p), codec="libx264", audio=False, logger=None)
        clips[sid] = p

    song = _TMP / "song.wav"
    sr = 22050
    frames = bytearray()
    for n in range(sr * 12):
        v = 0.6 * math.sin(2 * math.pi * 330 * (n / sr))
        frames += struct.pack("<h", int(v * 32000))
    with wave.open(str(song), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(bytes(frames))

    return clips, song


def test_assemble():
    global _FINAL
    from pipeline import assemble
    try:
        clips, song = _setup()
    except Exception as e:
        return bad("8.1  assemble.build", f"could not create test media: {e}",
                   "This usually means ffmpeg is missing - see test 1.8")

    slots = [
        {"slot": 1, "start": 0.0, "end": 4.0,  "duration": 4.0,  "scene_id": 1, "speed": 1.25},
        {"slot": 2, "start": 4.0, "end": 8.0,  "duration": 4.0,  "scene_id": 2, "speed": 1.25},
        {"slot": 3, "start": 8.0, "end": 12.0, "duration": 4.0,  "scene_id": 3, "speed": 1.25},
    ]
    out = _TMP / "final.mp4"
    try:
        with _quiet():
            assemble.build(slots, clips, song, out, _TMP / "work")
    except Exception as e:
        return bad("8.1  assemble.build", f"{type(e).__name__}: {e}",
                   "Check moviepy version (needs 2.x) and ffmpeg availability")

    if not out.exists():
        return bad("8.1  assemble.build", "no output file produced", "")

    from moviepy import VideoFileClip
    with VideoFileClip(str(out)) as v:
        dur, has_audio, size = v.duration, v.audio is not None, v.size
    _FINAL = out

    problems = []
    if abs(dur - 12.0) > 0.6:
        problems.append(f"duration {dur:.2f}s, slots asked for 12.0s")
    if not has_audio:
        problems.append("final video has NO audio track")
    if problems:
        return bad("8.1  assemble.build", "; ".join(problems),
                   "Slot durations must match the rendered video length exactly - "
                   "this is the drift that made Video 1 fail.")
    return ok("8.1  assemble.build",
              f"{out.name} {size[0]}x{size[1]}, {dur:.2f}s, audio attached, "
              f"{out.stat().st_size // 1024} KB")


def test_short():
    from pipeline import assemble
    if _FINAL is None or not _FINAL.exists():
        return skip("8.2  assemble.make_short", "no final.mp4 from test 8.1")
    out = _TMP / "short_1.mp4"
    # Simulate the old cropped Short at the expected path: no version metadata
    # must force a rebuild rather than silently reusing it.
    out.write_bytes(_FINAL.read_bytes())
    try:
        with _quiet():
            assemble.make_short(_FINAL, 0, 8, out)
    except Exception as e:
        return bad("8.2  assemble.make_short", f"{type(e).__name__}: {e}",
                   "Check the Crop/resized calls in pipeline/assemble.py")

    from moviepy import VideoFileClip
    with VideoFileClip(str(out)) as v:
        w, h = v.size
        dur = v.duration
    if (w, h) != (1080, 1920):
        return bad("8.2  assemble.make_short", f"got {w}x{h}, expected 1080x1920",
                   "Shorts must be vertical 9:16 or YouTube will not treat them as Shorts")

    from PIL import Image, ImageDraw
    chart = Image.new("RGB", (320, 180))
    draw = ImageDraw.Draw(chart)
    draw.rectangle((0, 0, 106, 179), fill=(240, 10, 10))
    draw.rectangle((107, 0, 212, 179), fill=(10, 240, 10))
    draw.rectangle((213, 0, 319, 179), fill=(10, 10, 240))
    chart_path = _TMP / "three_zones.png"
    chart.save(chart_path)
    chart_video = _TMP / "three_zones.mp4"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
                    "-loop", "1", "-framerate", "24", "-i", str(chart_path),
                    "-i", str(_TMP / "song.wav"), "-t", "8", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-c:a", "aac", str(chart_video)], check=True)
    chart_short = _TMP / "three_zones_short.mp4"
    assemble.make_short(chart_video, 0, 8, chart_short)
    # Even with matching cache metadata and duration, reject a landscape file at
    # a Short path and rebuild it as portrait.
    chart_short.write_bytes(chart_video.read_bytes())
    assemble.make_short(chart_video, 0, 8, chart_short)
    frame = _TMP / "short_frame.png"
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin",
                    "-ss", "1", "-i", str(chart_short), "-frames:v", "1", str(frame)], check=True)
    with Image.open(frame) as image:
        red, green, blue = [image.getpixel((x, 960)) for x in (180, 540, 900)]
    visible_zones = red[0] > 150 and red[1] < 100 and green[1] > 150 and \
        green[0] < 100 and blue[2] > 150 and blue[0] < 100
    if not visible_zones:
        return bad("8.2  assemble.make_short", f"landscape sides were lost: {red}, {green}, {blue}",
                   "The portrait output must preserve the full scene, not centre-crop it")
    return ok("8.2  assemble.make_short",
              f"{w}x{h}, {dur:.1f}s with full left/centre/right scene visible and cached output versioned")


def test_thumbnail():
    from pipeline import thumbnail
    from PIL import Image
    if _TMP is None:
        return skip("8.3  thumbnail.build", "no workspace from test 8.1")

    hero = _TMP / "hero.jpg"
    Image.new("RGB", (1344, 768), (240, 170, 60)).save(hero, "JPEG")

    out = _TMP / "thumbnail.jpg"
    try:
        with _quiet():
            thumbnail.build(hero, "Counting Mangoes", "Telugu + English Song", out)
    except Exception as e:
        return bad("8.3  thumbnail.build", f"{type(e).__name__}: {e}",
                   "Check pipeline/thumbnail.py (it downloads a font - offline "
                   "machines fall back to a tiny default font)")

    with Image.open(out) as im:
        size = im.size
    kb = out.stat().st_size // 1024
    if size != (1280, 720):
        return bad("8.3  thumbnail.build", f"got {size}, expected (1280, 720)",
                   "YouTube wants 1280x720")
    if kb > 2048:
        return bad("8.3  thumbnail.build", f"{kb} KB exceeds YouTube's 2 MB limit",
                   "Lower the JPEG quality in thumbnail.build()")
    return ok("8.3  thumbnail.build", f"1280x720 JPEG, {kb} KB (limit 2048 KB)")


def _cleanup():
    if _TMP and _TMP.exists():
        shutil.rmtree(_TMP, ignore_errors=True)


def run(keep=False):
    from _harness import timed
    results = [timed(test_assemble)]
    if results[0].status == "PASS":
        results += [timed(test_short), timed(test_thumbnail)]
    if not keep:
        _cleanup()
    return results


if __name__ == "__main__":
    import sys
    from run_all import report
    report("TEST 8 - RENDER CHAIN", run(keep="--keep" in sys.argv))
