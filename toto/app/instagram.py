"""
app/instagram.py
────────────────
Publish the Shorts to Instagram Reels via the Instagram Graph API.

⚠️  READ THIS BEFORE USING - two hard platform constraints, not code problems:

1. INSTAGRAM DOWNLOADS THE VIDEO FROM A PUBLIC URL.
   You cannot hand it a file from this PC. `video_url` must be reachable from
   Meta's servers over plain HTTPS, with no login. Host the mp4 on S3 /
   Cloudinary / any static host first, then pass that URL here.

2. YOUR META APP NEEDS `instagram_content_publish` VIA APP REVIEW.
   A Business/Creator IG account linked to a Facebook Page is necessary but not
   sufficient - Meta must approve the permission before publishing works for
   accounts other than your own test users.

Publishing is a three-step handshake, not one call:
    create container  →  poll until FINISHED  →  publish container

Rate limit: 25 published posts per IG account per rolling 24 hours.
"""
import os, time
import requests

import config
from config import IG_ACCESS_TOKEN, ig_user_id, ALL_LANGUAGES as LANGUAGES
from app import db

# Meta versions the Graph API and retires old versions on a schedule.
# Override with IG_GRAPH_VERSION in .env when Meta deprecates this one.
from config import META_GRAPH_VERSION as GRAPH_VERSION   # v25.0 unless toto.env says otherwise
_BASE = f"https://graph.facebook.com/{GRAPH_VERSION}"

# Reels specs Meta enforces on upload
MAX_SECONDS = 15 * 60
MIN_SECONDS = 3
DAILY_LIMIT = 25


class InstagramError(RuntimeError):
    """Raised for any Meta-side rejection, with the API message attached."""


def _access_token() -> str:
    return globals().get("IG_ACCESS_TOKEN") or getattr(config, "IG_ACCESS_TOKEN", None) or os.getenv("IG_ACCESS_TOKEN") or db.get_config("IG_ACCESS_TOKEN", "") or ""


def _require_config(lang: str):
    tok = _access_token()
    if not tok:
        raise InstagramError(
            "IG_ACCESS_TOKEN not set in .env. Generate a long-lived Page "
            "access token in the Meta developer console."
        )
    uid = ig_user_id(lang) or db.get_config("IG_USER_ID_TE", "") or db.get_config("META_PAGE_ID", "")
    if not uid:
        env = LANGUAGES[lang]["ig_user_env"]
        raise InstagramError(
            f"{env} not set in .env. Find the Instagram business user id with:\n"
            f"  GET {_BASE}/me/accounts  then  GET {_BASE}/<page-id>"
            f"?fields=instagram_business_account"
        )
    return uid


def check_config(lang: str) -> dict:
    """Non-raising config probe, used by the dashboard and the tests."""
    problems = []
    if not _access_token():
        problems.append("IG_ACCESS_TOKEN missing")
    if not (ig_user_id(lang) or db.get_config("IG_USER_ID_TE", "") or db.get_config("META_PAGE_ID", "")):
        problems.append(f"{LANGUAGES[lang]['ig_user_env']} missing")
    return {"lang": lang, "ready": not problems, "problems": problems}


def account_info(lang: str) -> dict:
    """Confirm the token really controls this IG account. Read-only."""
    uid = _require_config(lang)
    r = requests.get(
        f"{_BASE}/{uid}",
        params={"fields": "username,followers_count,media_count",
                "access_token": _access_token()},
        timeout=20,
    )
    body = r.json()
    if r.status_code != 200:
        raise InstagramError(_explain(body))
    return body


def _explain(body: dict) -> str:
    """Turn Meta's error envelope into something actionable."""
    err = body.get("error", {})
    msg = err.get("message", str(body))
    code = err.get("code")
    hints = {
        190: "Access token is invalid or expired - regenerate a long-lived token.",
        200: "Missing permission. instagram_content_publish needs Meta App Review.",
        10:  "The app does not have permission for this action (App Review).",
        4:   "Rate limit reached - Instagram allows 25 posts per 24 hours.",
        100: "Bad parameter - most often video_url is not publicly reachable.",
    }
    hint = hints.get(code)
    return f"Instagram error {code}: {msg}" + (f"\n  → {hint}" if hint else "")


def _create_container(uid: str, video_url: str, caption: str,
                      share_to_feed: bool = True) -> str:
    r = requests.post(
        f"{_BASE}/{uid}/media",
        data={
            "media_type": "REELS",
            "video_url": video_url,
            "caption": caption[:2200],       # Meta truncates past 2200 chars
            "share_to_feed": str(share_to_feed).lower(),
            "access_token": _access_token(),
        },
        timeout=60,
    )
    body = r.json()
    if r.status_code != 200 or "id" not in body:
        raise InstagramError(_explain(body))
    return body["id"]


def _wait_ready(creation_id: str, timeout: int = 300, poll: int = 10) -> None:
    """
    Instagram transcodes asynchronously. Publishing before it finishes fails,
    so poll status_code until FINISHED.
    """
    deadline = time.time() + timeout
    last = "UNKNOWN"
    while time.time() < deadline:
        r = requests.get(
            f"{_BASE}/{creation_id}",
            params={"fields": "status_code,status", "access_token": _access_token()},
            timeout=20,
        )
        body = r.json()
        if r.status_code != 200:
            raise InstagramError(_explain(body))
        last = body.get("status_code", "UNKNOWN")
        if last == "FINISHED":
            return
        if last == "ERROR":
            raise InstagramError(
                f"Instagram could not process the video: {body.get('status')}\n"
                "  → Check it is 9:16, mp4/mov, 3s-15min, and the URL is public."
            )
        time.sleep(poll)
    raise InstagramError(
        f"Timed out after {timeout}s waiting for Instagram to process the video "
        f"(last status: {last})"
    )


def _publish(uid: str, creation_id: str) -> dict:
    r = requests.post(
        f"{_BASE}/{uid}/media_publish",
        data={"creation_id": creation_id, "access_token": _access_token()},
        timeout=60,
    )
    body = r.json()
    if r.status_code != 200 or "id" not in body:
        raise InstagramError(_explain(body))
    return body


def remaining_quota(lang: str) -> int | None:
    """How many more posts Instagram will accept in this 24h window."""
    uid = _require_config(lang)
    r = requests.get(
        f"{_BASE}/{uid}/content_publishing_limit",
        params={"fields": "config,quota_usage", "access_token": _access_token()},
        timeout=20,
    )
    if r.status_code != 200:
        return None
    data = (r.json().get("data") or [{}])[0]
    used = data.get("quota_usage", 0)
    cap = (data.get("config") or {}).get("quota_total", DAILY_LIMIT)
    return max(0, cap - used)


def publish_reel(lang: str, video_url: str, caption: str,
                 video_id: int | None = None, db_path=None) -> dict:
    """
    Full publish flow for one Reel.

    lang      - which IG account (each language may have its own)
    video_url - PUBLIC https URL to the mp4. A local path will not work.
    video_id  - our internal videos.id, so the result is recorded against it
    """
    # Validate the ARGUMENT before the environment: passing a local path is a
    # caller bug, and the caller deserves that message whether or not the
    # Instagram credentials happen to be configured yet.
    if not str(video_url).lower().startswith("https://"):
        raise InstagramError(
            f"video_url must be a public https URL, got {video_url!r}.\n"
            "  → Instagram downloads the file from its own servers; it cannot "
            "read a path on this PC. Upload the mp4 to a static host first."
        )

    uid = _require_config(lang)

    try:
        creation_id = _create_container(uid, video_url, caption)
        _wait_ready(creation_id)
        result = _publish(uid, creation_id)
    except InstagramError as e:
        if video_id is not None:
            _record(video_id, None, "", "failed", str(e), db_path)
        db.log(f"Instagram publish failed ({lang}): {e}",
               level="error", lang=lang, path=db_path)
        raise

    media_id = result["id"]
    permalink = ""
    try:
        pr = requests.get(f"{_BASE}/{media_id}",
                          params={"fields": "permalink",
                                  "access_token": _access_token()},
                          timeout=20)
        if pr.status_code == 200:
            permalink = pr.json().get("permalink", "")
    except requests.RequestException:
        pass   # the post is already live; a missing permalink is cosmetic

    if video_id is not None:
        _record(video_id, media_id, permalink, "published", "", db_path)
    db.log(f"Instagram Reel published ({lang}): {permalink or media_id}",
           level="info", lang=lang, path=db_path)
    return {"media_id": media_id, "permalink": permalink, "lang": lang}


def _record(video_id: int, media_id, permalink: str, status: str,
            error: str, db_path=None):
    from app import data_manager
    data_manager.update_video(video_id, ig_status=status, error=error if status == "failed" else "")
    
    # Check if we are in Supabase mode
    if os.environ.get("STORAGE_BACKEND") == "supabase":
        from app.supabase_db import request
        request("POST", "/ig_posts", data={
            "video_id": video_id,
            "ig_media_id": media_id,
            "permalink": permalink,
            "status": status,
            "error": error,
            "posted_at": db.now() if status == "published" else None
        })
    else:
        with db.connect(db_path) as c:
            c.execute(
                "INSERT INTO ig_posts (video_id, ig_media_id, permalink, status, "
                "error, posted_at) VALUES (?,?,?,?,?,?)",
                (video_id, media_id, permalink, status, error,
                 db.now() if status == "published" else None),
            )



def caption_for(title: str, lang: str, tags: list[str] | None = None) -> str:
    """
    Build a Reel caption. Instagram weights the first line and the hashtags,
    so lead with the title and keep the tag block short and specific.
    """
    base = LANGUAGES[lang]["name"]
    tags = tags or []
    core = ["totomimi", "kidssongs", "nurseryrhymes", base.lower(), "kidsvideo"]
    seen, out = set(), []
    for t in core + [str(t).replace(" ", "").lower() for t in tags]:
        if t and t not in seen:
            seen.add(t)
            out.append("#" + t)
        if len(out) >= 15:
            break
    return f"{title}\n\nA {base} song for little ones from Toto & Mimi.\n\n" + " ".join(out)
