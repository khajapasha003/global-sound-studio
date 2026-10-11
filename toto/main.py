"""
Toto & Mimi production bot - orchestrator.

  python main.py --topic "counting mangoes 1 to 10" --publish "2026-08-15 06:30"
  python main.py --resume colors_song           # continue a stopped run
  python main.py --topic "..." --dry-run        # plan only, no API spend

Flow:
  lyrics -> song -> TIMING MAP -> images -> clips -> assemble
         -> thumbnail -> shorts -> APPROVAL GATE -> schedule
"""
import argparse, json, datetime as dt, re, sys
from pathlib import Path

from config import OUTPUT, CONTACT_EMAIL, LANGUAGES, DEFAULT_LANG
from pipeline import lyrics, timing, images, video, assemble, thumbnail, approval, upload


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def slug(s):
    return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40]


def parse_publish_time(value: str) -> dt.datetime:
    """
    Parse --publish as IST and refuse anything in the past.

    YouTube treats a publishAt that has already passed as "publish now", so a
    typo in the year silently makes a video go live immediately instead of on
    the schedule. Fail loudly instead.
    """
    try:
        when = dt.datetime.strptime(value, "%Y-%m-%d %H:%M").replace(tzinfo=IST)
    except ValueError:
        raise ValueError(
            f"--publish {value!r} is not valid. Use IST like: 2026-08-15 06:30")
    if when <= dt.datetime.now(IST):
        raise ValueError(
            f"--publish {value} IST is in the past. YouTube would publish the "
            "video immediately instead of scheduling it.")
    return when


def save(job, data):
    # ensure_ascii=False keeps Telugu/Tamil/Devanagari readable in the file,
    # and encoding="utf-8" stops Windows' cp1252 default from raising on it
    (job / "job.json").write_text(
        json.dumps(data, indent=2, default=str, ensure_ascii=False),
        encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--topic")
    ap.add_argument("--resume")
    ap.add_argument("--publish", help="YYYY-MM-DD HH:MM (IST)")
    ap.add_argument("--song", help="path to Suno .wav (skips song step)")
    ap.add_argument("--playlist", default=None)
    ap.add_argument("--scenes", type=int, default=11)
    ap.add_argument("--lang", default=DEFAULT_LANG, choices=list(LANGUAGES),
                    help="which language/channel to produce for "
                         f"(default {DEFAULT_LANG})")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()

    # Validate the schedule BEFORE spending any money. This used to be parsed
    # at step 9, so a typo in the date was only discovered after ~700 rupees of
    # Leonardo and Kling credits had already been burned.
    if a.publish:
        try:
            parse_publish_time(a.publish)
        except ValueError as e:
            sys.exit(f"ERROR: {e}")

    # ---------- 1. PLAN ----------
    if a.resume:
        job = OUTPUT / a.resume
        if not (job / "job.json").exists():
            sys.exit(f"ERROR: no job.json in {job} - check the --resume name")
        plan = json.loads((job / "job.json").read_text(encoding="utf-8"))
        # the language belongs to the job, not to the command line
        lang_code = plan.get("lang", DEFAULT_LANG)
        print(f"Resuming {a.resume} ({LANGUAGES[lang_code]['name']})")
    else:
        if not a.topic:
            sys.exit("--topic or --resume required")
        lang_code = a.lang
        print(f"1. Writing lyrics + scene plan ({LANGUAGES[lang_code]['name']})...")
        plan = lyrics.generate(a.topic, a.scenes, lang_code)
        # one folder per language, so the four versions never overwrite each other
        job = OUTPUT / f"{slug(plan['title'])}_{lang_code}"
        job.mkdir(parents=True, exist_ok=True)
        save(job, plan)
        print(f"   {plan['title']} - {len(plan['scenes'])} scenes")

    # utf-8 is mandatory: these hold Telugu / Tamil / Devanagari lyrics
    (job / "lyrics.txt").write_text(plan["lyrics"], encoding="utf-8")
    (job / "suno_style.txt").write_text(plan["suno_style"], encoding="utf-8")

    # ---------- 2. SONG ----------
    song = Path(a.song) if a.song else job / "song.wav"
    if not song.exists():
        print("\n2. SONG STEP - Suno has no public API.")
        print(f"   Open suno.com -> Custom mode")
        print(f"   Lyrics:  {job/'lyrics.txt'}")
        print(f"   Style:   {job/'suno_style.txt'}")
        print(f"   Save the WAV as: {song}")
        print("   Then re-run:  python main.py --resume " + job.name)
        return
    print(f"\n2. Song ready: {song.name}")

    # ---------- 3. TIMING MAP (the fix) ----------
    print("\n3. Analysing song timing...")
    analysis = timing.analyse(str(song))
    slots = timing.build_slots(analysis, plan["scenes"])
    timing.print_map(analysis, slots)
    plan["analysis"] = {k: v for k, v in analysis.items() if k != "energy"}
    plan["slots"] = slots
    save(job, plan)

    if a.dry_run:
        print("\nDry run - stopping before any paid API calls.")
        return

    from pipeline import shots as lyric_shots
    print("\n3.1 Aligning scene cuts to sung lyrics...")
    timed_lines, timing_source = lyric_shots.align(
        song, lyric_shots.lyric_lines(plan["lyrics"]), float(analysis["duration"]), job / "work")
    slots = timing.build_lyric_slots(timed_lines, plan["scenes"], float(analysis["duration"]))
    unmatched_lines = [s["line"] for s in slots if s.get("line") is not None
                       and not s.get("lyric_match")]
    plan["lyric_timing"] = {"source": timing_source, "lines": timed_lines,
                            "unmatched_lines": unmatched_lines}
    plan["slots"] = slots
    timing.print_map(analysis, slots)
    save(job, plan)

    # ---------- 4-5. VISUALS ----------
    print("\n4. Generating scene images...")
    imgs = images.generate_all(plan["scenes"], job / "images_v2")
    print("\n5. Animating clips...")
    clips = video.animate_all(plan["scenes"], imgs, job / "clips_v2")

    # ---------- 6-7. ASSEMBLE ----------
    print("\n6. Assembling video...")
    final = assemble.build(slots, clips, song, job / "final_v2.mp4", job / "work_v2")
    print("\n7. Thumbnail...")
    hero = next((s for s in plan["scenes"] if s["role"] == "chorus_hero"), None)
    if hero is None:
        sys.exit("ERROR: the plan has no chorus_hero scene - cannot pick a "
                 "thumbnail. Re-run step 1.")
    thumb = thumbnail.build(imgs[hero["id"]],
                            plan["title"].split("|")[0].strip(),
                            f"{LANGUAGES[lang_code]['name']} Song",
                            job / "thumbnail_v2.jpg")

    # shorts: hero chorus + two other high-energy moments
    print("   Cutting shorts...")
    shorts = []
    picks = [s for s in slots if s["scene_id"] == hero["id"]][:1] + slots[2:4]
    for i, s in enumerate(picks[:3], 1):
        shorts.append(assemble.make_short(
            final, max(0, s["start"] - 6), 30, job / f"short_v2_{i}.mp4"))

    # ---------- 8. APPROVAL GATE ----------
    print("\n8. Sending to Telegram for approval...")
    ok = approval.request_approval(
        final, thumb,
        f"🎬 {plan['title']} [{LANGUAGES[lang_code]['name']}]\n"
        f"{analysis['duration']:.0f}s | "
        f"{len(plan['scenes'])} scenes | {len(shorts)} shorts ready")
    if not ok:
        print("   Not approved - stopping. Files kept in", job)
        return

    # ---------- 9. SCHEDULE ----------
    if not a.publish:
        print("   Approved. No --publish time given; files ready in", job)
        return
    when = parse_publish_time(a.publish)
    desc = plan["description"] + f"\n\nFor business enquiries: {CONTACT_EMAIL}"
    print(f"\n9. Uploading to the {LANGUAGES[lang_code]['channel']} channel...")
    upload.upload(final, plan["youtube_title"], desc, plan["tags"],
                  when, thumb, a.playlist, lang=lang_code)

    for i, sh in enumerate(shorts, 1):
        upload.upload(sh, f"{plan['title']} #shorts #kidssongs",
                      desc, plan["tags"] + ["shorts"],
                      when + dt.timedelta(days=i * 2, hours=10, minutes=30),
                      lang=lang_code)

    print("\n  REMINDER: set 'Altered content = Yes' in YouTube Studio.")
    print("  The AI-disclosure toggle is not exposed by the API, and skipping "
          "it puts the channel at risk.")
    print("\n✅ Done.")


if __name__ == "__main__":
    main()
