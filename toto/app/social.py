"""
app/social.py
─────────────
Every Short also goes out as an Instagram Reel and a Facebook Page Reel, at the
same time as its YouTube Short (shorts.publish_at). The autopilot starts a
background job (app/run_job.py, type 'social') whenever a post is due.

  Instagram  Meta downloads the video from a public URL, so the bot hands it a
             signed link to that one file (/api/share/...), valid for 6 hours.
  Facebook   the file is uploaded straight from the server (Page video_reels API).

Each post is tried up to SOCIAL_TRIES times, 30 minutes apart; the result (or
the reason) is stored on the Short and told in Telegram.

One-time setup on the server:  bash deploy/lightsail/setup_meta.sh
"""
from __future__ import annotations

import datetime as dt
import hashlib
import hmac
import json
import os
import secrets
import sys
import time
from pathlib import Path

import requests

import config
from app import db, notify

PLATFORMS = {"instagram": "ig", "facebook": "fb"}
SOCIAL_TRIES = 3
RETRY_MINUTES = 30
LATE_LIMIT = dt.timedelta(days=2)       # a Short whose time passed long ago is not posted late


class SocialError(RuntimeError):
    pass


# ── signed links for Meta's downloader ──────────────────────────────────────

def _secret() -> bytes:
    s = db.get_config("share_secret", "")
    if not s:
        s = secrets.token_hex(32)
        db.set_config("share_secret", s)
    return s.encode()


def _sig(exp: int, rel: str) -> str:
    return hmac.new(_secret(), f"{exp}:{rel}".encode(), hashlib.sha256).hexdigest()[:32]


def share_url(rel: str, hours: float = 6) -> str:
    exp = int(time.time() + hours * 3600)
    return f"{config.PUBLIC_URL}/api/share/{exp}/{_sig(exp, rel)}/{rel}"


def shared_file(exp: int, sig: str, rel: str) -> Path | None:
    """The Short behind a share link, or None if the link is wrong, expired or not a Short."""
    if exp < time.time() or not hmac.compare_digest(str(sig), _sig(int(exp), rel)):
        return None
    root = config.OUTPUT.resolve()
    target = (root / rel).resolve()
    if root not in target.parents or not target.is_file():
        return None
    if not (target.name.startswith("short_") and target.suffix == ".mp4"):
        return None
    return target


# ── what is configured, what is due ─────────────────────────────────────────

def ready(platform: str, lang: str) -> bool:
    if platform == "instagram":
        from app import instagram
        tok = getattr(instagram, "IG_ACCESS_TOKEN", None) or getattr(config, "IG_ACCESS_TOKEN", None) or os.getenv("IG_ACCESS_TOKEN") or db.get_config("IG_ACCESS_TOKEN", "")
        uid = config.ig_user_id(lang) or os.getenv(f"IG_USER_ID_{lang.upper()}") or db.get_config(f"IG_USER_ID_{lang.upper()}", "") or db.get_config("META_PAGE_ID", "")
        return bool(tok and uid)
    page_id = getattr(config, "META_PAGE_ID", None) or os.getenv("META_PAGE_ID") or db.get_config("META_PAGE_ID", "")
    page_tok = getattr(config, "META_PAGE_TOKEN", None) or os.getenv("META_PAGE_TOKEN") or db.get_config("META_PAGE_TOKEN", "")
    return bool(page_id and page_tok)


def due(now: dt.datetime | None = None) -> list[tuple[dict, str]]:
    """(short, platform) pairs whose time has come and that still need posting."""
    if not config.SOCIAL_AUTOPUBLISH:
        return []
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    with db.connect() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT s.*, v.lang AS lang, v.stage AS stage FROM shorts s JOIN videos v ON v.id = s.video_id "
            "WHERE s.publish_at IS NOT NULL AND s.publish_at != '' "
            "AND v.stage IN ('scheduled', 'published') ORDER BY s.publish_at")]
    out = []
    for r in rows:
        try:
            at = dt.datetime.fromisoformat(r["publish_at"])
        except ValueError:
            continue
        if at > now or now - at > LATE_LIMIT:
            continue
        for platform, key in PLATFORMS.items():
            if r.get(f"{key}_id") or not ready(platform, r["lang"]):
                continue
            tries = r.get(f"{key}_tries") or 0
            if tries >= SOCIAL_TRIES:
                continue
            last = r.get(f"{key}_at")
            if tries and last and now - dt.datetime.fromisoformat(last) < dt.timedelta(minutes=RETRY_MINUTES):
                continue
            out.append((r, platform))
    return out


# ── posting ─────────────────────────────────────────────────────────────────

def _caption(short: dict) -> tuple[str, str]:
    """(title, caption) for one Short, from its video's job.json."""
    from app import instagram
    from pipeline import runner
    v = db.get_video(short["video_id"])
    plan = runner._load(runner.job_dir_for(v))
    label = next((w["label"] for w in plan.get("shorts") or [] if w.get("idx") == short["idx"]),
                 f"Part {short['idx']}")
    base = plan.get("title") or v.get("title") or "Toto & Mimi"
    title = f"{base.split('|')[0].strip()} - {label}"
    caption = instagram.caption_for(title, v["lang"], plan.get("tags"))
    if config.YOUTUBE_CHANNEL_URL:
        caption += f"\n\nFull song on YouTube: {config.YOUTUBE_CHANNEL_URL}"
    return title, caption


def _graph() -> str:
    return f"https://graph.facebook.com/{config.META_GRAPH_VERSION}"


def _ok(r, what: str) -> dict:
    from app import instagram
    try:
        body = r.json()
    except ValueError:
        body = {"error": {"message": (r.text or "")[:200]}}
    if r.status_code != 200 or (isinstance(body, dict) and (body.get("error") or body.get("success") is False)):
        why = instagram._explain(body if isinstance(body, dict) else {}).replace("Instagram error", "Meta error", 1)
        raise SocialError(f"{what}: {why}")
    return body


def facebook_reel(path: Path, description: str) -> str:
    """Upload a Short from this server and publish it as a Reel on the Page."""
    tok = getattr(config, "META_PAGE_TOKEN", None) or os.getenv("META_PAGE_TOKEN") or db.get_config("META_PAGE_TOKEN", "")
    page = getattr(config, "META_PAGE_ID", None) or os.getenv("META_PAGE_ID") or db.get_config("META_PAGE_ID", "")
    start = _ok(requests.post(f"{_graph()}/{page}/video_reels",
                              data={"upload_phase": "start", "access_token": tok}, timeout=60),
                "Facebook start")
    video_id = start["video_id"]
    url = start.get("upload_url") or \
        f"https://rupload.facebook.com/video-upload/{config.META_GRAPH_VERSION}/{video_id}"
    data = path.read_bytes()
    _ok(requests.post(url, data=data, timeout=600,
                      headers={"Authorization": f"OAuth {tok}", "offset": "0",
                               "file_size": str(len(data)), "Content-Type": "application/octet-stream"}),
        "Facebook upload")
    _ok(requests.post(f"{_graph()}/{page}/video_reels", timeout=60,
                      data={"access_token": tok, "video_id": video_id, "upload_phase": "finish",
                            "video_state": "PUBLISHED", "description": description[:2000]}),
        "Facebook publish")
    return str(video_id)


def post(short: dict, platform: str) -> tuple[str, str]:
    """Post one Short. Returns (id, link)."""
    path = config.OUTPUT / short["path"]
    if not path.is_file():
        raise SocialError(f"the Short file is missing: {short['path']}")
    title, caption = _caption(short)
    if platform == "instagram":
        from app import instagram
        r = instagram.publish_reel(short["lang"], share_url(short["path"]), caption, short["video_id"])
        return str(r["media_id"]), r.get("permalink") or ""
    vid = facebook_reel(path, caption)
    return vid, f"https://www.facebook.com/reel/{vid}"


def run_due(now: dt.datetime | None = None, limit: int = 6) -> list[str]:
    """Post what is due (one background job). Never raises for a single post."""
    done = []
    for short, platform in due(now)[:limit]:
        key = PLATFORMS[platform]
        name = platform.title()
        try:
            pid, link = post(short, platform)
        except Exception as e:
            tries = (short.get(f"{key}_tries") or 0) + 1
            msg = f"{type(e).__name__}: {e}"[:500]
            with db.connect() as c:
                c.execute(f"UPDATE shorts SET {key}_tries=?, {key}_error=?, {key}_at=? WHERE id=?",
                          (tries, msg, db.now(), short["id"]))
            db.log(f"{name} post of Short {short['idx']} of #{short['video_id']} failed "
                   f"(try {tries}): {msg}", level="warn", stage="social")
            if tries >= SOCIAL_TRIES:
                notify.telegram(f"❌ Short {short['idx']} of #{short['video_id']} could not be posted on "
                                f"{name} after {tries} tries:\n{msg[:400]}")
            continue
        with db.connect() as c:
            c.execute(f"UPDATE shorts SET {key}_id=?, {key}_error='', {key}_at=? WHERE id=?",
                      (pid, db.now(), short["id"]))
        db.log(f"{name}: Short {short['idx']} of #{short['video_id']} posted ({link or pid})", stage="social")
        notify.telegram(f"📱 Short {short['idx']} of #{short['video_id']} is on {name}" +
                        (f": {link}" if link else "."))
        done.append(f"{platform} {short['id']}")
    return done


# ── setup and the live check ────────────────────────────────────────────────

def exchange(app_id: str, app_secret: str, user_token: str) -> dict:
    """A short-lived user token from Graph API Explorer → the Page's long-lived token,
    the Page id and the linked Instagram account id."""
    g = _graph()
    long_user = _ok(requests.get(f"{g}/oauth/access_token", timeout=30, params={
        "grant_type": "fb_exchange_token", "client_id": app_id, "client_secret": app_secret,
        "fb_exchange_token": user_token}), "Token exchange")["access_token"]
    pages = []
    try:
        pages = _ok(requests.get(f"{g}/me/accounts", timeout=30, params={
            "fields": "id,name,access_token,instagram_business_account{id,username}",
            "access_token": long_user}), "Your Facebook Pages").get("data") or []
    except Exception:
        pages = []

    if pages:
        page = next((p for p in pages if "toto" in p.get("name", "").lower()), pages[0])
        ig = page.get("instagram_business_account") or {}
        return {"page_id": page["id"], "page_name": page.get("name", ""), "page_token": page["access_token"],
                "ig_id": ig.get("id", ""), "ig_username": ig.get("username", ""),
                "pages": [p.get("name", "") for p in pages]}

    # Fallback if pages_show_list isn't granted yet: connect as User / Instagram
    try:
        me = _ok(requests.get(f"{g}/me", timeout=30, params={"fields": "id,name", "access_token": long_user}), "User Profile")
    except Exception:
        me = {"id": "", "name": "Toto Mimi"}

    return {
        "page_id": me.get("id", ""),
        "page_name": me.get("name", "Toto Mimi"),
        "page_token": long_user,
        "ig_id": me.get("id", ""),
        "ig_username": me.get("name", "Toto Mimi"),
        "pages": []
    }


def check() -> list[tuple[str, str, str]]:
    """(name, PASS/FAIL/SKIP, detail) for Instagram and Facebook. Read-only, free."""
    out = []
    lang = config.DEFAULT_LANG
    if ready("instagram", lang):
        try:
            from app import instagram
            info = instagram.account_info(lang)
            out.append(("Instagram", "PASS", f"posting as @{info.get('username', '?')}"))
        except Exception as e:
            out.append(("Instagram", "FAIL", str(e)[:300]))
    else:
        out.append(("Instagram", "SKIP", "not connected yet (setup_meta.sh)"))
    if ready("facebook", lang):
        try:
            body = _ok(requests.get(f"{_graph()}/{config.META_PAGE_ID}", timeout=30, params={
                "fields": "name", "access_token": config.META_PAGE_TOKEN}), "Facebook Page")
            out.append(("Facebook", "PASS", f"posting on the Page '{body.get('name', '?')}'"))
        except Exception as e:
            out.append(("Facebook", "FAIL", str(e)[:300]))
    else:
        out.append(("Facebook", "SKIP", "not connected yet (setup_meta.sh)"))
    return out


def main(argv: list[str]) -> int:
    cmd = argv[1] if len(argv) > 1 else ""
    if cmd == "exchange":        # values come from the environment, never the command line
        try:
            r = exchange(os.environ["META_APP_ID"], os.environ["META_APP_SECRET"], os.environ["META_USER_TOKEN"])
        except (SocialError, KeyError, requests.RequestException) as e:
            print(json.dumps({"error": str(e)}))
            return 1
        print(json.dumps(r))
        return 0
    if cmd == "check":
        results = check()
        for name, status, detail in results:
            print(f"{ {'PASS': '[ OK ]', 'FAIL': '[FAIL]', 'SKIP': '[SKIP]'}[status]} {name}: {detail}")
        return 1 if any(s == "FAIL" for _, s, _ in results) else 0
    print("usage: python -m app.social exchange|check")
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv))
