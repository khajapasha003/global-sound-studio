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

from config import OUTPUT, CONTACT_EMAIL, LANGUAGES, resolved_provider
from app import db

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SONG_NAMES = ("song.wav", "song.mp3")

Progress = Callable[[int, str], None]


class NeedsInput(Exception):
    """The render cannot continue until the operator does something (e.g. uploads the song)."""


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
        progress(3, f"Writing lyrics + scene plan ({LANGUAGES[v['lang']]['name']})")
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
    p, job, v = plan(video_id, progress)
    lang = v["lang"]

    # ---------- 2. SONG (Suno has no public API) ----------
    song = song_file(job)
    if song is None and resolved_provider("song") == "lyria":
        song = _lyria_song(p, job, lang, progress)
    if song is None:
        db.set_stage(video_id, "song_pending")
        raise NeedsInput("Song missing. Copy the lyrics and style into Suno, then upload "
                         "the WAV on this video and press Render again.")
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

    if resolved_provider("video") == "veo":
        # ---------- 4-5. ONE ANIMATED SHOT PER LYRIC LINE (Veo) ----------
        from pipeline import shots as shot_step
        slots, clips, frames, report = shot_step.build(
            p, song, float(analysis["duration"]), job, progress, save=lambda: _save(job, p))
        db.set_stage(video_id, "images_done")
        db.set_stage(video_id, "clips_done")
        planned = sum(int(n) for n in p["veo"]["lengths"].values())
        from config import VEO_PRICE_PER_SEC, IMAGE_PRICE, SONG_PRICE
        report["cost_usd"] = round(planned * VEO_PRICE_PER_SEC + len(p["veo"]["shots"]) * IMAGE_PRICE
                                   + (SONG_PRICE if resolved_provider("song") == "lyria" else 0), 2)
        p["veo_report"] = report
        p["slots"] = slots
        _save(job, p)
        hero_image = frames[shot_step.SPIKE_ID]
        sections = {ln["i"]: ln["section"] for ln in p["veo"]["lines"]}
        hero_slots = [s for s in slots if "chorus" in sections.get(s.get("line"), "")]
    else:
        # ---------- 4. IMAGES (Leonardo, skips scenes already on disk) ----------
        from pipeline import images
        progress(20, f"Generating {len(p['scenes'])} scene images ({resolved_provider('image')})")
        imgs = images.generate_all(p["scenes"], job / "images", on_scene=lambda done, total:
                                   progress(20 + 25 * done // total, f"Scene image {done}/{total}"))
        db.set_stage(video_id, "images_done")

        # ---------- 5. CLIPS (Kling, skips clips already on disk) ----------
        if resolved_provider("video") == "kling":
            from pipeline import video as video_step
            progress(45, "Animating clips (Kling)")
        else:
            from pipeline import kenburns as video_step
            progress(45, "Animating clips (camera moves on the server)")
        clips = video_step.animate_all(p["scenes"], imgs, job / "clips", on_clip=lambda done, total:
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
    final = assemble.build(slots, clips, song, job / "final.mp4", job / "work")

    progress(88, "Thumbnail")
    thumb = thumbnail.build(hero_image, p["title"].split("|")[0].strip(),
                            f"{LANGUAGES[lang]['name']} Song", job / "thumbnail.jpg")

    progress(92, "Cutting shorts")
    picks = hero_slots[:1] + slots[2:4]
    shorts = []
    for i, s in enumerate(picks[:3], 1):
        shorts.append(assemble.make_short(final, max(0, s["start"] - 6), 30,
                                          job / f"short_{i}.mp4"))
    with db.connect() as c:
        for i, sh in enumerate(shorts, 1):
            c.execute("INSERT INTO shorts (video_id, idx, path) VALUES (?,?,?) "
                      "ON CONFLICT(video_id, idx) DO UPDATE SET path=excluded.path",
                      (video_id, i, media_path(sh)))

    db.update_video(video_id, video_path=media_path(final), thumb_path=media_path(thumb), error="")
    db.set_stage(video_id, "assembled")

    # ---------- 8. REVIEW (app/run_job.py sends it to Telegram) ----------
    db.set_stage(video_id, "awaiting_approval")
    progress(100, "Rendered. Waiting for your approval in Telegram or the dashboard.")
    return {"video_path": media_path(final), "thumb_path": media_path(thumb),
            "shorts": len(shorts)}


# Lyria pronounces these well; others (Telugu, Tamil) come out accented, so
# the operator should listen before approving.
LYRIA_STRONG_LANGS = {"en", "hi"}


def _lyria_song(p: dict, job: Path, lang: str, progress: Progress) -> Path:
    from pipeline import gemini
    progress(6, "Generating the song with Lyria")
    if lang not in LYRIA_STRONG_LANGS:
        print(f"   [WARN] Lyria is not tuned for {LANGUAGES[lang]['name']} vocals; "
              "listen carefully, or upload a Suno song instead.")
    prompt = (f"A children's song for 3-5 year olds. Style: {p['suno_style']}. "
              f"Sing these exact lyrics, in this order, with the section tags as structure:\n\n"
              f"{p['lyrics']}")
    return gemini.song(prompt, job / "song.mp3")


def publish(video_id: int, progress: Progress) -> dict:
    """Upload an approved video (and its shorts) to YouTube, scheduled at publish_at."""
    from pipeline import upload as yt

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
    if not yt.token_path_for(v["lang"]).exists():
        raise NeedsInput(f"YouTube is not authorised for {LANGUAGES[v['lang']]['channel']}. "
                         "Upload the token file under Integrations first.")

    job = job_dir_for(v)
    p = _load(job)
    final = OUTPUT / v["video_path"]
    thumb = OUTPUT / v["thumb_path"] if v.get("thumb_path") else None
    desc = p["description"] + f"\n\nFor business enquiries: {CONTACT_EMAIL}"

    progress(10, f"Uploading to {LANGUAGES[v['lang']]['channel']}")
    yt_id = yt.upload(final, p["youtube_title"], desc, p["tags"], when, thumb, None, lang=v["lang"])
    db.update_video(video_id, youtube_id=yt_id)

    with db.connect() as c:
        shorts = [dict(r) for r in c.execute(
            "SELECT * FROM shorts WHERE video_id=? AND (youtube_id IS NULL OR youtube_id='') "
            "ORDER BY idx", (video_id,))]
    for n, sh in enumerate(shorts, 1):
        progress(50 + n * 10, f"Uploading short {sh['idx']}")
        at = when + dt.timedelta(days=sh["idx"] * 2, hours=10, minutes=30)
        sid = yt.upload(OUTPUT / sh["path"], f"{p['title']} #shorts #kidssongs", desc,
                        p["tags"] + ["shorts"], at, lang=v["lang"])
        with db.connect() as c:
            c.execute("UPDATE shorts SET youtube_id=?, publish_at=? WHERE id=?",
                      (sid, at.isoformat(), sh["id"]))

    db.set_stage(video_id, "scheduled")
    db.log(f"Video {video_id} uploaded as {yt_id}, scheduled {when.isoformat()}.",
           stage="scheduled", lang=v["lang"], song_id=v["song_id"])
    progress(100, f"Uploaded: https://youtu.be/{yt_id}, live {when.isoformat()}.")
    return {"youtube_id": yt_id, "shorts": len(shorts)}
