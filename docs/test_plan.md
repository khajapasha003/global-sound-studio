# Toto & Mimi — Test Plan (upgraded version)

Two suites. **Unit/integration must never touch a paid API.**

- `python -m tests.run_all --unit` → offline, fast, runs on every change, must be green.
- `python -m tests.run_all --live` → opt-in, costs money, requires `ALLOW_LIVE=1`.

Existing scripts map as: `test_1_setup` (unit), `test_2_claude`, `test_3_leonardo`,
`test_4_kling`, `test_5_telegram`, `test_6_youtube` (live — must gain mocked unit
twins), `test_7_timing`, `test_8_render`, `test_9_dashboard`, `test_10_multilang`
(unit, with fixtures).

---

## 1. Auth — `tests/test_11_auth.py`

| ID | Case | Expected |
|---|---|---|
| A1 | Login with correct email + password | 200, session cookie set, `HttpOnly` + `Secure` + `SameSite=Lax` |
| A2 | Login with wrong password | 401, generic message (no "user not found") |
| A3 | Login with unknown email | 401, same generic message, same response time band |
| A4 | 5 failed attempts | account locked `locked_until` set, 429 afterwards |
| A5 | Lock expiry | after window, correct password succeeds |
| A6 | `GET /api/auth/me` with no cookie | 401 |
| A7 | `GET /api/auth/me` with valid cookie | 200, email + role, **no password_hash, no totp_secret** |
| A8 | Logout | 204; reusing the same cookie → 401 |
| A9 | Expired session | 401 and row marked revoked |
| A10 | Password change | old session revoked except current, old password rejected |
| A11 | 2FA enrolled: login without code | 401 `2fa_required`; with wrong code → 401; correct → 200 |
| A12 | Password never appears in logs | log scan finds no plaintext |
| A13 | Password hash is argon2/bcrypt, not sha/plain | hash prefix asserted |
| A14 | CSRF: state-changing POST without token | 403 |
| A15 | Session cookie is not readable by JS | `HttpOnly` asserted in Set-Cookie |

## 2. Authorization — `tests/test_12_authz.py`

| ID | Case | Expected |
|---|---|---|
| Z1 | Every `/api/*` route without session | 401 (parametrized over the router's route table — the test enumerates routes so a new unprotected route fails the build) |
| Z2 | `/api/health/live` without session | 200, contains no secret/key names |
| Z3 | Viewer calls `POST /api/songs` | 403 |
| Z4 | Viewer calls `POST /api/videos/{id}/stage` | 403 |
| Z5 | Viewer calls `POST /api/jobs` (paid) | 403 |
| Z6 | Role escalation via request body (`role: admin`) | ignored, still viewer |
| Z7 | Admin performs each write | 200/201 and an `events` audit row exists |

## 3. Dashboard / API contract — extend `tests/test_9_dashboard.py`

| ID | Case | Expected |
|---|---|---|
| D1 | `/api/overview` shape | all stage keys present, counts are ints |
| D2 | `/api/videos?lang=xx` unknown lang | 400 |
| D3 | `/api/videos?stage=xx` unknown stage | 400 |
| D4 | `/api/channels/{lang}/series` unknown lang | 404 |
| D5 | `POST /api/songs` topic < 3 chars | 422 |
| D6 | `POST /api/songs` duplicate slug | 409 |
| D7 | `POST /api/songs` topic with only symbols | 400 |
| D8 | Schedule in the past | 400 with the IST explanation |
| D9 | Schedule bad format | 400 |
| D10 | Schedule valid | stage becomes `scheduled`, `publish_at` stored in IST-aware ISO |
| D11 | Stage change on unknown id | 404 |
| D12 | `/api/health` reports a placeholder key as not ok | `ok: false` |
| D13 | Every tab's endpoint returns < 500 ms with 500 seeded videos | pass |

## 4. Pipeline unit tests (mocked, no cost)

| ID | Module | Case | Expected |
|---|---|---|---|
| P1 | `lyrics` | mocked Claude response parses into a SongSpec | segments/chorus counts as declared |
| P2 | `lyrics` | malformed model output | raises a typed error, no partial DB write |
| P3 | `images` | mocked Leonardo, character consistency prompt includes master reference | asserted |
| P4 | `video` | mocked Kling job polling: pending → done | returns clip path |
| P5 | `video` | job fails | retried N times then typed error + event row |
| P6 | `timing` | known fixture audio → known chorus onsets | within ±50 ms |
| P7 | `assemble` | segment durations sum == target duration ± tolerance | pass |
| P8 | `assemble` | missing clip | fails before invoking ffmpeg |
| P9 | `thumbnail` | output is 1280x720, < 2 MB | pass |
| P10 | `approval` | Telegram approve/reject callbacks | stage moves correctly; unknown callback ignored |
| P11 | `upload` | mocked YouTube insert | video id stored, stage `published` |
| P12 | `upload` | quota-exceeded response | job marked retryable, alert fired |
| P13 | `multilang` (future) | alternate track BPM differs | validation fails |
| P14 | `multilang` (future) | chorus onset drift > 250 ms | validation fails with the drift value |
| P15 | `multilang` (future) | drift within tolerance | passes |

## 5. Data / migrations

| ID | Case | Expected |
|---|---|---|
M1 | `db.init()` twice | idempotent, no error |
M2 | Migration from pre-upgrade schema | all existing rows preserved, `schema_version` bumped |
M3 | Backup then restore into an empty dir | row counts identical |
M4 | Concurrent writes (2 workers) | no `database is locked` (WAL enabled) |

## 6. Deployment smoke tests (run against the VPS after every deploy)

| ID | Case | Expected |
|---|---|---|
S1 | `http://totomimi.com` | 301 → `https://totomimi.com` |
S2 | `https://www.totomimi.com` | 200 or 301 to apex, valid cert |
S3 | TLS cert | not expired, issued for both names |
S4 | `/` unauthenticated | login screen, HTTP 200, no data |
S5 | `/api/overview` unauthenticated | 401 |
S6 | Security headers | HSTS, X-Content-Type-Options, X-Frame-Options/frame-ancestors, Referrer-Policy |
S7 | `/api/docs` in prod | disabled or admin-only |
S8 | Reboot the instance | service auto-starts, dashboard reachable |
S9 | Disk free | > 30% after a render |
S10 | Nightly backup file | exists and is < 26 h old |
S11 | Port scan | only 22, 80, 443 open; 8000 not reachable externally |
S12 | Login end-to-end in a real browser | login → each tab → logout works |

## 7. How to report
`tests/run_all.py` prints one line per case (`PASS/FAIL/SKIP(live)`), then a
summary and a non-zero exit code on any FAIL. A deploy is blocked on any FAIL in
suites 1–5, and on any FAIL in suite 6 the deploy is rolled back.
