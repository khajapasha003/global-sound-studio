"""
app/seed.py
───────────
Load the three videos you already made by hand into the dashboard, so it opens
with real history instead of an empty screen.

    python -m app.seed              # add anything missing
    python -m app.seed --status     # show what is already there

Only the Telugu channel is seeded, because that is the only language these
three were ever produced in. The other three channels stay empty until you
actually make those versions - the dashboard should never imply work exists
when it does not.

Views and subscriber numbers are NOT invented here. They stay at zero until
a real YouTube sync fills them in, so nothing on the dashboard is fictional.
"""
import sys
from pathlib import Path

from app import db

ARCHIVE = Path("F:/TotoMimi")

# What was actually produced, in the order it was made.
KNOWN = [
    {
        "slug":  "good_morning_song",
        "topic": "good morning routine",
        "title": "Good Morning Song",
        "folder": "Good Morning",
        "video": "Good Morning Song - Toto and Mimi.mp4",
        "song":  "Good Morning Toto.wav",
    },
    {
        "slug":  "idli_dosa_song",
        "topic": "idli dosa breakfast",
        "title": "Idli Dosa Time",
        "folder": "Idli Dosa",
        "video": "idli-dosa-song-FINAL.mp4",
        "song":  "Idli Dosa Time.wav",
        "thumb": "Idli Dosa Tumbnail.png",
    },
    {
        "slug":  "magic_box_colors",
        "topic": "learning colours with a magic box",
        "title": "Magic Box Colors",
        "folder": "Colors Song",
        "song":  "Magic Box Colors.wav",
        # no final mp4 in the archive - this one was still in production
    },
]


def _duration(path: Path) -> float:
    """Read a real duration off the file; 0 if we cannot."""
    try:
        from moviepy import VideoFileClip
        with VideoFileClip(str(path)) as v:
            return round(float(v.duration), 2)
    except Exception:
        return 0.0


def status():
    db.init()          # --status on a fresh machine must not crash on a missing table
    existing = {s["slug"] for s in db.list_songs()}
    print(f"\n  Database: {db.DB_PATH}")
    print(f"  Archive:  {ARCHIVE}  ({'found' if ARCHIVE.exists() else 'NOT FOUND'})\n")
    for k in KNOWN:
        folder = ARCHIVE / k["folder"]
        mark = "already loaded" if k["slug"] in existing else "not loaded"
        disk = "on disk" if folder.exists() else "missing from archive"
        print(f"  {k['title']:<22} {mark:<16} {disk}")
    print()


def seed(quiet: bool = False) -> dict:
    db.init()
    existing = {s["slug"] for s in db.list_songs()}
    added, skipped, notes = [], [], []

    for k in KNOWN:
        if k["slug"] in existing:
            skipped.append(k["title"])
            continue

        folder = ARCHIVE / k["folder"]
        if not folder.exists():
            notes.append(f"{k['title']}: archive folder missing, registered anyway")

        # Telugu only - these were never made in the other three languages.
        song_id = db.create_song(k["slug"], k["topic"], k["title"], langs=["te"])
        video = db.list_videos(path=None)
        vid = next(v for v in video if v["song_id"] == song_id and v["lang"] == "te")

        mp4 = folder / k["video"] if k.get("video") else None
        has_final = bool(mp4 and mp4.exists())

        fields = {"job_dir": str(folder)}
        if has_final:
            fields["video_path"] = str(mp4)
            fields["duration_sec"] = _duration(mp4)
        if k.get("thumb") and (folder / k["thumb"]).exists():
            fields["thumb_path"] = str(folder / k["thumb"])
        db.update_video(vid["id"], **fields)

        # Honest stage: a finished mp4 means assembled, not published - we have
        # no YouTube id for these, so claiming 'published' would be a lie.
        db.set_stage(vid["id"], "assembled" if has_final else "song_ready")
        added.append(k["title"])

    if not quiet:
        print()
        for t in added:
            print(f"  added    {t}")
        for t in skipped:
            print(f"  skipped  {t}  (already in the database)")
        for n in notes:
            print(f"  note     {n}")
        print(f"\n  {len(added)} added, {len(skipped)} already present.")
        print("  Numbers stay at zero until a real YouTube sync - nothing is invented.\n")

    db.log(f"Seeded {len(added)} existing production(s) from {ARCHIVE}",
           level="info")
    return {"added": added, "skipped": skipped, "notes": notes}


if __name__ == "__main__":
    if "--status" in sys.argv:
        status()
    else:
        seed()
