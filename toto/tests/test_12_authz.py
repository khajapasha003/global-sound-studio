"""
tests/test_12_authz.py
──────────────────────
Authorization. Cases Z1-Z7 in docs/test_plan.md.

Z1 is the one that matters: it enumerates the app's own route table, so the day
someone adds a new /api route and forgets the auth dependency, this test fails.
Offline, spends nothing.
"""
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from _harness import ok, bad, skip, timed  # noqa: E402
from test_11_auth import _client, GOOD, EMAIL  # noqa: E402

VIEWER = "viewer@totomimi.com"
PUBLIC_ALLOWED = {"/api/auth/login", "/api/auth/me", "/api/health/live",
                  "/api/auth/forgot-password", "/api/auth/reset-password",
                  "/api/docs", "/api/openapi.json", "/api/docs/oauth2-redirect",
                  # Instagram's servers download a Short here: no session, but only a
                  # signed, unexpired link to one Short works (checked in z1 below, 16.16)
                  "/api/share/{exp}/{sig}/{path:path}"}


def run():
    try:
        from fastapi.testclient import TestClient  # noqa: F401
    except Exception as e:
        return [skip("authz suite", f"fastapi TestClient unavailable: {e}",
                     "pip install httpx")]

    c, auth, db, tmp = _client()
    from app import server
    R = []

    # Z1 - every /api route rejects an anonymous caller
    def z1():
        leaks = []
        for route in server.app.routes:
            path = getattr(route, "path", "")
            methods = getattr(route, "methods", set()) or set()
            if not path.startswith("/api") or path in PUBLIC_ALLOWED:
                continue
            probe = (path.replace("{video_id}", "1").replace("{lang}", "te")
                         .replace("{id}", "1"))
            for m in sorted(methods - {"HEAD", "OPTIONS"}):
                r = c.request(m, probe, json={} if m != "GET" else None)
                # 401 = no session, 403 = session-less CSRF rejection: both closed.
                if r.status_code not in (401, 403):
                    leaks.append(f"{m} {probe} -> {r.status_code}")
        for probe in ("/api/share/9999999999/0000/x/short_1_0s.mp4", "/api/share/1/abc/../totomimi.db"):
            r = c.get(probe)
            if r.status_code != 404:
                leaks.append(f"GET {probe} (unsigned share link) -> {r.status_code}")
        if leaks:
            return bad("Z1 every /api route needs a session", "; ".join(leaks[:6]),
                       "add Depends(auth.require_user) or require_admin to those routes")
        return ok("Z1 every /api route needs a session", "route table enumerated, all closed")
    R.append(timed(z1))

    # Z2 - liveness probe is open and says nothing
    def z2():
        r = c.get("/api/health/live")
        if r.status_code != 200:
            return bad("Z2 /api/health/live open", f"HTTP {r.status_code}")
        body = r.text.lower()
        for word in ("key", "token", "secret", "client_secret", "db"):
            if word in body:
                return bad("Z2 /api/health/live open", f"probe mentions {word!r}")
        return ok("Z2 /api/health/live open", "200, no configuration disclosed")
    R.append(timed(z2))

    # sign in as the viewer
    r = c.post("/api/auth/login", json={"email": VIEWER, "password": GOOD})
    if r.status_code != 200:
        return R + [bad("viewer login", f"HTTP {r.status_code}: {r.text[:120]}")]
    vcsrf = r.json()["csrf_token"]
    H = {"X-CSRF-Token": vcsrf}

    def z3():
        r = c.post("/api/songs", json={"topic": "viewer should not"}, headers=H)
        return (ok("Z3 viewer cannot create songs", "403")
                if r.status_code == 403 else
                bad("Z3 viewer cannot create songs", f"got {r.status_code}"))
    R.append(timed(z3))

    def z4():
        r = c.post("/api/videos/1/stage", json={"stage": "approved"}, headers=H)
        return (ok("Z4 viewer cannot move stages", "403")
                if r.status_code == 403 else
                bad("Z4 viewer cannot move stages", f"got {r.status_code}"))
    R.append(timed(z4))

    def z5():
        r = c.post("/api/sync", headers=H)
        return (ok("Z5 viewer cannot trigger paid/API sync", "403")
                if r.status_code == 403 else
                bad("Z5 viewer cannot trigger paid/API sync", f"got {r.status_code}"))
    R.append(timed(z5))

    def z6():
        # role must come from the DB, never from the request
        r = c.post("/api/songs", json={"topic": "escalation attempt", "role": "admin"},
                   headers=H)
        if r.status_code != 403:
            return bad("Z6 role cannot be escalated from the body", f"got {r.status_code}")
        if auth.get_user(VIEWER)["role"] != "viewer":
            return bad("Z6 role cannot be escalated from the body", "role changed in DB")
        return ok("Z6 role cannot be escalated from the body", "still viewer, 403")
    R.append(timed(z6))

    def z7():
        r = c.get("/api/overview")
        if r.status_code != 200:
            return bad("Z7 viewer can read reports", f"got {r.status_code}")
        c.post("/api/auth/logout", headers=H)
        a = c.post("/api/auth/login", json={"email": EMAIL, "password": GOOD})
        h = {"X-CSRF-Token": a.json()["csrf_token"]}
        made = c.post("/api/songs", json={"topic": "audit trail check"}, headers=h)
        if made.status_code != 201:
            return bad("Z7 admin write is audited", f"create failed {made.status_code}")
        msgs = " ".join(e["message"] for e in db.recent_events(limit=50))
        if EMAIL not in msgs:
            return bad("Z7 admin write is audited", "no event names the actor",
                       "db.log every write with the acting user's email")
        return ok("Z7 admin write is audited", "event row names the actor")
    R.append(timed(z7))

    return R


if __name__ == "__main__":
    from run_all import report
    rs = run()
    report("Authorization - roles and route coverage", rs)
    sys.exit(1 if any(r.status == "FAIL" for r in rs) else 0)
