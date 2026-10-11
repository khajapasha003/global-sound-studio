"""
TEST 4 - KLING AI  --  pipeline step 5, image-to-video clips
───────────────────────────────────────────────────────────
  4.1  the JWT built by video._make_jwt() is structurally valid + signed right
  4.2  that JWT is accepted by the API (task list endpoint, read-only)
  4.3  the request body video._submit_clip() would send is well-formed (offline)

NO CLIP IS GENERATED. This test spends zero credits.
Run alone:  python tests/test_4_kling.py
"""
import base64, hashlib, hmac, json, time
import tempfile
from pathlib import Path
from unittest.mock import patch
import requests
from _harness import ok, bad, skip, is_placeholder

_BASE = "https://api.klingai.com"


def _keys_ready():
    from config import KLING_ACCESS_KEY, KLING_SECRET_KEY
    return not (is_placeholder(KLING_ACCESS_KEY) or is_placeholder(KLING_SECRET_KEY))


def test_jwt_structure():
    """Decode our own JWT and verify header, claims and HMAC signature."""
    if not _keys_ready():
        return skip("4.1  JWT build", "KLING_ACCESS_KEY / KLING_SECRET_KEY not set")
    from pipeline.video import _make_jwt
    from config import KLING_ACCESS_KEY, KLING_SECRET_KEY

    token = _make_jwt()
    parts = token.split(".")
    if len(parts) != 3:
        return bad("4.1  JWT build", f"expected 3 dot-separated parts, got {len(parts)}",
                   "Check _make_jwt() in pipeline/video.py")

    def _b64(s):
        return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))

    header = json.loads(_b64(parts[0]))
    payload = json.loads(_b64(parts[1]))

    problems = []
    if header.get("alg") != "HS256":
        problems.append(f"alg={header.get('alg')} (want HS256)")
    if payload.get("iss") != KLING_ACCESS_KEY:
        problems.append("iss != KLING_ACCESS_KEY")
    now = int(time.time())
    if not (payload.get("exp", 0) > now):
        problems.append("token already expired")
    if payload.get("nbf", now) > now:
        problems.append("nbf is in the future")

    # re-sign and compare
    msg = (parts[0] + "." + parts[1]).encode()
    expected = base64.urlsafe_b64encode(
        hmac.new(KLING_SECRET_KEY.encode(), msg, hashlib.sha256).digest()
    ).rstrip(b"=").decode()
    if expected != parts[2]:
        problems.append("HMAC signature mismatch")

    if problems:
        return bad("4.1  JWT build", "; ".join(problems),
                   "Fix _make_jwt() in pipeline/video.py")
    ttl = payload["exp"] - now
    return ok("4.1  JWT build", f"HS256 valid, signature verified, expires in {ttl}s")


def test_api_accepts_jwt():
    """Read-only task list. Proves the key pair is live without making a video."""
    if not _keys_ready():
        return skip("4.2  API accepts JWT", "Kling keys not set")
    from pipeline.video import _headers
    try:
        r = requests.get(f"{_BASE}/v1/videos/image2video",
                         headers=_headers(),
                         params={"pageNum": 1, "pageSize": 1},
                         timeout=25)
    except requests.RequestException as e:
        return bad("4.2  API accepts JWT", f"network error: {e}",
                   "Check internet; api.klingai.com may be blocked on your network")

    if r.status_code in (401, 403):
        return bad("4.2  API accepts JWT", f"HTTP {r.status_code} - credentials rejected",
                   "Regenerate the Access/Secret pair in the Kling console and update .env. "
                   "Also confirm your machine clock is correct - a skewed clock invalidates the JWT.")
    if r.status_code != 200:
        return bad("4.2  API accepts JWT", f"HTTP {r.status_code}: {r.text[:200]}", "")

    body = r.json()
    if body.get("code") != 0:
        return bad("4.2  API accepts JWT",
                   f"code={body.get('code')} msg={body.get('message')}",
                   "Non-zero code means the API rejected the request even though HTTP was 200")
    data = body.get("data") or []
    return ok("4.2  API accepts JWT",
              f"authenticated; {len(data)} recent task(s) visible")


def test_request_body():
    """Offline: capture the exact body _submit_clip posts, with no network call."""
    from pipeline import video
    from config import VIDEO_NEGATIVE, CLIP_SECONDS
    prompt = video._motion_prompt({
        "prompt": "Toto and Mimi clap beside one mango",
        "motion": "they clap once, medium shot, gentle push in",
    })
    response = type("Response", (), {
        "raise_for_status": lambda self: None,
        "json": lambda self: {"code": 0, "data": {"task_id": "test-task"}},
    })()
    problems = []
    with tempfile.TemporaryDirectory() as directory:
        image = Path(directory) / "frame.jpg"
        image.write_bytes(b"test frame")
        with patch.object(video, "_headers", return_value={}), \
                patch.object(video.requests, "post", return_value=response) as post:
            task_id = video._submit_clip(image, prompt)
    body = post.call_args.kwargs["json"]
    if video._BASE != _BASE:
        problems.append(f"base URL is {video._BASE}")
    if task_id != "test-task":
        problems.append(f"unexpected task id {task_id}")
    if body["prompt"] != prompt:
        problems.append("character/action constraints were not sent to Kling")
    if body["negative_prompt"] != VIDEO_NEGATIVE:
        problems.append("negative prompt was not sent to Kling")
    if not isinstance(body["duration"], str):
        problems.append("duration must be a string")
    if CLIP_SECONDS not in (5, 10):
        problems.append(f"CLIP_SECONDS={CLIP_SECONDS}; Kling accepts 5 or 10")
    for required in ("exact Toto and Mimi designs", "Exactly one Toto and one Mimi",
                     "each described prop appears once", "duplicate props"):
        if required.lower() not in prompt.lower():
            problems.append(f"motion prompt misses {required!r}")
    if "duplicate items" not in body["negative_prompt"] or "duplicated characters" not in body["negative_prompt"]:
        problems.append("negative prompt does not exclude duplicate objects and characters")
    if problems:
        return bad("4.3  request body", "; ".join(problems),
                   "Fix config.py / pipeline/video.py")
    return ok("4.3  request body",
              f"model=kling-v1 mode=std duration={CLIP_SECONDS}s, negative prompt "
              f"{len(VIDEO_NEGATIVE)} chars")


def run():
    from _harness import timed
    return [timed(test_jwt_structure), timed(test_api_accepts_jwt),
            timed(test_request_body)]


if __name__ == "__main__":
    from run_all import report
    report("TEST 4 - KLING", run())
