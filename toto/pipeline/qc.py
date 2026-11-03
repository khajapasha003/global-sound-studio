"""
pipeline/qc.py
──────────────
The last check before a video reaches the Telegram review. Everything here is
measured on the finished file with ffmpeg (free), plus the song and frame
checks made earlier in the render.

  FAIL  never sent for review (the job fails with the reason, Retry rebuilds):
        wrong length, no sound
  WARN  sent for review with the warning on top: loudness off, black or frozen
        picture, lyric cuts off the sung time, song unclear or not in the
        channel voice, frames off-model, shots Veo refused
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

from pipeline import assemble


def _ffmpeg_log(final: Path, vf: str | None = None, af: str | None = None) -> str:
    args = ["ffmpeg", "-hide_banner", "-nostats", "-nostdin", "-i", str(final)]
    if vf:
        args += ["-map", "0:v:0", "-vf", vf]
    if af:
        args += ["-map", "0:a:0", "-af", af]
    args += ["-f", "null", "-"]
    return subprocess.run(args, capture_output=True, text=True).stderr


def loudness(final: Path) -> float | None:
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", _ffmpeg_log(final, af="ebur128"))
    return float(m[-1]) if m else None


def picture_problems(final: Path, frozen_seconds: float = 4.0) -> tuple[list, list]:
    """(black spans, frozen spans) from ONE decode of the video (small copy, fast)."""
    log = _ffmpeg_log(final, vf=("scale=320:-2,blackdetect=d=0.5:pic_th=0.97,"
                                 f"freezedetect=n=0.002:d={frozen_seconds}"))
    blacks = [(float(a), float(b)) for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log)]
    starts = [float(x) for x in re.findall(r"freeze_start: ([\d.]+)", log)]
    ends = [float(x) for x in re.findall(r"freeze_end: ([\d.]+)", log)]
    return blacks, list(zip(starts, ends + [float("inf")] * (len(starts) - len(ends))))


def lyric_sync(p: dict, slots: list[dict]) -> tuple[int, int, float]:
    """(lines whose own shot starts within 0.3 s of the line, lines that start a shot, worst error)."""
    timed = (p.get("veo") or {}).get("lines") or (p.get("lyric_timing") or {}).get("lines", [])
    lines = {ln["i"]: ln for ln in timed}
    good = total = 0
    worst = 0.0
    for s in slots:
        ln = lines.get(s.get("line"))
        if not ln or s["start"] == 0.0:
            continue
        total += 1
        err = abs(s["start"] - ln["start"])
        worst = max(worst, err)
        good += err <= 0.3
    return good, total, round(worst, 2)


def check(final: Path, song_seconds: float, p: dict, slots: list[dict],
          shorts: list[Path] | None = None) -> dict:
    from config import SONG_MIN_CLARITY, SONG_MIN_VOICE
    checks = []

    def add(name, status, detail):
        checks.append({"name": name, "status": status, "detail": detail})

    info = assemble.probe(final)
    if not info:
        add("file", "FAIL", "the final video cannot be read")
        return {"overall": "FAIL", "checks": checks}
    off = abs(info["duration"] - song_seconds)
    add("length", "PASS" if off <= 1.0 else "FAIL",
        f"{info['duration']:.1f}s for a {song_seconds:.1f}s song" + ("" if off <= 1.0 else " (mismatch)"))
    add("sound", "PASS" if info["audio"] else "FAIL", "song audio present" if info["audio"] else "no sound")
    add("picture", "PASS" if (info["width"], info["height"]) == (1920, 1080) else "WARN",
        f"{info['width']}x{info['height']}")
    if info["audio"]:
        lufs = loudness(final)
        if lufs is not None:
            add("loudness", "PASS" if -16.5 <= lufs <= -11.5 else "WARN", f"{lufs:.1f} LUFS (target -14)")
    blacks, frozen = picture_problems(final)
    blacks = [b for b in blacks if b[1] - b[0] >= 0.5]
    add("black frames", "WARN" if blacks else "PASS",
        "none" if not blacks else ", ".join(f"{a:.1f}-{b:.1f}s" for a, b in blacks[:4]))
    add("frozen picture", "WARN" if frozen else "PASS",
        "none" if not frozen else ", ".join(f"from {a:.1f}s" for a, _ in frozen[:4]))

    if p.get("veo"):
        good, total, worst = lyric_sync(p, slots)
        if total:
            source = p["veo"].get("timing", "estimate")
            add("lyric sync", "PASS" if good == total else "WARN",
                f"{good}/{total} cuts within 0.3 s of the sung line (worst {worst}s)"
                + ("" if source == "audio" else "; timing ESTIMATED, not heard"))
        r = p.get("veo_report") or {}
        shots = r.get("shots") or 0
        if shots:
            add("animation", "PASS" if not r.get("still") else "WARN",
                f"{r.get('animated', 0)}/{shots} shots animated"
                + (f", {r['still']} still (Veo refused)" if r.get("still") else ""))
        if r.get("frames_off"):
            add("characters", "WARN", f"shots {r['frames_off']} may be off-model even after a redraw")
        elif r.get("frame_scores"):
            scored = [v for v in r["frame_scores"].values() if v is not None]
            if scored:
                add("characters", "PASS", f"{len(scored)} frames checked, lowest {min(scored):g}/10")
    elif p.get("lyric_timing"):
        good, total, worst = lyric_sync(p, slots)
        source = p["lyric_timing"].get("source", "estimate")
        if total:
            add("lyric sync", "PASS" if good == total and source == "audio" else "WARN",
                f"{good}/{total} scene cuts within 0.3 s of the sung line (worst {worst}s)"
                + ("" if source == "audio" else "; timing ESTIMATED, not heard"))
        unmatched = (p.get("lyric_timing") or {}).get("unmatched_lines", [])
        if unmatched:
            add("scene meaning", "WARN",
                f"lines {unmatched[:12]} had no matching scene lyric and used ordered fallback")
        from config import resolved_provider
        provider = resolved_provider("video")
        if provider == "kenburns":
            add("animation", "WARN", "Ken Burns moves the camera only; characters remain still")
            add("characters", "WARN", "Character reference is used, but generated scene images are not independently scored")
        elif provider == "kling":
            add("characters", "WARN", "Character identity is prompt/reference-guided; review every animated clip")

    generation = p.get("generation") or {}
    if generation.get("verified") is False:
        add("lyrics plan", "WARN", "Offline template used; topic, localization, and song fit are unverified")
    image_report = p.get("free_image_report") or {}
    if image_report.get("unverified_scenes"):
        add("scene images", "WARN",
            f"{len(image_report['unverified_scenes'])} free-fallback scene images are unverified")

    if shorts is not None:
        from config import SHORTS_PER_VIDEO
        issues = []
        for index, short in enumerate(shorts, 1):
            short_info = assemble.probe(Path(short))
            if not short_info:
                issues.append(f"Short {index} unreadable")
            elif (short_info["width"], short_info["height"]) != (1080, 1920):
                issues.append(f"Short {index} is {short_info['width']}x{short_info['height']}, not 1080x1920")
            elif not short_info["audio"]:
                issues.append(f"Short {index} has no audio")
            elif short_info["duration"] > 180:
                issues.append(f"Short {index} exceeds 180 seconds")
        if SHORTS_PER_VIDEO > 0 and not shorts:
            issues.append("no Shorts generated")
        add("Shorts format", "FAIL" if issues else "PASS",
            "; ".join(issues) if issues else f"{len(shorts)} portrait Shorts, 1080x1920 with audio")

    sq = p.get("song_qc") or {}
    if sq.get("checked"):
        bad = sq["clarity"] < SONG_MIN_CLARITY or (sq.get("voice") is not None and sq["voice"] < SONG_MIN_VOICE)
        from pipeline.songqc import summary
        add("song", "WARN" if bad else "PASS", summary(sq)
            + (f" — {'; '.join(sq.get('problems') or [])[:200]}" if bad and sq.get("problems") else ""))
    elif sq:
        add("song", "WARN", (sq.get("problems") or ["song not checked"])[0])

    statuses = {c["status"] for c in checks}
    overall = "FAIL" if "FAIL" in statuses else "WARN" if "WARN" in statuses else "PASS"
    return {"overall": overall, "checks": checks}


def report_text(q: dict) -> str:
    icon = {"PASS": "✅", "WARN": "⚠️", "FAIL": "❌"}
    lines = [f"{icon[q['overall']]} Quality check: {q['overall']}"]
    for c in q.get("checks", []):
        lines.append(f"{icon[c['status']]} {c['name']}: {c['detail']}")
    return "\n".join(lines)
