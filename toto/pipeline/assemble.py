"""
pipeline/assemble.py
────────────────────
Steps 6 & Shorts: Stitch clips to the song using the timing-map slots.

Each slot specifies:
  start, end  – position in the final video (seconds)
  scene_id    – which Kling clip to use
  speed       – playback speed (0.55–1.25)

We use moviepy to:
  1. Speed-adjust each clip to fill its slot exactly
  2. Overlay the audio track from the WAV song
  3. Cut 30-second Shorts from specified start offsets
"""
from pathlib import Path
from moviepy import VideoFileClip, AudioFileClip, concatenate_videoclips
from moviepy import vfx


# ── helpers ───────────────────────────────────────────────────────────────

def _load_clip(path: Path, target_duration: float, speed: float) -> VideoFileClip:
    """Load a clip, apply speed, and trim/pad to target_duration."""
    clip = VideoFileClip(str(path)).without_audio()

    # Apply speed change
    if abs(speed - 1.0) > 0.01:
        clip = clip.with_effects([vfx.MultiplySpeed(speed)])

    # Trim or loop to exactly fill the slot
    if clip.duration < target_duration:
        repeats = int(target_duration / clip.duration) + 1
        clip = concatenate_videoclips([clip] * repeats)
    clip = clip.subclipped(0, target_duration)
    return clip


# ── Public: build full video ──────────────────────────────────────────────

def build(slots: list, clips: dict, song_path: Path,
          out_path: Path, work_dir: Path) -> Path:
    """
    Assemble all slots into a single mp4 with the song audio.

    slots : list of slot dicts from timing.build_slots()
    clips : {scene_id: Path(clip.mp4)}
    song_path : Path to the WAV song
    out_path  : destination mp4
    work_dir  : temp directory for intermediate files
    Returns out_path.
    """
    work_dir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    if out_path.exists():
        print(f"   Cached: {out_path.name}")
        return out_path

    print(f"   Building {len(slots)} slots → {out_path.name}")
    segments = []
    for slot in slots:
        sid     = slot["scene_id"]
        dur     = slot["duration"]
        speed   = slot["speed"]
        src     = clips.get(sid)
        if not src or not Path(src).exists():
            raise FileNotFoundError(f"Clip for scene {sid} not found")
        seg = _load_clip(Path(src), dur, speed)
        segments.append(seg)

    video = concatenate_videoclips(segments, method="compose")

    # Attach song audio (trim to video length)
    audio = AudioFileClip(str(song_path)).subclipped(0, video.duration)
    video = video.with_audio(audio)

    video.write_videofile(
        str(out_path),
        codec="libx264",
        audio_codec="aac",
        temp_audiofile=str(work_dir / "temp_audio.m4a"),
        remove_temp=True,
        fps=24,
        preset="fast",
        logger=None,   # progress is reported by the job runner, not a tqdm bar
    )

    # release memory
    video.close()
    audio.close()
    for s in segments:
        s.close()

    return out_path


# ── Public: cut a Short ───────────────────────────────────────────────────

def make_short(final: Path, start: float, duration: float, out_path: Path) -> Path:
    """
    Cut a vertical Short from the final video.
    Crops centre 9:16 region, adds black bars if needed.
    """
    if out_path.exists():
        print(f"   Cached short: {out_path.name}")
        return out_path

    src = VideoFileClip(str(final))
    # A chorus near the end (or a short song) must not ask for footage past the
    # end: slide the window back so the short is still `duration` long.
    duration = min(duration, src.duration)
    start = max(0.0, min(start, src.duration - duration))
    clip = src.subclipped(start, start + duration)

    # Crop to 9:16 (1080×1920 target) — centre crop
    w, h = clip.size
    target_w = int(h * 9 / 16)
    if target_w <= w:
        x1 = (w - target_w) // 2
        clip = clip.with_effects([vfx.Crop(x1=x1, width=target_w)])
    # Resize to 1080×1920
    clip = clip.resized((1080, 1920))

    clip.write_videofile(
        str(out_path),
        codec="libx264",
        audio_codec="aac",
        fps=24,
        preset="fast",
        logger=None,   # progress is reported by the job runner, not a tqdm bar
    )
    clip.close()
    return out_path
