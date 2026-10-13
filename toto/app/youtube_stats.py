"""
app/youtube_stats.py
────────────────────
Pull real numbers off the single YouTube channel and store one snapshot per day,
so the dashboard shows a growth curve instead of a single number with no context.

Two sources, both cheap:
  channels.list(mine=True)  -> subscribers, lifetime views, video count
  videos.list(id=...)       -> per-video views / likes / comments

Quota: ~1 unit per call. Channel totals are fetched once; video stats are
refreshed separately for each localized upload.

Nothing here writes to YouTube.
"""
import datetime as dt

from config import DEFAULT_LANG, LANGUAGES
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

    db.record_channel_stats(DEFAULT_LANG, subs, views, count)
    return {
        "lang": DEFAULT_LANG,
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
    """Sync channel totals once and per-video stats for each language."""
    results = {"synced_at": db.now(), "channel": {}, "videos": {}}
    results["channel"] = sync_channel(DEFAULT_LANG)
    for lg in LANGUAGES:
        results["videos"][lg] = sync_videos(lg)

    ok = "error" not in results["channel"]
    db.log(f"Stats sync: {'channel updated' if ok else results['channel']['error']}; "
           f"video stats checked for {len(LANGUAGES)} languages",
           level="info" if ok else "warn")
    return results


def mark_published() -> int:
    """
    Move uploaded videos to 'published' once their publish time has passed.
    A publish time alone is not proof that YouTube accepted or published an
    upload; require the YouTube video id recorded after a successful upload.
    """
    moved = 0
    now = dt.datetime.now(dt.timezone.utc)
    for v in db.list_videos(stage="scheduled"):
        if not v.get("publish_at") or not v.get("youtube_id"):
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

def retention_at(rows: list, seconds: float, duration: float) -> float | None:
    """
    rows: YouTube Analytics [[elapsedVideoTimeRatio, audienceWatchRatio], ...]
    Returns the % of viewers still watching at `seconds` (the curve point nearest
    to seconds/duration), capped at 100 (audienceWatchRatio can exceed 1 when
    viewers rewind).
    """
    if not rows or duration <= 0:
        return None
    target = min(1.0, seconds / duration)
    ratio, watch = min(rows, key=lambda r: abs(float(r[0]) - target))
    return round(min(float(watch), 1.0) * 100, 1)


def sync_retention(lang: str, youtube_id: str, duration: float) -> float | None:
    """30-second retention for one video from the YouTube Analytics API."""
    from pipeline.upload import _get_credentials, token_path_for
    from googleapiclient.discovery import build
    if not token_path_for(lang).exists():
        return None
    analytics = build("youtubeAnalytics", "v2", credentials=_get_credentials(lang),
                      cache_discovery=False)
    resp = analytics.reports().query(
        ids="channel==MINE", startDate="2020-01-01", endDate=dt.date.today().isoformat(),
        metrics="audienceWatchRatio", dimensions="elapsedVideoTimeRatio",
        filters=f"video=={youtube_id}").execute()
    return retention_at(resp.get("rows") or [], 30, duration)


def sync_all_retention() -> int:
    """Store today's 30 s retention for every published video older than 2 days."""
    from app import db as sqlite_db
    stored = 0
    cutoff = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)
    for v in sqlite_db.list_videos(stage="published"):
        if not v.get("youtube_id") or not v.get("published_at"):
            continue
        try:
            if dt.datetime.fromisoformat(v["published_at"]) > cutoff:
                continue
            pct = sync_retention(v["lang"], v["youtube_id"], float(v["duration_sec"] or 0))
        except Exception as e:
            sqlite_db.log(f"Retention sync failed for video {v['id']}: {e}", level="warn")
            continue
        if pct is None:
            continue
        with sqlite_db.connect() as c:
            c.execute("INSERT OR REPLACE INTO video_performance (video_id, platform, retention_30s, ts) "
                      "VALUES (?,?,?,?)", (v["id"], "youtube", pct, sqlite_db.today()))
        stored += 1
    if stored:
        import asyncio
        from app.mla import automation
        try:
            asyncio.run(automation.check_rollout_stage())
        except RuntimeError:
            pass
    return stored


def get_retention_scores() -> dict:
    """
    video_id -> latest 30-second retention % for published videos.

    Filled daily from the YouTube Analytics API (sync_all_retention) or typed
    in on the dashboard's Rollout tab. No number is ever invented here: no
    entry means no score.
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
