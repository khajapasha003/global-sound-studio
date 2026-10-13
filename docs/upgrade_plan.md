# Toto & Mimi — Upgraded Version: Step-by-Step Build Plan

Scope of this document: what to do **before writing any code**, then the exact
work items in order, each with an acceptance test. Read top to bottom; do not
skip a gate.

Current state (as of the uploaded archive):

- FastAPI app `app/server.py`, static single-page dashboard `app/static/index.html`.
- SQLite via `app/db.py` (idempotent `init()`, no migrations).
- Pipeline modules: `lyrics → images → video → timing → assemble → thumbnail → approval → upload`.
- `app/youtube_stats.py` sync, `app/instagram.py` publish, Telegram approval loop.
- 10 numbered test scripts, `tests/run_all.py`.
- Authentication is implemented. The user-selected balanced four-language pilot
  (Telugu, English, Hindi, and Tamil) supersedes the earlier MLA-first strategy;
  each destination channel and OAuth token still needs separate verification.

---

## PART 0 — Do this BEFORE any code (checklist, in order)

| # | Action | Output / proof | Who |
|---|---|---|---|
| 0.1 | Finish the Magic Box render, publish, measure 30-day retention | Retention number vs 35% target | you |
| 0.2 | If considering MLA later, verify its availability in YouTube Studio | Record result in `multilanguage_notes.md`; this does not block the selected four-language pilot | you |
| 0.3 | Freeze the current repo state: tag it (`git tag pre-upgrade`) and push | Tag exists | you |
| 0.4 | Rotate every API key that has been in an archive/chat (Anthropic, Leonardo, Kling, Telegram, IG) | New keys in `.env`, old revoked | you |
| 0.5 | Decide the single operator account (email) that will own the dashboard login | Email chosen | you |
| 0.6 | Confirm `totomimi.com` is in your GoDaddy account and unlocked for DNS edits | GoDaddy DNS page reachable | you |
| 0.7 | Create the AWS account / confirm billing alarm at a hard monthly cap | Budget alarm email received | you |
| 0.8 | Decide Lightsail size (start: 2 GB RAM / 2 vCPU / 60 GB SSD; video render needs disk + CPU) | Plan chosen | you |
| 0.9 | Decide whether renders run on the VPS or stay local and only get uploaded from the VPS | Written answer (this changes instance size a lot) | you |
| 0.10 | List the exact dashboard tabs you want (see PART 2 default list) and approve it | Approved tab list | you |

Gate: **do not start PART 1 until 0.1–0.10 are all done.** 0.2 and 0.9 change the
architecture; the rest are irreversible-if-skipped safety items.

---

## PART 1 — Work items in build order

Each item: what changes, files, and the test that must pass.

### A. Authentication (login / logout / session) — must land first
Everything else becomes reachable only after this exists.

- `app/auth.py`: password hashing (`argon2` or `bcrypt`), user table, login,
  logout, session verification, rate limiting, optional TOTP 2FA.
- Schema: `users(id, email UNIQUE, password_hash, role, totp_secret, created_at,
  last_login_at, failed_attempts, locked_until)`,
  `sessions(id, user_id, token_hash, created_at, expires_at, ip, user_agent, revoked_at)`.
- Endpoints: `POST /api/auth/login`, `POST /api/auth/logout`,
  `GET /api/auth/me`, `POST /api/auth/password` (change),
  `POST /api/auth/2fa/enroll|verify`.
- Session cookie: `HttpOnly`, `Secure`, `SameSite=Lax`, 8h idle / 7d absolute.
- CSRF token on every state-changing request (double-submit cookie).
- FastAPI dependency `require_user` applied to **every** `/api/*` route except
  `/api/health/live` and the login endpoint.
- One bootstrap command: `python -m app.auth create-admin` (prompts, never a
  hardcoded password).
- Roles: `admin` (everything, including triggering paid API calls), `viewer`
  (read-only). Role is stored server-side only — never trusted from the client.

### B. Config + secrets hardening
- `config.py` fails fast with a clear message if a required key is missing in
  production mode; keeps the current lenient behaviour in `dev`.
- `APP_ENV=dev|prod`, `SESSION_SECRET`, `PUBLIC_BASE_URL=https://totomimi.com`.
- On `prod`: bind `127.0.0.1:8000` still — nginx terminates TLS and proxies.

### C. Database migrations
- `schema_version` table + ordered `migrations/NNN_*.sql` applied on boot.
- Backup command `python -m app.db backup` → timestamped copy + nightly cron.

### D. Dashboard rebuild with tabs (PART 2)
- Keep the API shape; replace `index.html` with a tabbed shell + a login screen.
- Every tab is a URL (`/#/overview`, `/#/videos`, …) so it is linkable/reloadable.

### E. Pipeline control from the UI (guarded)
- `POST /api/jobs` to start a stage; job runs in a background worker, not in the
  request. `GET /api/jobs/{id}` streams status/log lines.
- Cost guard: any endpoint that spends money requires role `admin`, a typed
  confirmation, and logs an `events` row with the estimated cost.

### F. Observability
- Structured JSON logs to file + `journalctl`.
- `/api/health` (existing, extended) and `/api/health/live` (no auth, no secrets).
- Telegram alert on any failed job or auth lockout.

### G. Deployment (see `docs/deployment_lightsail_godaddy.md`)

### H. Multi-language re-point — **only after the stage-1 gate**, per
`docs/multilanguage_notes.md` §3 and `docs/tech_debt.md` TD-001.

---

## PART 2 — Dashboard tabs (default proposal, approve or edit)

| Tab | Purpose | Data source |
|---|---|---|
| **Overview** | Header tiles (videos by stage, subs, views, next publish), recent events | `/api/overview`, `/api/events` |
| **Productions** | Every song/video, filter by stage & language, open a detail drawer, move stage | `/api/videos`, `/api/videos/{id}/stage` |
| **New Song** | Topic → title → languages → create; validation inline | `POST /api/songs` |
| **Pipeline** | Per-stage kanban, run/retry a stage, live job log, cost estimate | `/api/jobs` |
| **Approvals** | Items waiting on Telegram approval, approve/reject in-browser | `pipeline/approval.py` |
| **Calendar** | Scheduled publishes (IST), drag to reschedule | `/api/calendar`, `/api/videos/{id}/schedule` |
| **Analytics** | Subscriber/view series, top videos, retention, later: per-audio-language watch time | `/api/channels/{lang}/series`, `/api/top` |
| **Assets** | Rendered files, thumbnails, master reference image, download links | filesystem index endpoint |
| **Health** | Which APIs are configured, which channels are authorised, DB path, disk free | `/api/health` |
| **Settings** | Change password, 2FA, active sessions (revoke), operator profile | `/api/auth/*` |
| **Audit Log** | Every login, stage change, paid call, with actor + IP | `events` table |

Admin-only tabs: Pipeline, Approvals, Settings, Audit Log write actions.
Viewer sees Overview, Productions (read), Calendar, Analytics, Health.

---

## PART 3 — Definition of done for the upgraded version

1. Visiting `https://totomimi.com` shows a login screen; no API route leaks data
   without a session (verified by an automated unauthenticated-access test).
2. Logout revokes the session server-side; the old cookie is rejected.
3. All 11 tabs render with real data; no tab throws in the browser console.
4. `tests/run_all.py --unit` is green and runs with no network and no cost.
5. TLS valid, HTTP redirects to HTTPS, `www` works, security headers present.
6. Service survives reboot (`systemctl enable`), nightly DB backup exists.
7. A restore drill has been performed once from a backup.
8. `docs/client_document.md` matches the shipped behaviour.

See `docs/test_plan.md` for the full test-case matrix.
