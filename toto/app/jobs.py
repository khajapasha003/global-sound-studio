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

import os
import signal
import subprocess
import sys
from pathlib import Path

from config import OUTPUT, ROOT
from app import db

JOB_TYPES = ("render", "publish")
LOG_DIR = OUTPUT / "_jobs"


class JobConflict(Exception):
    pass


def _alive(pid: int | None) -> bool:
    if not pid:
        return False
    try:
        os.kill(pid, 0)
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    return True


def reap_stale():
    """Jobs marked running whose process is gone (server rebooted mid-render)."""
    with db.connect() as c:
        rows = [dict(r) for r in c.execute(
            "SELECT id, pid FROM jobs WHERE status IN ('pending', 'running')")]
    for r in rows:
        if not _alive(r["pid"]):
            db.update_job(r["id"], status="failed",
                          message="Stopped unexpectedly (server restart?). Press Render again to resume.")


def busy() -> dict | None:
    reap_stale()
    with db.connect() as c:
        row = c.execute("SELECT * FROM jobs WHERE status IN ('pending', 'running') "
                        "AND type IN ('render', 'publish') ORDER BY id LIMIT 1").fetchone()
    return dict(row) if row else None


def start(job_type: str, video_id: int, created_by: str) -> int:
    if job_type not in JOB_TYPES:
        raise ValueError(f"unknown job type {job_type!r}")
    running = busy()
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
