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
import hashlib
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


def _usable(path: Path, duration: float, tolerance: float = 1.0,
            expected_size: tuple[int, int] | None = None, require_audio: bool = False) -> bool:
    """A cached file is reused only when it is complete (a killed run leaves half a file)."""
    if not path.exists():
        return False
    info = probe(path)
    correct_size = expected_size is None or (info.get("width"), info.get("height")) == expected_size
    correct_audio = not require_audio or info.get("audio", False)
    if info and correct_size and correct_audio and abs(info["duration"] - duration) <= tolerance \
            and _tail_decodes(path):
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

    song_stat = Path(song_path).stat()
    clip_inputs = []
    for scene_id in sorted({slot["scene_id"] for slot in slots}):
        clip = clips.get(scene_id)
        if not clip or not Path(clip).is_file():
            raise FileNotFoundError(f"Clip for scene {scene_id} not found")
        clip_path = Path(clip)
        clip_stat = clip_path.stat()
        clip_inputs.append((scene_id, str(clip_path.resolve()), clip_stat.st_size, clip_stat.st_mtime_ns))
    signature = hashlib.sha256(json.dumps({
        "version": 2,
        "slots": [{key: slot.get(key) for key in ("start", "end", "duration", "scene_id", "speed", "offset")}
                  for slot in slots],
        "song": (str(Path(song_path).resolve()), song_stat.st_size, song_stat.st_mtime_ns),
        "clips": clip_inputs,
    }, sort_keys=True).encode("utf-8")).hexdigest()
    metadata_path = out_path.with_suffix(out_path.suffix + ".json")
    try:
        cached_signature = json.loads(metadata_path.read_text(encoding="utf-8")).get("signature")
    except (OSError, ValueError, AttributeError):
        cached_signature = None
    if cached_signature == signature and _usable(out_path, total):
        print(f"   Cached: {out_path.name}")
        return out_path

    print(f"   Building {len(slots)} slots -> {out_path.name}")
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
    metadata_path.write_text(json.dumps({"signature": signature}), encoding="utf-8")
    shutil.rmtree(seg_dir, ignore_errors=True)
    return out_path


# ── Public: cut a Short ───────────────────────────────────────────────────

def make_short(final: Path, start: float, duration: float, out_path: Path) -> Path:
    """
    Cut a vertical Short from the final video.
    Fits the complete frame into 1080x1920 over a blurred, enlarged copy so
    landscape footage stays visible instead of cropping out the characters.
    """
    info = probe(final)
    if not info:
        raise RuntimeError(f"{final.name} cannot be read")
    if not info["audio"]:
        raise RuntimeError(f"{final.name} has no audio track")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    # A chorus near the end (or a short song) must not ask for footage past the
    # end: slide the window back so the short is still `duration` long.
    duration = min(duration, info["duration"])
    start = max(0.0, min(start, info["duration"] - duration))

    metadata_path = out_path.with_suffix(out_path.suffix + ".json")
    expected_metadata = {"version": 3, "start": round(start, 3), "duration": round(duration, 3)}
    try:
        cached_metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        cached_metadata = None
    if cached_metadata == expected_metadata and _usable(
            out_path, duration, expected_size=(1080, 1920), require_audio=True):
        print(f"   Cached short: {out_path.name}")
        return out_path
    out_path.unlink(missing_ok=True)

    # 980px foreground width centers the 16:9 action inside the 1080px canvas,
    # ensuring a 50px margin on each side so native YouTube Shorts action buttons
    # (Like, Comment, Share) never touch or obscure characters.
    vf = ("[0:v]split=2[bgsrc][fgsrc];"
          "[bgsrc]scale=1080:1920:force_original_aspect_ratio=increase,"
          "crop=1080:1920,boxblur=24:12[bg];"
          "[fgsrc]scale=980:1742:force_original_aspect_ratio=decrease[fg];"
          "[bg][fg]overlay=(W-w)/2:(H-h)/2,"
          "setsar=1,format=yuv420p[portrait]")
    tmp = out_path.with_suffix(".part.mp4")
    _ffmpeg(["-ss", f"{start:.3f}", "-i", str(final), "-t", f"{duration:.3f}",
             "-filter_complex", vf, "-map", "[portrait]", "-map", "0:a:0",
             "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "20",
             "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", str(tmp)], "cutting a Short")
    short_info = probe(tmp)
    if not short_info or (short_info["width"], short_info["height"]) != (1080, 1920) \
            or not short_info["audio"] or abs(short_info["duration"] - duration) > 1.0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"Short render failed validation: {short_info or 'unreadable output'}")
    tmp.replace(out_path)
    metadata_path.write_text(json.dumps(expected_metadata), encoding="utf-8")
    return out_path


def mux_mla_tracks(final_video: Path, audio_tracks: dict[str, Path], out_path: Path) -> Path:
    """
    Mux multiple localized language audio tracks into one master MP4 container.
    Each track receives its standardized ISO-639-2 language tag so YouTube MLA
    and media players can auto-select the viewer's preferred language.
    """
    from config import ALL_LANGUAGES
    if not final_video.exists():
        raise FileNotFoundError(f"Video file not found: {final_video}")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["-y", "-i", str(final_video)]
    inputs = []
    track_maps = []
    metadata_args = []

    track_idx = 0
    for code, audio_file in audio_tracks.items():
        if audio_file and Path(audio_file).exists():
            cmd.extend(["-i", str(audio_file)])
            input_file_idx = len(inputs) + 1  # 0 is the master video
            inputs.append((code, input_file_idx))
            track_maps.extend(["-map", f"{input_file_idx}:a:0"])
            cfg = ALL_LANGUAGES.get(code, {})
            lang_tag = cfg.get("iso_639_2", code)
            title = cfg.get("name", code)
            metadata_args.extend([
                f"-metadata:s:a:{track_idx}", f"language={lang_tag}",
                f"-metadata:s:a:{track_idx}", f"title={title}"
            ])
            track_idx += 1

    if not track_maps:
        raise ValueError("At least one audio track is required to mux MLA video")

    full_args = (
        cmd +
        ["-map", "0:v", "-c:v", "copy"] +
        track_maps +
        ["-c:a", "aac", "-b:a", "192k"] +
        metadata_args +
        ["-movflags", "+faststart", str(out_path)]
    )
    _ffmpeg(full_args, "muxing multi-language audio (MLA)")
    return out_path
