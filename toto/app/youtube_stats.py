"""
app/youtube_stats.py
────────────────────
Pull real numbers off YouTube and store one snapshot per day, so the dashboard
shows a growth curve instead of a single number with no context.

Two sources, both cheap:
  channels.list(mine=True)  -> subscribers, lifetime views, video count
  videos.list(id=...)       -> per-video views / likes / comments

Quota: ~1 unit per call. The daily free allowance is 10,000, so syncing four
channels every hour costs well under 1% of it.

Nothing here writes to YouTube.
"""
import datetime as dt

from config import LANGUAGES
from app import data_manager as db


def _client(lang: str):
    from pipeline.upload import _youtube_client
    return _youtube_client(lang)


def sync_channel(lang: str) -> dict:
    """
    Snapshot one channel's subscriber / view counts for today.
    Returns the numbers, or {"error": ...} if the channel is not authorised.
    """
    if lang not in LANGUAGES:
        raise KeyError(f"Unknown language {lang!r}")

    from pipeline.upload import token_path_for
    if not token_path_for(lang).exists():
        return {"lang": lang, "error": "not authorised - no token file yet"}

    try:
        yt = _client(lang)
        resp = yt.channels().list(part="snippet,statistics", mine=True).execute()
    except Exception as e:
        return {"lang": lang, "error": f"{type(e).__name__}: {e}"}

    items = resp.get("items") or []
    if not items:
        return {"lang": lang, "error": "token has no channel attached"}

    st = items[0].get("statistics", {})
    # hiddenSubscriberCount channels report no subscriberCount at all
    subs = int(st.get("subscriberCount", 0))
    views = int(st.get("viewCount", 0))
    count = int(st.get("videoCount", 0))

    db.record_channel_stats(lang, subs, views, count)
    return {
        "lang": lang,
        "channel": items[0]["snippet"]["title"],
        "subscribers": subs,
        "total_views": views,
        "video_count": count,
    }


def sync_videos(lang: str) -> dict:
    """
    Refresh per-video stats for every published video on one channel.
    YouTube accepts up to 50 ids per call, so this is 1 quota unit per 50 videos.
    """
    from pipeline.upload import token_path_for
    if not token_path_for(lang).exists():
        return {"lang": lang, "error": "not authorised - no token file yet"}

    # Note: list_videos is in data_manager.
    videos = [v for v in db.list_videos(lang=lang) if v.get("youtube_id")]
    if not videos:
        return {"lang": lang, "updated": 0, "note": "no published videos yet"}

    by_ytid = {v["youtube_id"]: v["id"] for v in videos}
    updated, errors = 0, []

    try:
        yt = _client(lang)
    except Exception as e:
        return {"lang": lang, "error": f"{type(e).__name__}: {e}"}

    ids = list(by_ytid)
    for i in range(0, len(ids), 50):
        chunk = ids[i:i + 50]
        try:
            resp = yt.videos().list(part="statistics",
                                    id=",".join(chunk)).execute()
        except Exception as e:
            errors.append(f"{type(e).__name__}: {e}")
            continue

        returned = set()
        for item in resp.get("items", []):
            returned.add(item["id"])
            s = item.get("statistics", {})
            db.record_video_stats(
                by_ytid[item["id"]],
                views=int(s.get("viewCount", 0)),
                likes=int(s.get("likeCount", 0)),
                comments=int(s.get("commentCount", 0)),
            )
            updated += 1

        # An id we asked about but got nothing back for is deleted or private.
        for missing in set(chunk) - returned:
            db.log(f"YouTube returned nothing for video {missing} - "
                   "it may be deleted or private",
                   level="warn", lang=lang)

    out = {"lang": lang, "updated": updated}
    if errors:
        out["errors"] = errors
    return out


def sync_all() -> dict:
    """Sync every authorised channel. Never raises - reports per language."""
    results = {"synced_at": db.now(), "channels": {}, "videos": {}}
    for lg in LANGUAGES:
        results["channels"][lg] = sync_channel(lg)
        results["videos"][lg] = sync_videos(lg)

    ok = sum(1 for r in results["channels"].values() if "error" not in r)
    db.log(f"Stats sync: {ok}/{len(LANGUAGES)} channels updated",
           level="info" if ok else "warn")
    return results


def mark_published() -> int:
    """
    Move scheduled videos to 'published' once their publish time has passed.
    The dashboard calls this so the release calendar stays honest without
    anyone editing state by hand.
    """
    moved = 0
    now = dt.datetime.now(dt.timezone.utc)
    for v in db.list_videos(stage="scheduled"):
        if not v.get("publish_at"):
            continue
        try:
            when = dt.datetime.fromisoformat(v["publish_at"])
        except ValueError:
            db.log(f"Video {v['id']} has an unparseable publish_at "
                   f"{v['publish_at']!r}", level="warn")
            continue
        if when.tzinfo is None:
            when = when.replace(tzinfo=dt.timezone.utc)
        if when <= now:
            db.set_stage(v["id"], "published")
            db.update_video(v["id"], published_at=when.isoformat())
            moved += 1
    return moved

def get_retention_scores() -> dict:
    """
    video_id -> latest 30-second retention % for published videos.

    The YouTube Data API does not expose audience retention, so these numbers
    are entered from YouTube Studio on the dashboard (MLA Rollout tab). No
    number is ever invented here: no entry means no score.
    """
    from app import db as sqlite_db
    with sqlite_db.connect() as c:
        rows = c.execute(
            "SELECT p.video_id, p.retention_30s FROM video_performance p "
            "JOIN (SELECT video_id, MAX(ts) t FROM video_performance WHERE platform='youtube' "
            "GROUP BY video_id) l ON l.video_id = p.video_id AND l.t = p.ts "
            "JOIN videos v ON v.id = p.video_id "
            "WHERE p.platform='youtube' AND p.retention_30s > 0 AND v.stage='published'").fetchall()
    return {r["video_id"]: r["retention_30s"] for r in rows}
