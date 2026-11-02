"""
pipeline/video.py
─────────────────
Step 5: Animate each scene image using the Kling AI video API.

API: https://klingai.com/  (access via access/secret key → JWT)
Kling generates a 5-second mp4 clip from a still image + motion prompt.

Returns: {scene_id: Path(clip_path)}
"""
import time, sys, hmac, hashlib, base64, json
from pathlib import Path
import requests
from config import (KLING_ACCESS_KEY, KLING_SECRET_KEY,
                    VIDEO_NEGATIVE, CLIP_SECONDS)

_BASE = "https://api.klingai.com"


# ── Kling JWT auth ────────────────────────────────────────────────────────
def _make_jwt() -> str:
    """Build a short-lived Kling JWT from access+secret keys."""
    import time as _t
    now = int(_t.time())
    header  = base64.urlsafe_b64encode(
        json.dumps({"alg": "HS256", "typ": "JWT"}).encode()).rstrip(b"=")
    payload = base64.urlsafe_b64encode(
        json.dumps({"iss": KLING_ACCESS_KEY,
                    "exp": now + 1800,
                    "nbf": now - 5}).encode()).rstrip(b"=")
    msg = header + b"." + payload
    sig = base64.urlsafe_b64encode(
        hmac.new(KLING_SECRET_KEY.encode(), msg, hashlib.sha256).digest()
    ).rstrip(b"=")
    return (msg + b"." + sig).decode()


def _headers():
    if not KLING_ACCESS_KEY or not KLING_SECRET_KEY:
        sys.exit("ERROR: KLING_ACCESS_KEY / KLING_SECRET_KEY not set in .env")
    return {
        "Content-Type":  "application/json",
        "Authorization": f"Bearer {_make_jwt()}",
    }


# ── API calls ─────────────────────────────────────────────────────────────
def _submit_clip(image_path: Path, motion_prompt: str) -> str:
    """Upload image + prompt, return task_id."""
    # Kling image-to-video endpoint
    url = f"{_BASE}/v1/videos/image2video"

    # encode image as base64 data-uri
    import base64 as _b64
    img_b64 = _b64.b64encode(image_path.read_bytes()).decode()
    data_uri = f"data:image/jpeg;base64,{img_b64}"

    body = {
        "model_name":        "kling-v1",
        "image":             data_uri,
        "prompt":            motion_prompt,
        "negative_prompt":   VIDEO_NEGATIVE,
        "cfg_scale":         0.5,
        "mode":              "std",
        "duration":          str(CLIP_SECONDS),
    }
    r = requests.post(url, headers=_headers(), json=body, timeout=60)
    r.raise_for_status()
    resp = r.json()
    if resp.get("code") != 0:
        raise RuntimeError(f"Kling submit error: {resp}")
    return resp["data"]["task_id"]


def _wait_for_clip(task_id: str, timeout: int = 300) -> str:
    """Poll until the clip is ready and return the download URL."""
    deadline = time.time() + timeout
    url = f"{_BASE}/v1/videos/image2video/{task_id}"
    while time.time() < deadline:
        r = requests.get(url, headers=_headers(), timeout=15)
        r.raise_for_status()
        data = r.json().get("data", {})
        status = data.get("task_status", "")
        if status == "succeed":
            return data["task_result"]["videos"][0]["url"]
        if status == "failed":
            raise RuntimeError(f"Kling task {task_id} failed: {data}")
        time.sleep(10)
    raise TimeoutError(f"Kling task {task_id} timed out after {timeout}s")


def _download(url: str, dest: Path) -> Path:
    r = requests.get(url, timeout=120, stream=True)
    r.raise_for_status()
    with dest.open("wb") as f:
        for chunk in r.iter_content(chunk_size=8192):
            f.write(chunk)
    return dest


def _motion_prompt(scene: dict) -> str:
    return (
        f"Keep the exact Toto and Mimi designs, faces, colours, outfits, size and positions "
        f"from the source image. Animate only the action already shown in this scene: "
        f"{scene['prompt']}. Character motion and camera direction: {scene['motion']}. "
        "Exactly one Toto and one Mimi; each described prop appears once and stays the "
        "same throughout the clip. Smooth, gentle, readable children's animation; no "
        "new characters, duplicate props, scene cuts, morphing, or object appearance/disappearance."
    )


# ── Public interface ──────────────────────────────────────────────────────
def animate_all(scenes: list, imgs: dict, out_dir: Path, on_clip=None) -> dict:
    """
    Animate every scene image.
    imgs  : {scene_id: Path}  from images.generate_all()
    Returns {scene_id: Path(clip.mp4)}
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}

    for scene in scenes:
        sid = scene["id"]
        dest = out_dir / f"clip_{sid:02d}.mp4"

        if dest.exists():
            print(f"   Scene {sid}: cached {dest.name}")
            results[sid] = dest
            continue

        img_path = imgs.get(sid)
        if not img_path or not img_path.exists():
            raise FileNotFoundError(f"Image for scene {sid} not found at {img_path}")

        print(f"   Scene {sid}: {scene['title']!r} - submitting to Kling...")
        try:
            task_id = _submit_clip(img_path, _motion_prompt(scene))
            clip_url = _wait_for_clip(task_id)
            _download(clip_url, dest)
            print(f"   Scene {sid}: [OK] saved {dest.name}")
        except Exception as e:
            print(f"   Scene {sid}: [ERROR] - {e}")
            raise

        results[sid] = dest
        if on_clip:
            on_clip(len(results), len(scenes))
        time.sleep(2)

    return results
