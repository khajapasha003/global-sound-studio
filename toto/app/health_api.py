from fastapi import APIRouter, Depends, HTTPException, Query
from app import auth, db, health_monitor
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

