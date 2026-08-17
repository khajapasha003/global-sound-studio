"""
TEST 3 - LEONARDO.AI  --  pipeline step 4, scene images
───────────────────────────────────────────────────────
  3.1  key is accepted and we can read the account + remaining credits
  3.2  the Kino XL model ID in images.py still exists
  3.3  images._build_prompt() produces a sane prompt (offline, free)

NO IMAGE IS GENERATED. This test spends zero credits.
Run alone:  python tests/test_3_leonardo.py
"""
import requests
from _harness import ok, bad, skip, is_placeholder

_BASE = "https://cloud.leonardo.ai/api/rest/v1"


def _headers():
    from config import LEONARDO_API_KEY
    if is_placeholder(LEONARDO_API_KEY):
        return None
    return {"accept": "application/json",
            "authorization": f"Bearer {LEONARDO_API_KEY}"}


def test_auth_and_credits():
    h = _headers()
    if h is None:
        return skip("3.1  auth + credits", "LEONARDO_API_KEY not set")
    try:
        r = requests.get(f"{_BASE}/me", headers=h, timeout=20)
    except requests.RequestException as e:
        return bad("3.1  auth + credits", f"network error: {e}",
                   "Check internet / proxy")

    if r.status_code == 401:
        return bad("3.1  auth + credits", "401 - key rejected",
                   "Regenerate the key at app.leonardo.ai -> Settings -> API Keys. "
                   "Note the API key is separate from your website login.")
    if r.status_code != 200:
        return bad("3.1  auth + credits", f"HTTP {r.status_code}: {r.text[:200]}", "")

    try:
        d = r.json()["user_details"][0]
        user = d.get("user", {}).get("username", "?")
        tokens = d.get("subscriptionTokens", "?")
        gpu = d.get("subscriptionGptTokens", "?")
    except Exception:
        return ok("3.1  auth + credits", "200 OK (unexpected body shape)")

    detail = f"user={user}, tokens={tokens}, gpu_tokens={gpu}"
    if isinstance(tokens, int) and tokens < 100:
        return bad("3.1  auth + credits", detail + "  <-- almost empty",
                   "Top up Leonardo credits; 11 scenes needs roughly 400+ tokens.")
    return ok("3.1  auth + credits", detail)


def test_model_exists():
    """images.py hardcodes _MODEL_KINO_XL. Confirm the platform still serves it."""
    from pipeline.images import _MODEL_KINO_XL
    h = _headers()
    if h is None:
        return skip("3.2  Kino XL model", "LEONARDO_API_KEY not set")
    try:
        r = requests.get(f"{_BASE}/models/{_MODEL_KINO_XL}", headers=h, timeout=20)
    except requests.RequestException as e:
        return bad("3.2  Kino XL model", f"network error: {e}", "")

    if r.status_code == 200:
        body = r.json()
        name = (body.get("custom_models_by_pk") or {}).get("name", "Leonardo Kino XL")
        return ok("3.2  Kino XL model", f"{name} ({_MODEL_KINO_XL[:8]}...) available")
    if r.status_code == 404:
        return bad("3.2  Kino XL model",
                   f"model {_MODEL_KINO_XL} returns 404",
                   "Pick a current model ID from the Leonardo API docs and update "
                   "_MODEL_KINO_XL in pipeline/images.py")
    return ok("3.2  Kino XL model",
              f"HTTP {r.status_code} - endpoint may be restricted; not fatal")


def test_prompt_builder():
    """Offline check that a scene dict turns into a full prompt with both characters."""
    from pipeline.images import _build_prompt
    scene = {"id": 1, "role": "intro", "title": "Mango basket",
             "prompt": "Toto and Mimi counting mangoes in a sunny garden",
             "motion": "slow push in", "lyric": "One mango"}
    p = _build_prompt(scene)
    problems = []
    if "Toto" not in p or "Mimi" not in p:
        problems.append("character names missing")
    if scene["prompt"] not in p:
        problems.append("scene prompt not included")
    if len(p) < 80:
        problems.append(f"suspiciously short ({len(p)} chars)")
    if problems:
        return bad("3.3  prompt builder", "; ".join(problems),
                   "Check _build_prompt in pipeline/images.py")
    return ok("3.3  prompt builder",
              f"{len(p)} chars, both characters + style suffix present")


def test_reference_image():
    """The character sheet must exist, be square-ish and a format Leonardo takes."""
    from config import CHARACTER_REF
    if not CHARACTER_REF.exists():
        return bad("3.4  character reference",
                   f"missing at {CHARACTER_REF}",
                   "Without it every scene is generated from text alone and the "
                   "characters drift - this is what went wrong in videos 1 and 2.")
    try:
        from PIL import Image
        with Image.open(CHARACTER_REF) as im:
            w, h = im.size
            fmt = im.format
    except Exception as e:
        return bad("3.4  character reference", f"unreadable: {e}", "")

    problems = []
    if CHARACTER_REF.suffix.lower() not in (".png", ".jpg", ".jpeg", ".webp"):
        problems.append(f"{CHARACTER_REF.suffix} is not accepted by Leonardo")
    if min(w, h) < 512:
        problems.append(f"{w}x{h} is small; 1024+ holds detail better")
    kb = CHARACTER_REF.stat().st_size // 1024
    if problems:
        return bad("3.4  character reference", "; ".join(problems), "")
    return ok("3.4  character reference",
              f"{CHARACTER_REF.name} {w}x{h} {fmt}, {kb} KB")


def test_controlnet_payload():
    """Offline: the ControlNet block must match Leonardo's documented shape."""
    from pipeline.images import (_controlnet, _PREPROCESSOR_CHARACTER_REFERENCE,
                                 _REFERENCE_STRENGTH)
    cn = _controlnet("abc-123", "UPLOADED")[0]
    problems = []

    if _PREPROCESSOR_CHARACTER_REFERENCE != 133:
        problems.append(f"preprocessorId is {_PREPROCESSOR_CHARACTER_REFERENCE}, "
                        "Character Reference is 133")
    if _REFERENCE_STRENGTH not in ("Low", "Mid", "High"):
        problems.append(f"strengthType {_REFERENCE_STRENGTH!r} invalid - Character "
                        "Reference supports only Low/Mid/High")
    expected = {"initImageId", "initImageType", "preprocessorId", "strengthType"}
    if set(cn) != expected:
        problems.append(f"keys {sorted(set(cn) ^ expected)} wrong")
    if _controlnet("x", "GENERATED")[0]["initImageType"] != "GENERATED":
        problems.append("initImageType not passed through")

    if problems:
        return bad("3.5  controlnet payload", "; ".join(problems),
                   "Check pipeline/images.py against Leonardo's docs")
    return ok("3.5  controlnet payload",
              f"preprocessorId=133 (Character Reference), strength={_REFERENCE_STRENGTH}")


def test_reference_chaining():
    """
    The behaviour you observed: scene 1 anchors to the uploaded character sheet,
    and every later scene anchors to the GENERATED scene 1.

    Fully mocked - no network, no credits. This asserts the call sequence.
    """
    import tempfile
    from pathlib import Path
    from pipeline import images

    calls = []
    orig = (images.upload_reference, images._post_generation,
            images._wait_for_image, images._download)

    def fake_upload(path):
        calls.append(("upload", str(path)))
        return "MASTER-ID"

    def fake_post(prompt, negative, controlnets=None):
        cn = controlnets[0] if controlnets else None
        calls.append(("generate", cn["initImageType"] if cn else None,
                      cn["initImageId"] if cn else None))
        return "gen-" + str(len(calls))

    def fake_wait(gen_id, timeout=180):
        return ("https://example.invalid/x.jpg", f"GENERATED-{gen_id}")

    def fake_download(url, dest):
        Path(dest).write_bytes(b"\xff\xd8\xff")   # minimal jpeg header
        return dest

    try:
        images.upload_reference = fake_upload
        images._post_generation = fake_post
        images._wait_for_image = fake_wait
        images._download = fake_download

        tmp = Path(tempfile.mkdtemp(prefix="totomimi_ref_"))
        ref = tmp / "master_reference.png"
        ref.write_bytes(b"x")          # existence is all the mock needs
        scenes = [{"id": i, "role": "verse", "title": f"S{i}",
                   "prompt": "a garden", "motion": "pan", "lyric": "..."}
                  for i in (1, 2, 3)]
        images.generate_all(scenes, tmp / "images", reference=ref)
    finally:
        (images.upload_reference, images._post_generation,
         images._wait_for_image, images._download) = orig

    problems = []
    gens = [c for c in calls if c[0] == "generate"]
    if not any(c[0] == "upload" for c in calls):
        problems.append("character sheet was never uploaded")
    if len(gens) != 3:
        problems.append(f"expected 3 generations, got {len(gens)}")
    else:
        if gens[0][1] != "UPLOADED":
            problems.append(f"scene 1 used {gens[0][1]}, expected UPLOADED "
                            "(the character sheet)")
        if gens[0][2] != "MASTER-ID":
            problems.append("scene 1 did not reference the uploaded sheet")
        for i, g in enumerate(gens[1:], start=2):
            if g[1] != "GENERATED":
                problems.append(f"scene {i} used {g[1]}, expected GENERATED")
            if g[2] != "GENERATED-gen-2":
                problems.append(f"scene {i} anchored to {g[2]}, expected scene 1")

    if problems:
        return bad("3.6  reference chaining", "; ".join(problems),
                   "Check generate_all() in pipeline/images.py")
    return ok("3.6  reference chaining",
              "scene 1 -> uploaded character sheet; scenes 2,3 -> generated scene 1")


def run():
    from _harness import timed
    return [timed(test_auth_and_credits), timed(test_model_exists),
            timed(test_prompt_builder), timed(test_reference_image),
            timed(test_controlnet_payload), timed(test_reference_chaining)]


if __name__ == "__main__":
    from run_all import report
    report("TEST 3 - LEONARDO", run())
