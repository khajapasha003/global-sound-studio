# Toto & Mimi — Current Status & Go-Live Plan

Checked against the code on 2026-10-01. This replaces the "deployment verified"
claims in `HANDOVER.md` and `deployment_readiness.md`. **No Lightsail instance
exists yet**, so the IP `35.154.47.136` in those files is not real for this project.

---

## 1. What exists today

| Part | Where | Status |
|---|---|---|
| Public website (home, video hub, watch, parents, learning corner, about, contact) | `src/routes/*.tsx` (Lovable, TanStack Start) | **Built.** `npm run build` passes. |
| Login / signup / reset password (website) | `src/routes/auth.tsx`, `reset-password.tsx` | **Built**, uses Supabase auth. |
| Admin dashboard UI (all tabs) | `src/routes/dashboard.tsx` (3,489 lines) | **UI built**, but about half the tabs call backend APIs that don't exist yet (see §2). |
| Backend API | `toto/app/server.py` (FastAPI) | **Partial.** 21 endpoints exist. |
| Real login system (password hashing, sessions, lockout, create-admin) | `toto/app/auth.py` (891 lines) | **Written but not connected.** `server.py` doesn't use it. |
| Video pipeline (lyrics → images → video → timing → assemble → thumbnail → approval → upload) | `toto/pipeline/` | Code exists. Needs API keys to run end to end. |
| Deploy scripts (nginx, systemd, SSL, backup) | `toto/deploy/` | Exist, but nginx routing doesn't match the frontend (see §2). |

---

## 2. Blocking problems (must fix before going live)

### P1 — Backend login is fake (security)
`toto/app/server.py` lines 260–267: `/api/auth/login` and `/api/auth/me` return
`admin@totomimi.com, role: admin` to **anyone**, with no password check.
The real implementation in `app/auth.py` must be wired in, plus a `require_user`
check on every `/api/*` route. Putting the server online in its current state
gives anyone admin access.

### P2 — The dashboard calls ~20 endpoints the backend doesn't have
Those tabs will show errors or stay empty:

```
/api/overview              /api/songs                 /api/videos/{id}/approve
/api/jobs/{id}             /api/media/{path}          /api/sync/status, /api/sync/trigger
/api/rollout/status        /api/mla/upload            /api/mla/report/{file}
/api/audit, /audit/export  /api/auth/logs (+export, verify, purge)
/api/auth/sessions (+revoke)                          /api/auth/mfa/setup, /mfa/enroll
/api/admin/config          /api/admin/mfa-reset       /api/admin/smoke-test
/api/health (+ack-all, checks/*, export)  ← written in app/health_api.py but never mounted
```

### P3 — Frontend and backend hosting don't line up
- The frontend build targets Cloudflare Workers (Lovable hosting), not a Lightsail server.
- `nginx-toto.conf` sends **all** traffic (`location /`) to the Python backend,
  which has no web pages. With that config, `totomimi.com` would return 404.
- `dashboard.tsx` line 40 assumes the API is on the same domain as the website.

### P4 — Database bug and unit tests
- `tests/run_all.py --unit`: 3 passed, 8 failed, 3 skipped.
- Real bug: `test_db_crud` fails with `type 'list' is not supported` (a Python list is passed straight into SQLite).
- The other failures are missing Python packages; install `toto/requirements.txt` to clear them.
- The auth tests (`test_11_auth.py`) and authorization tests (`test_12_authz.py`) have never run.

### P5 — Repo hygiene
- `toto.db` (the database file) is committed to git and should be untracked.
- The repo root holds 15 `fix_*.py` / `verify_*.py` scripts.
- `toto/deploy/` holds about 15 more one-off "fix" scripts.

---

## 3. How the application goes live (recommended architecture)

```
                 ┌────────────────────────────┐
  totomimi.com ─▶│ Lovable hosting (frontend) │  website + dashboard UI
                 └─────────────┬──────────────┘
                               │ HTTPS calls
                               ▼
api.totomimi.com ─▶ AWS Lightsail (Ubuntu 24.04)
                     nginx (SSL) → FastAPI :8000 → SQLite + pipeline + uploads
```

Why the split: the frontend is already built for Lovable hosting (one click to
publish, free SSL, no server to maintain). The Python backend needs a real
machine for video rendering, API keys and the database. That is Lightsail's job.

### Step-by-step

**A. Code (Claude can do this, in this order)**
1. Wire `app/auth.py` into `server.py` and remove the fake login (P1).
2. Fix the SQLite list bug and get the unit tests green (P4).
3. Add the missing endpoints and mount `health_api` (P2).
4. Make the dashboard read the API address from `VITE_API_URL`
   (`https://api.totomimi.com`) and lock CORS to `https://totomimi.com` (P3).
5. Rewrite `nginx-toto.conf` for `api.totomimi.com` only (P3).
6. Untrack `toto.db` and archive the one-off scripts (P5).

**B. Lightsail (you do this in the AWS console)**
1. Create the instance: Linux/Unix → **Ubuntu 24.04**, region **Mumbai (ap-south-1)**.
   Plan: **2 GB RAM** if renders stay on your PC, **4 GB** if the server renders videos.
2. Networking → **Create static IP** and attach it to the instance.
3. Networking → firewall: allow **22, 80, 443** only.
4. Set an AWS **billing alarm** at your monthly limit.

**C. GoDaddy DNS**
1. Add an `A` record: `api` → *Lightsail static IP*.
2. Point `totomimi.com` / `www` to Lovable:
   Lovable → Project → Settings → Domains → Connect domain, then add the records it shows you.

**D. Server setup (SSH from the Lightsail browser terminal)**
```bash
sudo mkdir -p /srv/toto && sudo chown ubuntu /srv/toto && cd /srv/toto
git clone https://github.com/khajapasha003/global-sound-studio.git app   # use a GitHub token, not your password
cd app
cp toto/deploy/toto.env.example toto.env && nano toto.env    # paste NEW (rotated) API keys
sudo ./toto/deploy/full_deploy.sh
cd toto && source ../.venv/bin/activate && python -m app.auth create-admin you@example.com
```

**E. Verify (go-live checklist)**
- [ ] `https://totomimi.com` loads the website with a valid lock icon
- [ ] `https://api.totomimi.com/api/health/live` returns OK
- [ ] Dashboard login works with the admin you created; a wrong password is rejected
- [ ] After logout, the old session is rejected
- [ ] Any `/api/*` call without login returns 401
- [ ] Every dashboard tab loads with no red errors in the browser console
- [ ] Reboot the instance and confirm the site comes back by itself
- [ ] A nightly backup file appears in the backup folder

---

## 4. Your decisions / actions (only you can do these)

| # | Item | Why |
|---|---|---|
| 1 | Rotate every API key that was ever pasted in chat or screenshots | Old keys may be exposed |
| 2 | Pick the admin email for the dashboard | Needed for `create-admin` |
| 3 | Decide: render videos on Lightsail, or on your PC with only upload from the server? | Changes the plan size (2 GB vs 4 GB) |
| 4 | Create the Lightsail instance + static IP (section 3B) | No server exists yet |
| 5 | Finish and publish the Magic Box video, then measure retention | The business gate in `README.md` |
