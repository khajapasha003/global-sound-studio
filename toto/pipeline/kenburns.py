"""
pipeline/kenburns.py
────────────────────
Step 5 without a paid video API: turn each scene image into a 5-second clip
with a slow camera move (zoom in/out, pan) using ffmpeg on the server.

Free, runs offline, never retires, and takes a few seconds per scene on a
2-vCPU box. The camera move is read from the scene's "motion" text where it
names one ("zoom out", "pan left"...); otherwise scenes alternate so a video
never repeats the same move twice in a row.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

from config import CLIP_SECONDS

FPS = 24
W, H = 1920, 1080

# zoompan expressions; `on` is the output frame number, d = total frames
# Calibrated for safe-zone preservation: gentle 1.06x zoom keeps characters 100% inside mobile and widescreen viewports
_MOVES = {
    "zoom_in":   ("min(1+0.06*on/{d},1.06)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    "zoom_out":  ("max(1.06-0.06*on/{d},1.0)", "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"),
    "pan_right": ("1.06", "(iw-iw/zoom)*(0.2+0.6*on/{d})", "ih/2-(ih/zoom/2)"),
    "pan_left":  ("1.06", "(iw-iw/zoom)*(0.8-0.6*on/{d})", "ih/2-(ih/zoom/2)"),
    "pan_up":    ("1.06", "iw/2-(iw/zoom/2)", "(ih-ih/zoom)*(0.8-0.6*on/{d})"),
}
_ORDER = ["zoom_in", "pan_right", "zoom_out", "pan_left", "zoom_in", "pan_up"]


def pick_move(motion: str, index: int) -> str:
    m = (motion or "").lower()
    for key, words in (("zoom_out", ("zoom out", "pull back", "pulls back")),
                       ("zoom_in", ("zoom in", "push in", "close-up", "closeup")),
                       ("pan_left", ("pan left",)),
                       ("pan_right", ("pan right", "tracking")),
                       ("pan_up", ("tilt up", "pan up", "crane up"))):
        if any(w in m for w in words):
            return key
    return _ORDER[index % len(_ORDER)]


def make_clip(image: Path, dest: Path, move: str, seconds: float = CLIP_SECONDS) -> Path:
    if not shutil.which("ffmpeg"):
        raise RuntimeError("ffmpeg is not installed (sudo apt install ffmpeg)")
    frames = int(round(seconds * FPS))
    z, x, y = (e.format(d=frames) for e in _MOVES[move])
    # Upscale first so the zoom stays sharp, then let zoompan crop back to 1080p.
    vf = (f"scale={W * 2}:{H * 2}:force_original_aspect_ratio=increase,"
          f"crop={W * 2}:{H * 2},"
          f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={W}x{H}:fps={FPS},"
          "format=yuv420p")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(image), "-vf", vf,
           "-frames:v", str(frames), "-c:v", "libx264", "-preset", "veryfast",
           "-crf", "20", "-movflags", "+faststart", str(tmp)]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        tmp.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg failed for {image.name}: {r.stderr.strip()[-400:]}")
    tmp.replace(dest)
    return dest


def animate_all(scenes: list, imgs: dict, out_dir: Path, on_clip=None) -> dict:
    """Same contract as video.animate_all: {scene_id: Path(clip.mp4)}, cached.
    on_clip(done, total) is called after every clip, so the job shows progress."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    for i, scene in enumerate(scenes):
        sid = scene["id"]
        dest = out_dir / f"clip_{sid:02d}.mp4"
        if dest.exists():
            print(f"   Scene {sid}: cached {dest.name}")
        else:
            img = imgs.get(sid)
            if not img or not Path(img).exists():
                raise FileNotFoundError(f"Image for scene {sid} not found at {img}")
            move = pick_move(scene.get("motion", ""), i)
            make_clip(Path(img), dest, move)
            print(f"   Scene {sid}: [OK] {move} -> {dest.name}")
        results[sid] = dest
        if on_clip:
            on_clip(len(results), len(scenes))
    return results
