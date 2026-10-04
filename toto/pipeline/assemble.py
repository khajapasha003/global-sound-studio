"""
pipeline/assemble.py
────────────────────
Steps 6 & Shorts: Stitch clips to the song using the timing-map slots.

Each slot specifies:
  start, end  – position in the final video (seconds)
  scene_id    – which clip to use
  speed       – playback speed (0.55–1.25)

Everything is done with ffmpeg, one segment at a time:
  1. each slot -> one segment: speed-adjusted, looped to fill the slot,
     cut to an exact frame count (cumulative, so 40 slots never drift)
  2. the segments are joined without re-encoding and the song is added,
     mastered to -14 LUFS (YouTube's loudness), so every video is equally loud
  3. 30-second vertical Shorts are cut from the final video

The old moviepy version opened one decoder process per slot at the same time;
a 3-minute song (30-60 slots) ran a 4 GB server out of memory and the render
was killed. Files are written to *.part.mp4 and renamed when complete, and a
cached file is only reused if ffprobe confirms it is whole.
"""
import json
import shutil
import subprocess
from pathlib import Path

FPS = 24
W, H = 1920, 1080


# ── helpers ───────────────────────────────────────────────────────────────

def _ffmpeg(args: list, what: str):
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed (sudo apt install ffmpeg)")
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-nostdin", *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(f"ffmpeg failed ({what}): {r.stderr.strip()[-500:]}")


def probe(path: Path) -> dict:
    """{'duration': s, 'width': w, 'height': h, 'audio': bool} or {} if unreadable."""
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,width,height",
                        "-of", "json", str(path)], capture_output=True, text=True)
    try:
        data = json.loads(r.stdout or "{}")
        video = next(st for st in data.get("streams", []) if st.get("codec_type") == "video")
        return {"duration": float(data["format"]["duration"]),
                "width": int(video["width"]), "height": int(video["height"]),
                "audio": any(st.get("codec_type") == "audio" for st in data["streams"])}
    except (ValueError, KeyError, StopIteration, TypeError):
        return {}


def _tail_decodes(path: Path) -> bool:
    """The header can claim the full length while the end of the file is missing
    (faststart puts it first), so decode the last two seconds to be sure."""
    r = subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-sseof", "-2", "-i", str(path),
                        "-map", "0:v:0", "-f", "framecrc", "-"], capture_output=True, text=True)
    frames = [ln for ln in r.stdout.splitlines() if ln and not ln.startswith("#")]
    return r.returncode == 0 and not r.stderr.strip() and len(frames) >= FPS   # >= 1 s of frames


def _usable(path: Path, duration: float, tolerance: float = 1.0) -> bool:
    """A cached file is reused only when it is complete (a killed run leaves half a file)."""
    if not path.exists():
        return False
    info = probe(path)
    if info and abs(info["duration"] - duration) <= tolerance and _tail_decodes(path):
        return True
    print(f"   {path.name} is incomplete or damaged; making it again")
    path.unlink(missing_ok=True)
    return False


def _segment(src: Path, frames: int, speed: float, dest: Path, offset: float = 0.0):
    """One slot: the clip at `speed` from `offset` seconds in, looped if short,
    exactly `frames` frames long."""
    vf = (f"setpts=PTS/{speed:.4f},fps={FPS},"
          f"scale={W}:{H}:force_original_aspect_ratio=decrease,"
          f"pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p")
    seek = ["-ss", f"{offset:.3f}"] if offset > 0.01 else []
    _ffmpeg([*seek, "-stream_loop", "-1", "-i", str(src), "-an", "-vf", vf,
             "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "20", "-r", str(FPS), str(dest)], f"segment from {src.name}")


# ── Public: build full video ──────────────────────────────────────────────

def build(slots: list, clips: dict, song_path: Path,
          out_path: Path, work_dir: Path) -> Path:
    """
    Assemble all slots into a single mp4 with the song audio.

    slots : list of slot dicts from timing.build_slots()
    clips : {scene_id: Path(clip.mp4)}
    song_path : Path to the song (WAV or MP3)
    out_path  : destination mp4
    work_dir  : temp directory for intermediate files
    Returns out_path.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    total = sum(float(s["duration"]) for s in slots)

    if _usable(out_path, total):
        print(f"   Cached: {out_path.name}")
        return out_path

    print(f"   Building {len(slots)} slots → {out_path.name}")
    seg_dir = work_dir / "segments"
    shutil.rmtree(seg_dir, ignore_errors=True)
    seg_dir.mkdir(parents=True)
    listing, elapsed, done_frames = [], 0.0, 0
    for i, slot in enumerate(slots, 1):
        sid = slot["scene_id"]
        src = clips.get(sid)
        if not src or not Path(src).exists():
            raise FileNotFoundError(f"Clip for scene {sid} not found")
        elapsed += float(slot["duration"])
        frames = round(elapsed * FPS) - done_frames     # cumulative: no drift over many slots
        if frames <= 0:
            continue
        seg = seg_dir / f"seg_{i:03d}.mp4"
        _segment(Path(src), frames, float(slot.get("speed") or 1.0), seg, float(slot.get("offset") or 0))
        done_frames += frames
        listing.append(f"file '{seg.resolve()}'")
    if not listing:
        raise RuntimeError("The timing map has no slots to assemble")
    concat = work_dir / "segments.txt"
    concat.write_text("\n".join(listing) + "\n", encoding="utf-8")

    tmp = out_path.with_suffix(".part.mp4")
    _ffmpeg(["-f", "concat", "-safe", "0", "-i", str(concat), "-i", str(song_path),
             "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy",
             # mastered to YouTube's loudness (-14 LUFS) so every video plays at the same volume
             "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
             "-c:a", "aac", "-b:a", "192k", "-t", f"{done_frames / FPS:.3f}",
             "-movflags", "+faststart", str(tmp)], "joining segments and song")
    tmp.replace(out_path)
    shutil.rmtree(seg_dir, ignore_errors=True)
    return out_path


# ── Public: cut a Short ───────────────────────────────────────────────────

def make_short(final: Path, start: float, duration: float, out_path: Path) -> Path:
    """
    Cut a vertical Short from the final video.
    Crops the centre 9:16 region and scales it to 1080x1920.
    """
    info = probe(final)
    if not info:
        raise RuntimeError(f"{final.name} cannot be read")
    # A chorus near the end (or a short song) must not ask for footage past the
    # end: slide the window back so the short is still `duration` long.
    duration = min(duration, info["duration"])
    start = max(0.0, min(start, info["duration"] - duration))

    if _usable(out_path, duration):
        print(f"   Cached short: {out_path.name}")
        return out_path

    vf = ("crop='min(iw,ih*9/16)':ih:(iw-min(iw\\,ih*9/16))/2:0,"
          "scale=1080:1920:force_original_aspect_ratio=decrease,"
          "pad=1080:1920:(ow-iw)/2:(oh-ih)/2:color=black,setsar=1,format=yuv420p")
    tmp = out_path.with_suffix(".part.mp4")
    _ffmpeg(["-ss", f"{start:.3f}", "-i", str(final), "-t", f"{duration:.3f}", "-vf", vf,
             "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "20",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)], "cutting a Short")
    tmp.replace(out_path)
    return out_path
