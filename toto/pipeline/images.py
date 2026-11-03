"""
pipeline/images.py
──────────────────
Step 4: Generate one image per scene using the Leonardo.ai API.

CHARACTER CONSISTENCY — the thing that made videos 1 and 2 drift.

Text prompts alone cannot hold a character's design across 11 scenes. Leonardo
fixes this with a Character Reference ControlNet (preprocessorId 133), and it
accepts two kinds of reference:

    initImageType: "UPLOADED"   an image you uploaded  (our master reference)
    initImageType: "GENERATED"  an image Leonardo made (an earlier scene)

So we chain, exactly as observed in practice:

    scene 1  →  reference = data/master_reference.png   (UPLOADED)
    scene 2  →  reference = the generated scene 1       (GENERATED)
    scene 3  →  reference = the generated scene 1       (GENERATED)
    ...

Scene 1 anchors to the official character sheet; every later scene anchors to
scene 1 rather than to the sheet, because scene 1 is already in the show's
render style, lighting and proportions. Chaining to the immediately previous
scene instead would let small drifts compound down the sequence.

API docs: https://docs.leonardo.ai/docs/generate-images-using-image-to-image-guidance
"""
import time, json, sys
from pathlib import Path
import requests
from config import (LEONARDO_API_KEY, TOTO, MIMI,
                    STYLE_SUFFIX, IMAGE_NEGATIVE, CHARACTER_REF)

# Leonardo model IDs
_MODEL_KINO_XL = "aa77f04e-3eec-4034-9c07-d0f619684628"
_MODEL_PHOENIX  = "6b645e3a-d64f-4341-a6d8-7a3690fbf042"   # fallback

_BASE = "https://cloud.leonardo.ai/api/rest/v1"

# ControlNet preprocessor ids (from Leonardo's docs)
_PREPROCESSOR_CHARACTER_REFERENCE = 133
_PREPROCESSOR_STYLE_REFERENCE     = 67

# How hard to hold the reference. Character Reference supports Low/Mid/High.
# "High" locks the design but fights the scene composition; "Mid" keeps the
# characters recognisable while still letting them sit in a new environment.
_REFERENCE_STRENGTH = "Mid"

# Dimensions (landscape 16:9 for YouTube)
_W, _H = 1344, 768


def _headers(json_body: bool = True) -> dict:
    if not LEONARDO_API_KEY:
        raise RuntimeError("LEONARDO_API_KEY not set in .env")
    h = {"accept": "application/json",
         "authorization": f"Bearer {LEONARDO_API_KEY}"}
    if json_body:
        h["content-type"] = "application/json"
    return h


# ── reference image upload ───────────────────────────────────────────────────

def upload_reference(image_path: Path) -> str:
    """
    Upload our character sheet and return Leonardo's init image id.

    Two-step handshake: ask for a presigned S3 target, then POST the file to
    it as multipart. The presigned URL expires in 2 minutes, so do not cache
    the URL - cache the returned id instead.
    """
    image_path = Path(image_path)
    if not image_path.exists():
        raise FileNotFoundError(
            f"Character reference not found at {image_path}. "
            "Put the Toto+Mimi character sheet there - without it every scene "
            "is generated from text alone and the designs will drift."
        )

    ext = image_path.suffix.lstrip(".").lower()
    if ext == "jpeg":
        ext = "jpg"
    if ext not in ("png", "jpg", "webp"):
        raise ValueError(f"Leonardo accepts png/jpg/webp, got {ext!r}")

    r = requests.post(f"{_BASE}/init-image", headers=_headers(),
                      json={"extension": ext}, timeout=30)
    r.raise_for_status()
    payload = r.json().get("uploadInitImage")
    if not payload:
        raise RuntimeError(f"Unexpected init-image response: {r.text[:300]}")

    # `fields` arrives as a JSON *string* that must be replayed as form fields
    fields = payload["fields"]
    if isinstance(fields, str):
        fields = json.loads(fields)

    with image_path.open("rb") as f:
        up = requests.post(payload["url"], data=fields,
                           files={"file": f}, timeout=120)
    if up.status_code not in (200, 204):
        raise RuntimeError(
            f"Presigned upload failed ({up.status_code}): {up.text[:300]}\n"
            "  → The presigned URL expires in 2 minutes; a slow link can miss it."
        )

    return payload["id"]


def _ref_cache(out_dir: Path) -> Path:
    return out_dir / "_character_ref.json"


def _load_refs(out_dir: Path) -> dict:
    f = _ref_cache(out_dir)
    if f.exists():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            pass
    return {}


def _save_refs(out_dir: Path, data: dict):
    _ref_cache(out_dir).write_text(json.dumps(data, indent=2), encoding="utf-8")


# ── generation ───────────────────────────────────────────────────────────────

def _controlnet(init_image_id: str, init_image_type: str) -> list:
    return [{
        "initImageId":    init_image_id,
        "initImageType":  init_image_type,      # UPLOADED | GENERATED
        "preprocessorId": _PREPROCESSOR_CHARACTER_REFERENCE,
        "strengthType":   _REFERENCE_STRENGTH,
    }]


def _post_generation(prompt: str, negative: str,
                     controlnets: list | None = None) -> str:
    """Submit a generation job and return the generation_id."""
    body = {
        "modelId":         _MODEL_KINO_XL,
        "prompt":          prompt,
        "negative_prompt": negative,
        "width":           _W,
        "height":          _H,
        "num_images":      1,
        "guidance_scale":  7,
        "alchemy":         True,
        "photoReal":       False,
    }
    if controlnets:
        body["controlnets"] = controlnets

    r = requests.post(f"{_BASE}/generations", headers=_headers(),
                      json=body, timeout=30)
    if r.status_code == 400 and controlnets:
        raise RuntimeError(
            f"Leonardo rejected the character-reference request: {r.text[:300]}\n"
            "  → Character Reference (133) needs a model that supports it; "
            "Kino XL does. Check the init image id is still valid."
        )
    r.raise_for_status()
    return r.json()["sdGenerationJob"]["generationId"]


def _wait_for_image(gen_id: str, timeout: int = 180) -> tuple[str, str]:
    """
    Poll until the image is ready.
    Returns (download_url, generated_image_id) - the id is what lets a later
    scene reference this one with initImageType="GENERATED".
    """
    deadline = time.time() + timeout
    while time.time() < deadline:
        r = requests.get(f"{_BASE}/generations/{gen_id}",
                         headers=_headers(), timeout=15)
        r.raise_for_status()
        data = r.json()["generations_by_pk"]
        status = data["status"]
        if status == "COMPLETE":
            img = data["generated_images"][0]
            return img["url"], img["id"]
        if status == "FAILED":
            raise RuntimeError(f"Leonardo generation {gen_id} FAILED")
        time.sleep(5)
    raise TimeoutError(f"Leonardo generation {gen_id} timed out after {timeout}s")


def _download(url: str, dest: Path) -> Path:
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    dest.write_bytes(r.content)
    return dest


def _build_prompt(scene: dict) -> str:
    """
    Compose the full image prompt from the scene dict.

    Deliberately English-only and ASCII: Leonardo does not read Telugu, Tamil
    or Devanagari, so the scene's `lyric` field is never included here.
    """
    chars = f"ONLY TWO CHARACTERS: Toto ({TOTO}) and Mimi ({MIMI})"
    return (
        f"Centered cinematic shot: {chars}. Action: {scene['prompt']}. Style: {STYLE_SUFFIX}. "
        "SAFE FRAMING: Keep both characters fully visible inside the central 70% of the widescreen canvas "
        "with generous breathing room on the left and right borders so character sides and heads are NEVER cut off. "
        "STRICT CHARACTER ENFORCEMENT: Exactly one Toto kitten and exactly one Mimi bunny girl. NO other animals, NO background pets, "
        "NO random creatures, NO monsters, NO third characters, each described object appears once, no duplicated characters or props, no duplicate characters, no twin clones, no extra copies of props, no floating items. "
        "Preserve the exact reference faces, fur colours, outfits and proportions from the character sheet. High contrast, warm joyful preschool animation."
    )


def generate_all(scenes: list, out_dir: Path,
                 reference: Path | None = None, on_scene=None) -> dict:
    """Scene images from the configured provider (config.IMAGE_PROVIDER).
    on_scene(done, total) is called after every scene, so the job shows progress."""
    from config import resolved_provider
    provider = resolved_provider("image")
    if provider == "free":
        return generate_all_free(scenes, out_dir, reference, on_scene)
    if provider == "gemini":
        return generate_all_gemini(scenes, out_dir, reference, on_scene)
    return generate_all_leonardo(scenes, out_dir, reference, on_scene)


def generate_all_free(scenes: list, out_dir: Path,
                      reference: Path | None = None, on_scene=None) -> dict:
    """Use only the no-cost image fallback and report its unverified output."""
    out_dir.mkdir(parents=True, exist_ok=True)
    results = {}
    report = {"provider": "free_fallback", "unverified_scenes": []}
    for scene in scenes:
        sid = scene["id"]
        dest = out_dir / f"scene_{sid:02d}.jpg"
        if not dest.exists():
            _generate_fallback_image(scene, dest, reference)
        results[sid] = dest
        report["unverified_scenes"].append(sid)
        if on_scene:
            on_scene(len(results), len(scenes))
    (out_dir / "_free_generation.json").write_text(
        json.dumps(report, ensure_ascii=False), encoding="utf-8")
    return results



def _generate_fallback_image(scene: dict, dest: Path, reference: Path | None = None) -> Path:
    """Generate high-quality 1344x768 widescreen scene image at $0 cost.
    Tries free AI generation (Pollinations) first; falls back to master character
    reference composition so characters are always 100% on-model and the pipeline
    never halts."""
    import urllib.parse, urllib.request, io
    from PIL import Image

    dest.parent.mkdir(parents=True, exist_ok=True)
    prompt_text = scene.get("prompt", "")
    sid = scene.get("id", 1)

    # 1. Try free AI generation (Pollinations) with an original 3D cartoon prompt
    full_prompt = (
        f"Original 3D preschool cartoon, two cute main characters: Toto (ginger tabby kitten boy in blue overalls) and Mimi (fluffy white bunny girl in yellow dress), {prompt_text}, safe central framing, bright vibrant colors, cinematic lighting, joyful preschool animation"
    )
    url = f"https://image.pollinations.ai/prompt/{urllib.parse.quote(full_prompt)}?width=1344&height=768&nologo=true&seed={sid * 137}"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        if len(data) > 5000:
            img = Image.open(io.BytesIO(data))
            if img.size != (_W, _H):
                img = img.resize((_W, _H), Image.Resampling.LANCZOS)
            img.convert("RGB").save(dest, "JPEG", quality=95)
            return dest
    except Exception as e:
        print(f"      [INFO] Free AI image generator unavailable ({e}); composing from master character reference...")

    # 2. Master reference composition
    ref_path = Path(reference or CHARACTER_REF)
    if not ref_path.exists():
        ref_path = Path(__file__).resolve().parent.parent / "data" / "master_reference.png"

    if ref_path.exists():
        ref_img = Image.open(ref_path).convert("RGBA")
        canvas = Image.new("RGB", (_W, _H), (135, 206, 235))  # cheerful preschool sky blue

        w_target = int(_W * 0.75)
        h_target = int(ref_img.height * (w_target / ref_img.width))
        if h_target > int(_H * 0.95):
            h_target = int(_H * 0.95)
            w_target = int(ref_img.width * (h_target / ref_img.height))

        resized_ref = ref_img.resize((w_target, h_target), Image.Resampling.LANCZOS)
        x_offset = (_W - w_target) // 2
        y_offset = (_H - h_target) // 2

        if resized_ref.mode == "RGBA":
            canvas.paste(resized_ref, (x_offset, y_offset), resized_ref)
        else:
            canvas.paste(resized_ref, (x_offset, y_offset))

        canvas.save(dest, "JPEG", quality=95)
        return dest

    raise RuntimeError(f"Could not generate scene image for scene {sid} - no image source available.")


def generate_all_gemini(scenes: list, out_dir: Path,
                        reference: Path | None = None, on_scene=None) -> dict:
    """
    Gemini image model. Character consistency comes from sending reference
    images with every request: the master character sheet plus the first
    finished scene (already in show style). Cached per scene like Leonardo.
    """
    from pipeline import gemini
    out_dir.mkdir(parents=True, exist_ok=True)
    reference = Path(reference or CHARACTER_REF)
    if not reference.exists():
        raise FileNotFoundError(
            f"Character reference not found at {reference}. Add the Toto+Mimi "
            "character sheet before generating scenes; text-only generation causes character drift."
        )
    results, anchor = {}, None
    for scene in scenes:
        sid = scene["id"]
        dest = out_dir / f"scene_{sid:02d}.jpg"
        if not dest.exists():
            refs = [reference] + ([anchor] if anchor else [])
            prompt = (
                "Draw a new 16:9 frame for a children's cartoon. Keep Toto and Mimi exactly "
                "as in the reference image(s): same faces, colours and outfits.\n"
                f"Scene: {_build_prompt(scene)}.\n"
                f"Avoid: {IMAGE_NEGATIVE}."
            )
            print(f"   Scene {sid}: {scene['title']!r} - Gemini image...")
            try:
                gemini.image(prompt, refs, dest)
                print(f"   Scene {sid}: [OK] saved {dest.name}")
            except (Exception, SystemExit) as e:
                print(f"   Scene {sid}: [WARN] Gemini image unavailable ({e}); generating from master reference (100% Free)...")
                _generate_fallback_image(scene, dest, reference)
                print(f"   Scene {sid}: [OK] saved fallback {dest.name}")
        else:
            print(f"   Scene {sid}: cached {dest.name}")
        results[sid] = dest
        anchor = anchor or dest
        if on_scene:
            on_scene(len(results), len(scenes))
    return results


def generate_all_leonardo(scenes: list, out_dir: Path,
                          reference: Path | None = None, on_scene=None) -> dict:
    """
    Generate images for all scenes, holding the characters consistent.

    Returns {scene_id: Path}. Scenes that already have a downloaded file are
    skipped, so a re-run only fills the gaps (delete a bad image to redo it).
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    reference = Path(reference or CHARACTER_REF)
    if not reference.exists():
        raise FileNotFoundError(
            f"Character reference not found at {reference}. Add the Toto+Mimi "
            "character sheet before generating scenes; text-only generation causes character drift."
        )
    refs = _load_refs(out_dir)
    results = {}

    # 1. Make sure we have an uploaded master reference. Cached across runs so
    #    a resume does not re-upload the same character sheet.
    if not refs.get("master_init_image_id"):
        print(f"   Uploading character reference {reference.name}...")
        refs["master_init_image_id"] = upload_reference(reference)
        _save_refs(out_dir, refs)
        print(f"   Reference uploaded ({refs['master_init_image_id'][:8]}...)")

    master_id = refs.get("master_init_image_id")
    anchor_id = refs.get("anchor_generated_id")   # generated scene 1

    for scene in scenes:
        sid = scene["id"]
        dest = out_dir / f"scene_{sid:02d}.jpg"

        if dest.exists():
            print(f"   Scene {sid}: cached {dest.name}")
            results[sid] = dest
            continue

        # 2. Pick the reference for THIS scene.
        #    Prefer the generated anchor (already in show style); fall back to
        #    the uploaded sheet; fall back again to no reference at all.
        if anchor_id:
            controlnets = _controlnet(anchor_id, "GENERATED")
            ref_note = "anchored to scene 1"
        elif master_id:
            controlnets = _controlnet(master_id, "UPLOADED")
            ref_note = "anchored to character sheet"
        else:
            controlnets = None
            ref_note = "NO reference"

        print(f"   Scene {sid}: {scene['title']!r} - submitting ({ref_note})...")
        prompt = _build_prompt(scene)

        try:
            gen_id = _post_generation(prompt, IMAGE_NEGATIVE, controlnets)
            url, generated_id = _wait_for_image(gen_id)
            _download(url, dest)
            print(f"   Scene {sid}: [OK] saved {dest.name}")
        except (Exception, SystemExit) as e:
            print(f"   Scene {sid}: [ERROR] - {e}")
            raise

        # 3. The first successful scene becomes the anchor for all the rest.
        if not anchor_id:
            anchor_id = generated_id
            refs["anchor_generated_id"] = anchor_id
            refs["anchor_scene_id"] = sid
            _save_refs(out_dir, refs)
            print(f"   Scene {sid} is now the character anchor for later scenes")

        results[sid] = dest
        if on_scene:
            on_scene(len(results), len(scenes))
        time.sleep(1)   # polite rate-limit buffer

    return results
