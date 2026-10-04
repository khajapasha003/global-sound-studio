"""
app/jobs.py
───────────
Background jobs for the work that takes minutes, not milliseconds: rendering a
video and uploading it to YouTube.

Each job runs in its own process (`python -m app.run_job <id>`), detached from
the API server, so a restart of the API never kills a half-finished render and a
crashing render never takes the API down. stdout/stderr go to a log file the
dashboard can tail.

Only one render or upload runs at a time: a 4 GB server has room for one
moviepy assembly, not two.
"""
from __future__ import annotations

import datetime as dt
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

from config import OUTPUT, ROOT
from app import db

JOB_TYPES = ("render", "publish", "social")   # social: Reels posting, may run beside a render
LOG_DIR = OUTPUT / "_jobs"


class JobConflict(Exception):
    pass


# A job that has not reported progress for this long is treated as stuck. Every
# scene image, clip and step reports progress, so this only trips on a real hang.
STALL_MINUTES = int(os.getenv("JOB_STALL_MINUTES", "90"))


def _zombie(pid: int) -> bool:
    """A finished child the API never waited for still answers kill(pid, 0)."""
    try:
        with open(f"/proc/{pid}/stat") as f:
            state = f.read().rsplit(")", 1)[1].split()[0]
    except (OSError, IndexError):
        return False
    if state != "Z":
        return False
    try:
        os.waitpid(pid, os.WNOHANG)           # reap it if it is ours
    except ChildProcessError:
        pass
    return True


def _alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return not _zombie(pid)


def _stop(pid: int | None):
    """Stop a job's process group: TERM, then KILL if it is still there."""
    if not _alive(pid):
        return
    for sig in (signal.SIGTERM, signal.SIGKILL):
        try:
            os.killpg(pid, sig)
        except (ProcessLookupError, PermissionError):
            try:
                os.kill(pid, sig)
            except (ProcessLookupError, PermissionError):
                return
        for _ in range(20):
            if not _alive(pid):
                return
            time.sleep(0.25)


def _fail(job: dict, message: str):
    """Mark the job and its video failed and tell the operator (with a Retry button)."""
    with db.connect() as c:                   # claim it once, even if two threads see it
        claimed = c.execute("UPDATE jobs SET status='failed', message=?, updated_at=? "
                            "WHERE id=? AND status IN ('pending', 'running')",
                            (message[:500], db.now(), job["id"])).rowcount
    if not claimed:
        return
    vid = job.get("video_id")
    v = db.get_video(vid) if vid else None
    if v is not None:
        if job["type"] == "render" and v["stage"] not in ("awaiting_approval", "approved",
                                                          "scheduled", "published", "rejected"):
            db.set_stage(vid, "failed", error=message[:500])
        elif job["type"] == "publish":
            db.update_video(vid, error=message[:500])
    db.log(f"{job['type']} job {job['id']} for video {vid}: {message}", level="error", stage="jobs")
    if vid is None:                           # a Reels job: the next tick simply starts another
        return
    try:
        from app import telegram_bot
        telegram_bot.notify_failed(vid, job["type"].capitalize(), message)
    except Exception as e:                    # best effort
        print(f"telegram message not sent: {e}")


def _age_minutes(ts: str) -> float:
    try:
        then = dt.datetime.fromisoformat(ts)
    except (TypeError, ValueError):
        return 0.0
    if then.tzinfo is None:
        then = then.replace(tzinfo=dt.timezone.utc)
    return (dt.datetime.now(dt.timezone.utc) - then).total_seconds() / 60


def reap_stale():
    """Jobs marked running whose process is gone (crash, reboot) or that stopped moving."""
    with db.connect() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT * FROM jobs WHERE status IN ('pending', 'running')")]
    for r in rows:
        if not _alive(r.get("pid")):
            _fail(r, "The render process stopped unexpectedly (crash or server restart). "
                     "Press Retry to continue from where it stopped.")
        elif _age_minutes(r.get("updated_at")) > STALL_MINUTES:
            _stop(r.get("pid"))
            _fail(r, f"No progress for {STALL_MINUTES} minutes (stuck at: "
                     f"{r.get('message') or 'unknown step'}). Stopped it. "
                     "Press Retry to continue from where it stopped.")


def busy() -> dict | None:
    reap_stale()
    with db.connect() as c:
        row = c.execute("SELECT * FROM jobs WHERE status IN ('pending', 'running') "
                        "AND type IN ('render', 'publish') ORDER BY id LIMIT 1").fetchone()
    return dict(row) if row else None


def social_running() -> dict | None:
    reap_stale()
    with db.connect() as c:
        row = c.execute("SELECT * FROM jobs WHERE status IN ('pending', 'running') AND type='social' "
                        "ORDER BY id LIMIT 1").fetchone()
    return dict(row) if row else None


def start(job_type: str, video_id: int | None, created_by: str) -> int:
    if job_type not in JOB_TYPES:
        raise ValueError(f"unknown job type {job_type!r}")
    running = busy() if job_type != "social" else social_running()
    if running:
        raise JobConflict(f"Job {running['id']} ({running['type']} of video "
                          f"{running['video_id']}) is still running. Wait for it to finish.")

    job_id = db.create_job(job_type, video_id, message="Queued", created_by=created_by)
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    log_path = LOG_DIR / f"job_{job_id}.log"
    with open(log_path, "ab") as log:
        proc = subprocess.Popen(
            [sys.executable, "-u", "-m", "app.run_job", str(job_id)],
            cwd=str(ROOT), stdout=log, stderr=subprocess.STDOUT,
            stdin=subprocess.DEVNULL, start_new_session=True,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
    db.update_job(job_id, status="running", message="Starting", log_path=str(log_path), pid=proc.pid)
    db.log(f"{created_by}: started {job_type} job {job_id} for video {video_id}", stage="jobs")
    return job_id


def cancel(job_id: int) -> bool:
    job = db.get_job(job_id)
    if not job or job["status"] not in ("pending", "running"):
        return False
    if _alive(job.get("pid")):
        try:
            os.killpg(job["pid"], signal.SIGTERM)
        except Exception:
            os.kill(job["pid"], signal.SIGTERM)
    db.update_job(job_id, status="cancelled", message="Cancelled from the dashboard")
    return True


def tail(job: dict, lines: int = 80) -> list[str]:
    path = Path(job.get("log_path") or "")
    if not job.get("log_path") or not path.exists():
        return []
    with path.open("rb") as f:
        f.seek(0, os.SEEK_END)
        size = f.tell()
        f.seek(max(0, size - 64_000))
        data = f.read().decode("utf-8", errors="replace")
    return data.splitlines()[-lines:]
