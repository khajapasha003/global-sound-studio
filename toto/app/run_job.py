"""
app/run_job.py
──────────────
Entry point of one background job process:  python -m app.run_job <job_id>

Started by app/jobs.py. Runs the render or upload, records progress on the job
row, and leaves the video in a clear stage (or 'failed' with the reason).
"""
import json
import sys
import traceback

if sys.stdout and hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
if sys.stderr and hasattr(sys.stderr, "reconfigure"):
    try:
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

from app import db, telegram_bot


def main(job_id: int) -> int:
    job = db.get_job(job_id)
    if job is None:
        print(f"job {job_id} not found")
        return 1

    def progress(pct: int, msg: str):
        print(f"[{pct:3d}%] {msg}", flush=True)
        db.update_job(job_id, status="running", progress=int(pct), message=msg)

    if job["type"] == "social":               # Reels on Instagram/Facebook; each post handles its own errors
        from app import social
        try:
            done = social.run_due()
        except Exception as e:
            traceback.print_exc()
            db.update_job(job_id, status="failed", message=f"{type(e).__name__}: {e}"[:500])
            return 1
        db.update_job(job_id, status="completed", progress=100, result=json.dumps(done))
        return 0

    from pipeline import runner
    video_id = job["video_id"]
    try:
        if job["type"] == "render":
            result = runner.render(video_id, progress)
        elif job["type"] == "publish":
            result = runner.publish(video_id, progress)
        else:
            raise ValueError(f"unknown job type {job['type']}")
    except runner.NeedsInput as e:
        print(f"WAITING: {e}", flush=True)
        db.update_job(job_id, status="needs_input", message=str(e))
        _tell(lambda: telegram_bot.ask_for_song(video_id) if job["type"] == "render"
              else telegram_bot.notify_failed(video_id, "Upload", str(e)))
        return 0
    except (Exception, SystemExit) as e:
        # pipeline modules sys.exit() on a missing key; that must fail the job, not hang it
        traceback.print_exc()
        msg = str(e) if isinstance(e, SystemExit) else f"{type(e).__name__}: {e}"
        db.update_job(job_id, status="failed", message=msg[:500])
        if "(402)" in msg or "prepayment credits" in msg.lower():
            from app import spend
            spend.mark_depleted(f"{job['type']} of #{video_id}")
        from pipeline import gemini
        daily = isinstance(e, gemini.DailyLimit) or "DAILY limit for this model" in msg
        v = db.get_video(video_id)
        if v is not None and job["type"] == "render":
            db.set_stage(video_id, "failed", error=msg[:500])
        elif v is not None:
            # a failed upload leaves the video approved, so it can simply be retried
            db.update_video(video_id, error=msg[:500])
        db.log(f"{job['type']} job {job_id} for video {video_id} failed: {msg}", level="error",
               stage="jobs")
        if daily and job["type"] == "render" and v is not None:
            # not a fault: Google's per-day limit. Resume by itself after the reset;
            # shots already made are files on disk, so nothing is paid twice.
            from app import autopilot
            import datetime as dt
            from app import spend
            until = getattr(e, "resume_at", None) or gemini.next_reset()
            autopilot.wait_for_quota(video_id, until)
            made = spend.count("veo", (until - dt.timedelta(days=1)).isoformat()) if "Veo" in msg else None
            _tell(lambda: telegram_bot.send(
                f"⏳ #{video_id} paused for today.\n{msg[:400]}\n"
                + (f"Google allowed {made} Veo shots since its last reset.\n" if made is not None else "")
                + f"I continue #{video_id} automatically at {gemini.ist_text(until)}. "
                "Shots already made are kept (no extra cost). Nothing to do."))
            return 1
        _tell(lambda: telegram_bot.notify_failed(video_id, job["type"].capitalize(), msg))
        return 1

    db.update_job(job_id, status="completed", progress=100,
                  result=json.dumps(result, default=str))
    if job["type"] == "publish" and result.get("manual"):
        _tell(lambda: telegram_bot.send_upload_pack(video_id, result))
    elif job["type"] == "publish":
        _tell(lambda: telegram_bot.notify_published(video_id, result["youtube_id"]))
    else:
        from app import autopilot
        if autopilot.setting("auto_approve") == "1" and isinstance(result, dict) \
                and result.get("quality") == "PASS":
            slot = autopilot.next_free_slot()
            db.update_video(video_id, publish_at=slot.isoformat())
            db.set_stage(video_id, "approved")
            db.audit("autopilot", "video_auto_approved", f"video {video_id}, slot {slot.isoformat()}")
            _tell(lambda: telegram_bot.send_preview_video(video_id,
                f"🤖 *Autonomous AI Pipeline*: Video #{video_id} passed 100% Quality Checks and was **AUTO-APPROVED**!\n"
                f"📅 Scheduled for YouTube premiere at *{slot.strftime('%a %d %b %H:%M IST')}*.\n"
                f"Zero manual effort required. Enjoy the preview video below! (Full 1080p scheduled for release)"
            ))
        else:
            if autopilot.setting("auto_approve") == "1":
                quality = result.get("quality", "missing") if isinstance(result, dict) else "missing"
                db.log(f"Video {video_id} was not auto-approved: quality status is {quality}.",
                       level="warn", stage="quality")
            _tell(lambda: telegram_bot.send_review(video_id))
    return 0


def _tell(fn):
    """Telegram is best effort: a failed message must not fail a finished job."""
    try:
        fn()
    except Exception as e:
        print(f"telegram message not sent: {e}", flush=True)
        db.log(f"Telegram message not sent: {e}", level="warn", stage="telegram")


if __name__ == "__main__":
    sys.exit(main(int(sys.argv[1])))
