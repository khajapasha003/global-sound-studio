# Toto & Mimi — How the System Works (Client-Ready Document)

Version: upgrade baseline. Audience: non-technical stakeholder.
Plain language first; technical detail is confined to the last section.

---

## 1. What this product is

Toto & Mimi is an automated production line for children's songs on YouTube.
You give it a topic. It writes the song, generates the visuals, builds the video,
asks you for approval, then publishes on a schedule and reports how it performed.

You supervise. The system does the work.

## 2. What you see — the control dashboard

One website, `https://totomimi.com`, protected by a login. After signing in you
get these tabs:

1. **Overview** — how many videos are at each stage, subscribers, views, what
   publishes next, and recent activity.
2. **Productions** — every song ever started, filterable, with full history.
3. **New Song** — type a topic, choose languages, start a production.
4. **Pipeline** — the assembly line. Run or retry any stage, watch a live log,
   see the estimated cost before spending anything.
5. **Approvals** — everything waiting for your yes/no, with a preview.
6. **Calendar** — the publishing schedule in Indian Standard Time.
7. **Analytics** — subscriber and view trends, best performing videos, retention.
8. **Assets** — every rendered file, thumbnail and reference image, downloadable.
9. **Health** — an honest report of which services are connected and which are not.
10. **Settings** — your password, two-factor authentication, active sessions.
11. **Audit Log** — who did what, when, and from where.

## 3. The production line, stage by stage

| Stage | What happens | Who decides |
|---|---|---|
| 1. Song writing | The topic becomes lyrics with a fixed structure (verses, chorus count, target length) | AI drafts, you approve |
| 2. Character art | Scene images are generated, locked to a master reference so Toto and Mimi always look the same | AI drafts, you approve |
| 3. Motion | Each image becomes a short animated clip | automatic |
| 4. Timing | The song's real musical events (beats, chorus starts) are detected | automatic |
| 5. Assembly | Clips are cut to the detected timing so the visuals land on the music | automatic |
| 6. Thumbnail | A click-worthy cover is produced | you approve |
| 7. Approval | You get a Telegram message and approve or reject | **you** |
| 8. Publish | Uploaded and scheduled on YouTube with full metadata | automatic |
| 9. Measure | Views, watch time and retention flow back into Analytics | automatic |

Nothing is published without your approval. Nothing that costs money runs without
an explicit confirmation from an admin account.

## 4. Login, logout, and who can do what

- Login with email + password, optionally a 6-digit code from an authenticator app.
- Sessions expire after 8 hours of inactivity, and after 7 days regardless.
- Logout ends the session immediately and everywhere it was used.
- Five wrong passwords lock the account temporarily.
- Two roles: **Admin** can trigger production and spend API credits; **Viewer**
  can only read reports. Roles are enforced on the server, so they cannot be
  changed from the browser.
- Every login, every stage change and every paid call is recorded in the Audit Log.

## 5. Languages — one channel, many audio tracks

The system supports multiple languages. The decision is **one YouTube channel with
one video per song and a separate audio track per language**, not one channel per
language. Reasons: a single monetization threshold, a single audience signal that
all languages benefit from, and it is the platform's own supported feature.

Because all languages share one video, every language version of a song must share
the same timing — same tempo, same structure, same length. The system validates
this automatically and refuses a track that drifts out of alignment.

Two items are still unverified and will be checked before this is built: whether
this channel is eligible for multi-language audio while not yet monetized, and
whether automatic dubbing applies to music content (we assume it does not, and
generate each language natively instead — which gives better results).

## 6. Where it runs

- A dedicated small cloud server (AWS Lightsail) in the Mumbai region.
- The domain `totomimi.com` points at it; all traffic is encrypted (HTTPS).
- Only the login page and the website are reachable; the application itself is not
  exposed to the internet directly.
- The database is backed up nightly, the whole server is snapshotted daily, and a
  restore has been rehearsed.

## 7. What it costs to operate

- Server: roughly $12–24 per month depending on whether video rendering runs on it.
- Domain: annual GoDaddy renewal.
- The real variable cost is AI generation per video (script, images, motion). The
  Pipeline tab shows an estimate before each run and the Audit Log records what was
  actually spent.

## 8. How success is measured — gates, not opinions

| Stage | Work | The number that unlocks the next stage |
|---|---|---|
| 0 (now) | Publish the Magic Box video | Did retention move to 35%? |
| 1 | 8–10 more videos on the proven format | Does performance compound? |
| 2 | Multi-language audio tracks | Is non-primary-language watch time material? |
| 3 | Instagram (aimed at parents, not children) | Only after stage 2 works |
| 4 | Separate channels | Only if the data demands it |

No stage begins until the previous stage's number exists.

## 9. Known limitations, stated openly

- The format is unproven: one video, 39 subscribers today.
- Automatic dubbing likely does not apply to song content.
- Multi-language audio eligibility for a non-monetized channel is unconfirmed.
- Rendering is compute-heavy; long videos take time and disk.
- Third-party AI services can change models or pricing; the system isolates each
  one so it can be swapped.

---

## 10. Technical appendix

- **Backend:** Python 3.12, FastAPI, Uvicorn (2 workers), SQLite with WAL and
  versioned migrations.
- **Frontend:** static tabbed dashboard served by the same app, session-cookie auth.
- **Auth:** Argon2/bcrypt password hashes, server-side session table with
  revocation, HttpOnly + Secure + SameSite cookies, CSRF double-submit tokens,
  optional TOTP, login rate limiting and lockout.
- **Pipeline modules:** `lyrics`, `images`, `video`, `timing`, `assemble`,
  `thumbnail`, `approval`, `upload`; long work runs in a background worker unit.
- **Integrations:** Anthropic (script), Leonardo (art), Kling (motion), Telegram
  (approvals), YouTube Data API via one shared channel OAuth token for all
  localized videos, Instagram Graph API (parked).
- **Infrastructure:** Ubuntu 24.04 on Lightsail, static IP, nginx TLS termination
  with Let's Encrypt auto-renewal, ufw + Lightsail firewall (22/80/443 only),
  systemd services, nightly `sqlite3 .backup`, daily snapshots.
- **Testing:** offline suite (auth, authorization, API contract, pipeline with
  mocks, migrations) gates every deploy; a live suite that spends money is opt-in;
  a 12-check smoke suite runs against production after each deploy.
- **Documents:** `docs/upgrade_plan.md` (build order + pre-work checklist),
  `docs/test_plan.md` (case matrix), `docs/deployment_lightsail_godaddy.md`
  (runbook), `docs/multilanguage_notes.md` (decision record),
  `docs/tech_debt.md` (superseded assumptions).
