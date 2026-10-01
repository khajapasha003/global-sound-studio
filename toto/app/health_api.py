from fastapi import APIRouter, Depends, HTTPException, Query
from app import auth, db, health_monitor
import datetime as dt
import time

router = APIRouter(prefix="/api/health", tags=["health"])

@router.get("/status")
def get_health_status(
    service: str | None = Query(None),
    status: str | None = Query(None),
    user: dict = Depends(auth.require_user)
):
    """Fetch health checks with optional filtering."""
    rows = db.get_health_status()
    if service:
        rows = [r for r in rows if r["service"].lower() == service.lower()]
    if status:
        rows = [r for r in rows if r["status"].lower() == status.lower()]
    return rows

@router.post("/checks/{check_id}/ack")
def ack_check(check_id: int, user: dict = Depends(auth.require_admin)):
    """Acknowledge a specific failure."""
    res = db.ack_health_check(check_id, acked_by=user["email"])
    if not res:
        raise HTTPException(404, "Check not found")
    auth.log_auth("health_ack", email=user["email"], user_id=user["id"], 
                  reason=f"Acknowledged {res['service']} failure from {res['ts']}")
    return {"ok": True, "check": res}

@router.post("/ack-all")
def ack_all(user: dict = Depends(auth.require_admin)):
    """Acknowledge all current failures."""
    count = db.ack_all_health_failures(acked_by=user["email"])
    auth.log_auth("health_ack_all", email=user["email"], user_id=user["id"], 
                  reason=f"Acknowledged all {count} health failures")
    return {"ok": True, "count": count}

@router.get("/checks/{check_id}/details")
def get_check_details(check_id: int, user: dict = Depends(auth.require_user)):
    """Fetch full lifecycle details for an incident."""
    with db.connect() as cx:
        row = cx.execute("SELECT * FROM health_checks WHERE id = ?", (check_id,)).fetchone()
        if not row:
            raise HTTPException(404, "Check not found")
        
        check = dict(row)
        # Find related events in the same time window for this service
        ts = dt.datetime.fromisoformat(check["ts"])
        start = (ts - dt.timedelta(minutes=30)).isoformat()
        end = (ts + dt.timedelta(minutes=30)).isoformat()
        
        related_logs = cx.execute(
            "SELECT * FROM auth_logs WHERE ts BETWEEN ? AND ? AND (metadata LIKE ? OR reason LIKE ?)",
            (start, end, f"%{check['service']}%", f"%{check['service']}%")
        ).fetchall()
        
        return {
            "check": check,
            "timeline": [dict(r) for r in related_logs]
        }

@router.get("/export")
def export_health_csv(user: dict = Depends(auth.require_admin)):
    """Export health history as CSV."""
    import csv
    import io
    from fastapi.responses import StreamingResponse
    
    rows = db.get_health_status()
    output = io.StringIO()
    writer = csv.DictWriter(output, fieldnames=["id", "ts", "service", "status", "latency_ms", "error", "acked_at", "acked_by", "escalated_at", "resolved_at"])
    writer.writeheader()
    writer.writerows(rows)
    
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=health_history_{int(time.time())}.csv"}
    )

