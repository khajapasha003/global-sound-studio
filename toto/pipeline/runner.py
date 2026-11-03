"""
pipeline/runner.py
──────────────────
The same production steps as main.py, driven from the dashboard instead of the
command line, so the whole render happens on the server.

  render(video_id)   plan -> (wait for Suno song) -> timing -> images -> clips
                     -> assemble -> thumbnail -> shorts -> awaiting_approval
  publish(video_id)  approved video + shorts -> YouTube, scheduled at publish_at

Every step updates the video's stage in the database, and every step that has
already produced its files is skipped on a re-run, so a failed render can be
retried without paying Leonardo / Kling again for the scenes that succeeded.

`progress(percent, message)` is called as the work moves along; the job runner
stores it so the dashboard can show it.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path
from typing import Callable

import config
from config import OUTPUT, CONTACT_EMAIL, LANGUAGES, SONG_PRICE, resolved_provider
from app import db

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SONG_NAMES = ("song.wav", "song.mp3")

Progress = Callable[[int, str], None]


class NeedsInput(Exception):
    """The render cannot continue until the operator does something (e.g. uploads the song)."""


class BudgetReached(RuntimeError):
    """This month's Gemini budget would be passed; nothing more is spent."""


def song_mode() -> str:
    """'lyria' (automatic songs) or 'manual' (Suno upload). Telegram /songs overrides toto.env."""
    if config.FREE_ONLY:
        return "manual"
    override = db.get_config("song_mode", "").strip().lower()
    if override in ("lyria", "auto", "free"):
        return "lyria"
    if override in ("manual", "suno"):
        return "manual"
    provider = resolved_provider("song")
    if provider in ("lyria", "manual"):
        return provider
    if video_mode() in ("kenburns", "free"):
        return "lyria"
    return "lyria"


def video_mode() -> str:
    """'kenburns' (free camera moves) or 'veo' (AI video). Telegram /video overrides toto.env."""
    if config.FREE_ONLY:
        return "kenburns"
    override = db.get_config("video_mode", "")
    return override if override in ("kenburns", "veo", "kling") else resolved_provider("video")


def _guard(usd: float):
    from app import spend
    ok, why = spend.can_continue(usd)
    if not ok:
        raise BudgetReached(why)


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", (s or "").lower()).strip("_")[:40]


def job_dir_for(video: dict) -> Path:
    if video.get("job_dir"):
        return Path(video["job_dir"])
    return OUTPUT / f"{slug(video['slug'])}_{video['lang']}"


def song_file(job: Path) -> Path | None:
    for name in SONG_NAMES:
        if (job / name).exists():
            return job / name
    return None


def short_windows(slots: list[dict], duration: float, hero_slots: list[dict],
                  sections: dict | None = None, n: int = 3, length: float = 30.0) -> list[dict]:
    """Where the Shorts are cut: up to n windows of `length` s that do NOT overlap,
    so each Short shows a different part of the song. The first chorus comes first
    (the hook), then the start of each other part, then evenly spaced moments."""
    length = min(length, duration)
    last = max(0.0, duration - length)
    prefs = [(s["start"] - 1.0, "Chorus") for s in hero_slots[:1]]
    seen = set()
    for s in slots:
        sec = (sections or {}).get(s.get("line"), "")
        if sec and sec not in seen:
            seen.add(sec)
            prefs.append((s["start"] - 1.0, sec.strip().title()))
    prefs += [(last * k / 12, "") for k in range(13)]
    picks: list[tuple[float, str]] = []
    for start, label in prefs:
        start = round(min(max(0.0, start), last), 2)
        if len(picks) < n and all(abs(start - a) >= length - 0.01 for a, _ in picks):
            picks.append((start, label))
    if len(picks) < n and last > 0:              # song too short for n separate parts
        picks = [(round(last * k / (n - 1), 2), "") for k in range(n)]
    out, used = [], set()
    for i, (start, label) in enumerate(picks[:n], 1):
        label = label or f"Part {i}"
        if label in used:
            label = f"{label} {i}"
        used.add(label)
        out.append({"idx": i, "start": start, "length": round(length, 2), "label": label})
    return out


def short_title(base: str, label: str) -> str:
    tail = " #shorts #kidssongs"
    return f"{base.split('|')[0].strip()[:100 - len(tail) - len(label) - 3]} - {label}{tail}"


def media_path(p: Path) -> str:
    """Path relative to OUTPUT - what /api/media/<path> serves."""
    return str(Path(p).resolve().relative_to(OUTPUT.resolve()))


def _save(job: Path, plan: dict):
    (job / "job.json").write_text(json.dumps(plan, indent=2, default=str, ensure_ascii=False),
                                  encoding="utf-8")


def _load(job: Path) -> dict:
    return json.loads((job / "job.json").read_text(encoding="utf-8"))


def plan(video_id: int, progress: Progress, scenes: int = 11) -> tuple[dict, Path, dict]:
    """Step 1: lyrics + scene plan. Costs one AI call (Gemini or Claude), only the first time."""
    v = db.get_video(video_id)
    if v is None:
        raise LookupError(f"video {video_id} not found")
    job = job_dir_for(v)
    job.mkdir(parents=True, exist_ok=True)
    if not v.get("job_dir"):
        db.update_video(video_id, job_dir=str(job))

    if (job / "job.json").exists():
        p = _load(job)
    else:
        from pipeline import lyrics
        progress(3, f"Writing lyrics + scene plan ({config.lang(v['lang'])['name']})")
        p = lyrics.generate(v["topic"], scenes, v["lang"])
        p["lang"] = v["lang"]
        _save(job, p)
        db.update_video(video_id, title=p.get("youtube_title") or p.get("title", ""),
                        description=p.get("description", ""), tags=p.get("tags", []))
        db.log(f"Plan written for video {video_id}: {p.get('title')}", stage="planned",
               lang=v["lang"], song_id=v["song_id"])

    (job / "lyrics.txt").write_text(p["lyrics"], encoding="utf-8")
    (job / "suno_style.txt").write_text(p["suno_style"], encoding="utf-8")
    return p, job, v


def render(video_id: int, progress: Progress) -> dict:
    from app import spend
    from pipeline import gemini
    # every paid Gemini call of this render goes into the spend ledger
    gemini.on_spend = lambda kind, units, usd, note="": spend.record(kind, units, usd, video_id, note)
    _guard(0.0)
    p, job, v = plan(video_id, progress)
    lang = v["lang"]

    # ---------- 2. SONG: Lyria, checked before anything else is paid for ----------
    from pipeline import songqc
    song = song_file(job)
    if song is None and song_mode() == "lyria":
        _guard(SONG_PRICE)
        song, p["song_qc"] = songqc.make_song(p, job, lang, progress)
        _save(job, p)
    if song is None:
        db.set_stage(video_id, "song_pending")
        raise NeedsInput("Song missing. Copy the lyrics and style into Suno, then upload "
                         "the WAV on this video and press Render again.")
    if "song_qc" not in p:                      # an uploaded (Suno) song: checked, never replaced
        progress(9, "Checking the song")
        p["song_qc"] = songqc.check_only(song, p["lyrics"], lang, job / "work")
        _save(job, p)
    db.set_stage(video_id, "song_ready")

    # ---------- 3. TIMING ----------
    from pipeline import timing
    progress(10, "Analysing song timing")
    analysis = timing.analyse(str(song))
    slots = timing.build_slots(analysis, p["scenes"])
    p["analysis"] = {k: val for k, val in analysis.items() if k != "energy"}
    p["slots"] = slots
    _save(job, p)
    db.update_video(video_id, duration_sec=float(analysis.get("duration", 0)))
    db.set_stage(video_id, "timed")

    if video_mode() == "veo":
        # ---------- 4-5. ONE ANIMATED SHOT PER LYRIC LINE (Veo) ----------
        from pipeline import shots as shot_step
        slots, clips, frames, report = shot_step.build(
            p, song, float(analysis["duration"]), job / "shots_v2", progress, save=lambda: _save(job, p),
            guard=_guard)
        db.set_stage(video_id, "images_done")
        db.set_stage(video_id, "clips_done")
        p["veo_report"] = report
        p["slots"] = slots
        _save(job, p)
        sections = {ln["i"]: ln["section"] for ln in p["veo"]["lines"]}
        hero_slots = [s for s in slots if "chorus" in sections.get(s.get("line"), "")]
        # thumbnail: this song's own chorus shot (the shared close-up would make every
        # thumbnail look the same)
        hero_id = hero_slots[0]["scene_id"] if hero_slots else next(
            (s["scene_id"] for s in slots if s["scene_id"] != shot_step.SPIKE_ID), shot_step.SPIKE_ID)
        hero_image = frames[hero_id]
    else:
        from pipeline import shots as lyric_shots
        p.pop("veo", None)
        p.pop("veo_report", None)
        progress(12, "Aligning scene cuts to sung lyrics")
        lyric_lines = lyric_shots.lyric_lines(p["lyrics"])
        timed_lines, timing_source = lyric_shots.align(song, lyric_lines, float(analysis["duration"]),
                                                        job / "work")
        slots = timing.build_lyric_slots(timed_lines, p["scenes"], float(analysis["duration"]))
        unmatched_lines = [s["line"] for s in slots if s.get("line") is not None
                           and not s.get("lyric_match")]
        p["lyric_timing"] = {"source": timing_source, "lines": timed_lines,
                             "unmatched_lines": unmatched_lines}
        p["slots"] = slots
        _save(job, p)

        # ---------- 4. IMAGES (Leonardo, skips scenes already on disk) ----------
        from pipeline import images
        progress(20, f"Generating {len(p['scenes'])} scene images ({resolved_provider('image')})")
        imgs = images.generate_all(p["scenes"], job / "images_v2", on_scene=lambda done, total:
                                   progress(20 + 25 * done // total, f"Scene image {done}/{total}"))
        free_report = job / "images_v2" / "_free_generation.json"
        if config.FREE_ONLY and free_report.exists():
            p["free_image_report"] = json.loads(free_report.read_text(encoding="utf-8"))
            _save(job, p)
        else:
            p.pop("free_image_report", None)
        db.set_stage(video_id, "images_done")

        # ---------- 5. CLIPS (Kling, skips clips already on disk) ----------
        if resolved_provider("video") == "kling":
            from pipeline import video as video_step
            progress(45, "Animating clips (Kling)")
        else:
            from pipeline import kenburns as video_step
            progress(45, "Animating clips (camera moves on the server)")
        clips = video_step.animate_all(p["scenes"], imgs, job / "clips_v2", on_clip=lambda done, total:
                                       progress(45 + 30 * done // total, f"Clip {done}/{total}"))
        db.set_stage(video_id, "clips_done")
        hero = next((s for s in p["scenes"] if s.get("role") == "chorus_hero"), None)
        if hero is None:
            raise RuntimeError("The plan has no chorus_hero scene - delete job.json and render again.")
        hero_image = imgs[hero["id"]]
        hero_slots = [s for s in slots if s["scene_id"] == hero["id"]]

    # ---------- 6-7. ASSEMBLE + THUMBNAIL + SHORTS ----------
    from pipeline import assemble, thumbnail
    progress(75, "Assembling final video")
    final = assemble.build(slots, clips, song, job / "final_v2.mp4", job / "work_v2")

    progress(88, "Thumbnail")
    thumb = thumbnail.build(hero_image, p["title"].split("|")[0].strip(),
                            f"{config.lang(lang)['name']} Song", job / "thumbnail_v2.jpg")

    progress(92, "Cutting shorts")
    sections = ({ln["i"]: ln["section"] for ln in p["veo"]["lines"]} if p.get("veo") else None)
    windows = short_windows(slots, assemble.probe(final)["duration"], hero_slots, sections,
                            n=config.SHORTS_PER_VIDEO)
    shorts = []
    for i, w in enumerate(windows, 1):
        progress(92 + min(i, 3), f"Cutting short {i}/{len(windows)}")
        shorts.append(assemble.make_short(final, w["start"], w["length"],
                                          job / f"short_v2_{w['idx']}_{int(w['start'])}s.mp4"))
    p["shorts"] = windows
    _save(job, p)
    with db.connect() as c:
        for w, sh in zip(windows, shorts):
            c.execute("INSERT INTO shorts (video_id, idx, path) VALUES (?,?,?) "
                      "ON CONFLICT(video_id, idx) DO UPDATE SET path=excluded.path",
                      (video_id, w["idx"], media_path(sh)))
        c.execute("DELETE FROM shorts WHERE video_id=? AND idx>?", (video_id, len(shorts)))

    # ---------- QUALITY GATE: a broken video never reaches the review ----------
    from pipeline import qc
    progress(96, "Quality check")
    q = qc.check(final, float(analysis["duration"]), p, slots, shorts)
    q["cost_usd"] = spend.video_total(video_id)
    p["qc"] = q
    if p.get("veo_report") is not None:
        p["veo_report"]["cost_usd"] = q["cost_usd"]
    _save(job, p)
    if q["overall"] == "FAIL":
        for f in [final, *job.glob("short_v2_*.mp4"), *job.glob("short_v2_*.mp4.json")]:
            f.unlink(missing_ok=True)           # Retry rebuilds them from a good final
        raise RuntimeError("Quality check failed: " + "; ".join(
            c["detail"] for c in q["checks"] if c["status"] == "FAIL"))

    db.update_video(video_id, video_path=media_path(final), thumb_path=media_path(thumb), error="")
    db.set_stage(video_id, "assembled")

    # ---------- 8. REVIEW (app/run_job.py sends it to Telegram) ----------
    db.set_stage(video_id, "awaiting_approval")
    progress(100, "Rendered. Waiting for your approval in Telegram or the dashboard.")
    return {"video_path": media_path(final), "thumb_path": media_path(thumb),
            "shorts": len(shorts), "quality": q["overall"]}


def publish(video_id: int, progress: Progress) -> dict:
    """An approved video and its Shorts, scheduled: the video at publish_at, each
    Short at its own free time after it. With an audited YouTube API project the
    server uploads them; without one (YouTube would lock them Private) it returns
    the pack for the operator to upload in YouTube Studio (app/run_job.py sends it)."""
    from app import autopilot

    v = db.get_video(video_id)
    if v is None:
        raise LookupError(f"video {video_id} not found")
    if v["stage"] != "approved":
        raise RuntimeError(f"Only approved videos can be uploaded (this one is '{v['stage']}').")
    if not v.get("publish_at"):
        raise RuntimeError("Set a publish date first.")
    when = dt.datetime.fromisoformat(v["publish_at"])
    if when <= dt.datetime.now(IST):
        raise RuntimeError("The publish time is in the past; YouTube would publish immediately.")

    job = job_dir_for(v)
    p = _load(job)
    final = OUTPUT / v["video_path"]
    thumb = OUTPUT / v["thumb_path"] if v.get("thumb_path") else None
    desc = p["description"] + f"\n\nFor business enquiries: {CONTACT_EMAIL}"
    labels = {w["idx"]: w["label"] for w in p.get("shorts") or []}

    # every Short gets its own time once; a retry keeps the times already given
    with db.connect() as c:
        shorts = [dict(r) for r in c.execute("SELECT * FROM shorts WHERE video_id=? ORDER BY idx",
                                             (video_id,))]
    need = [sh for sh in shorts if not sh.get("publish_at")]
    for sh, at in zip(need, autopilot.short_slots(when, len(need))):
        sh["publish_at"] = at.isoformat()
        with db.connect() as c:
            c.execute("UPDATE shorts SET publish_at=? WHERE id=?", (sh["publish_at"], sh["id"]))
    for sh in shorts:
        sh["title"] = short_title(p["title"], labels.get(sh["idx"], f"Part {sh['idx']}"))

    if not config.YOUTUBE_API_AUDITED:
        db.set_stage(video_id, "scheduled")
        db.log(f"Video {video_id} ready for upload in YouTube Studio, scheduled {when.isoformat()} "
               "(API project not audited).", stage="scheduled", lang=v["lang"], song_id=v["song_id"])
        progress(100, "Sent to Telegram for upload in YouTube Studio.")
        return {"manual": True, "when": when.isoformat(), "title": p["youtube_title"],
                "description": desc, "tags": p["tags"],
                "video": media_path(final), "thumb": media_path(thumb) if thumb else "",
                "shorts": [{"idx": sh["idx"], "title": sh["title"], "path": sh["path"],
                            "at": sh["publish_at"]} for sh in shorts]}

    from pipeline import upload as yt
    from config import ALL_LANGUAGES
    ch_name = ALL_LANGUAGES.get(v["lang"], {}).get("channel", "Toto & Mimi")
    if not yt.token_path_for(v["lang"]).exists():
        raise NeedsInput(f"YouTube is not authorised for {ch_name}. "
                         "Upload the token file under Integrations first.")
    yt_id = v.get("youtube_id") or ""
    if not yt_id:                           # a retry after a failed Short never uploads the video twice
        progress(10, f"Uploading to {ch_name}")
        yt_id = yt.upload(final, p["youtube_title"], desc, p["tags"], when, thumb, None, lang=v["lang"])
        db.update_video(video_id, youtube_id=yt_id)
    short_desc = f"Full song: https://youtu.be/{yt_id}\n\n{desc}"
    for n, sh in enumerate([sh for sh in shorts if not sh.get("youtube_id")], 1):
        progress(50 + n * 10, f"Uploading short {sh['idx']}")
        at = dt.datetime.fromisoformat(sh["publish_at"])
        sid = yt.upload(OUTPUT / sh["path"], sh["title"], short_desc, p["tags"] + ["shorts"], at,
                        lang=v["lang"])
        with db.connect() as c:
            c.execute("UPDATE shorts SET youtube_id=? WHERE id=?", (sid, sh["id"]))

        # Optional Instagram Reels cross-posting if credentials configured
        try:
            from app import instagram
            if instagram.check_config(v["lang"]).get("ready"):
                sh_rel = media_path(OUTPUT / sh["path"])
                sh_url = f"https://totomimi.com/media/{sh_rel}"
                ig_cap = instagram.caption_for(sh["title"], v["lang"], p["tags"])
                instagram.publish_reel(v["lang"], sh_url, ig_cap, video_id)
                db.log(f"Short #{sh['idx']} auto-syndicated to Instagram Reels", level="info", lang=v["lang"])
        except Exception as ig_err:
            print(f"   Instagram syndication skipped: {ig_err}")

    db.set_stage(video_id, "scheduled")
    db.log(f"Video {video_id} uploaded as {yt_id}, scheduled {when.isoformat()}.",
           stage="scheduled", lang=v["lang"], song_id=v["song_id"])
    progress(100, f"Uploaded: https://youtu.be/{yt_id}, live {when.isoformat()}.")
    return {"youtube_id": yt_id, "shorts": len(shorts)}
