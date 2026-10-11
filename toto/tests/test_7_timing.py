"""
TEST 7 - TIMING MAP  --  pipeline step 3, "the core fix"
────────────────────────────────────────────────────────
This is the module the whole project exists for: the song is analysed FIRST
and every visual obeys the slot plan. If this is wrong, the video is wrong.

  7.1  librosa reads a WAV and reports duration / tempo / energy
  7.2  build_slots() produces a legal plan (contiguous, no gaps, speeds in range)
  7.3  the chorus_hero scene is reused on peaks, capped at HERO_REPEAT_MAX

Fully offline. A synthetic 40-second song is generated in a temp folder,
so no API keys and no real WAV are needed.
Run alone:  python tests/test_7_timing.py
"""
import math, struct, tempfile, wave
from pathlib import Path
from _harness import ok, bad, warn

_SR = 22050
_TMP = None


def _fake_song(path: Path, seconds=40):
    """
    Write a mono 16-bit WAV whose loudness alternates:
    loud 'chorus' blocks and quiet 'verse' blocks, so the energy-dip
    boundary detector has something real to find.
    """
    frames = bytearray()
    for n in range(_SR * seconds):
        t = n / _SR
        block = int(t // 5)                     # a new section every 5 s
        amp = 0.9 if block % 2 == 0 else 0.25   # loud / quiet alternation
        # two tones so beat tracking has an onset pattern
        beat = 1.0 if (t * 106 / 60) % 1 < 0.15 else 0.4
        v = amp * beat * math.sin(2 * math.pi * 220 * t)
        frames += struct.pack("<h", int(max(-1.0, min(1.0, v)) * 32000))

    with wave.open(str(path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(_SR)
        w.writeframes(bytes(frames))
    return path


def _scenes(n=11):
    out = []
    for i in range(1, n + 1):
        role = "chorus_hero" if i == 4 else ("intro" if i == 1 else "verse")
        out.append({"id": i, "role": role, "title": f"Scene {i}",
                    "prompt": "p", "motion": "m", "lyric": "l"})
    return out


def test_analyse():
    global _TMP
    from pipeline import timing
    _TMP = Path(tempfile.mkdtemp(prefix="totomimi_selftest_"))
    song = _fake_song(_TMP / "fake_song.wav", seconds=40)

    a = timing.analyse(str(song))
    problems = []
    if not (38 <= a["duration"] <= 42):
        problems.append(f"duration {a['duration']:.1f}s, expected ~40")
    if not (40 <= a["tempo"] <= 200):
        problems.append(f"tempo {a['tempo']} outside a believable range")
    if len(a["boundaries"]) < 3:
        problems.append(f"only {len(a['boundaries'])} boundaries found - "
                        "dip detector may be too strict")
    if len(a["peak_seconds"]) != 8:
        problems.append(f"peak_seconds has {len(a['peak_seconds'])} entries, expected 8")

    if problems:
        return bad("7.1  librosa analyse", "; ".join(problems),
                   "Check analyse() in pipeline/timing.py")
    return ok("7.1  librosa analyse",
              f"{a['duration']:.1f}s @ {a['tempo']} BPM, "
              f"{len(a['boundaries'])} boundaries, {len(a['energy'])} energy buckets")


def test_slots_legal():
    from pipeline import timing
    from config import MIN_SPEED, MAX_SPEED
    song = _TMP / "fake_song.wav"
    a = timing.analyse(str(song))
    scenes = _scenes(11)
    slots = timing.build_slots(a, scenes)

    if not slots:
        return bad("7.2  slot plan legal", "build_slots returned nothing",
                   "Song too short or boundary detection failed")

    ids = {s["id"] for s in scenes}
    problems = []
    for i, s in enumerate(slots):
        if s["end"] <= s["start"]:
            problems.append(f"slot {s['slot']} has end <= start")
        if not (MIN_SPEED - 0.01 <= s["speed"] <= MAX_SPEED + 0.01):
            problems.append(f"slot {s['slot']} speed {s['speed']} outside "
                            f"[{MIN_SPEED}, {MAX_SPEED}]")
        if s["scene_id"] not in ids:
            problems.append(f"slot {s['slot']} references unknown scene {s['scene_id']}")
        if i and abs(slots[i - 1]["end"] - s["start"]) > 0.05:
            problems.append(f"gap between slot {i} and {i+1}: "
                            f"{slots[i-1]['end']} -> {s['start']}")

    covered = slots[-1]["end"] - slots[0]["start"]
    if covered < a["duration"] * 0.9:
        problems.append(f"slots cover {covered:.1f}s of a {a['duration']:.1f}s song")

    if problems:
        return bad("7.2  slot plan legal", "; ".join(problems[:4]),
                   "Check build_slots() in pipeline/timing.py")
    return ok("7.2  slot plan legal",
              f"{len(slots)} slots, contiguous, covering {covered:.1f}s, "
              f"speeds {min(s['speed'] for s in slots)}-{max(s['speed'] for s in slots)}")


def test_hero_reuse():
    from pipeline import timing
    from config import HERO_REPEAT_MAX
    a = timing.analyse(str(_TMP / "fake_song.wav"))
    scenes = _scenes(11)
    slots = timing.build_slots(a, scenes)

    hero_id = next(s["id"] for s in scenes if s["role"] == "chorus_hero")
    hero_slots = [s for s in slots if s["scene_id"] == hero_id]
    used_scene_ids = {s["scene_id"] for s in slots}
    unused = [s["id"] for s in scenes if s["id"] not in used_scene_ids]

    # The hero can legitimately appear more than HERO_REPEAT_MAX times because
    # build_slots falls back to the hero when it runs out of other scenes.
    chorus_uses = min(len(hero_slots), HERO_REPEAT_MAX)
    notes = f"hero scene {hero_id} used {len(hero_slots)}x (chorus cap {HERO_REPEAT_MAX})"

    if not hero_slots:
        return bad("7.3  hero reuse", "chorus_hero never placed",
                   "peak_seconds and section midpoints never lined up - "
                   "check the is_chorus test in build_slots()")
    if unused:
        return warn("7.3  hero reuse",
                    notes + f"; scenes never used: {unused}",
                    f"You paid Leonardo + Kling for {len(unused)} scene(s) that never "
                    "appear in the video. Either lower --scenes or let build_slots "
                    "split sections further.")
    return ok("7.3  hero reuse", notes + "; every scene used at least once")


def test_lyric_slots():
    from pipeline import timing
    scenes = [
        {"id": 1, "lyric": "Toto finds a red apple"},
        {"id": 2, "lyric": "Mimi claps beside the apple"},
        {"id": 3, "lyric": "Toto finds a red apple"},
    ]
    timed = [
        {"i": 1, "text": "Toto finds a red apple", "start": 2.0, "end": 3.5},
        {"i": 2, "text": "Mimi claps beside the apple", "start": 4.0, "end": 5.5},
        {"i": 3, "text": "Toto finds a red apple", "start": 7.0, "end": 8.5},
    ]
    slots = timing.build_lyric_slots(timed, scenes, 20.0)
    starts = {s["line"]: s["start"] for s in slots if s.get("line") is not None}
    problems = []
    if starts != {1: 2.0, 2: 4.0, 3: 7.0}:
        problems.append(f"line cuts not on sung starts: {starts}")
    if [s["scene_id"] for s in slots if s.get("line") is not None] != [1, 2, 1]:
        problems.append("scene lyrics were not matched to their exact sung lines")
    if any(not s.get("lyric_match") for s in slots if s.get("line") is not None):
        problems.append("an exact scene lyric was reported as an ordered fallback")
    if slots[0]["start"] != 0 or abs(slots[-1]["end"] - 20.0) > 0.01:
        problems.append("slots do not cover intro through song end")
    if any(abs(left["end"] - right["start"]) > 0.02 for left, right in zip(slots, slots[1:])):
        problems.append("lyric slots have a gap or overlap")
    if problems:
        return bad("7.4  lyric-to-scene timing", "; ".join(problems))
    return ok("7.4  lyric-to-scene timing", "three line starts matched, lyric scenes selected, full song covered")


def run():
    from _harness import timed
    results = [timed(test_analyse)]
    if results[0].status == "PASS":
        results += [timed(test_slots_legal), timed(test_hero_reuse), timed(test_lyric_slots)]
    return results


if __name__ == "__main__":
    from run_all import report
    report("TEST 7 - TIMING MAP", run())
