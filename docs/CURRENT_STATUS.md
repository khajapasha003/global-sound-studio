# Toto & Mimi — Current Status

Updated 2026-10-01. The steps you need to do yourself (keys, Lightsail, GoDaddy, first video) are in
**`docs/GO_LIVE_TELUGU.md`**.

## Where things stand

| Part | Status |
|---|---|
| Website (home, video hub, watch, parents, learning corner, about, contact) | ✅ Built. Runs as a Node server on Lightsail (`npm run build:server`); the normal Lovable build still works too. |
| Admin login (`/auth`) | ✅ Real: scrypt passwords, server-side sessions, CSRF, lockout after 5 failures, optional authenticator-app 2FA with backup codes, password reset code sent to Telegram. |
| Dashboard (20 tabs) | ✅ Wired to the backend. Every tab shows real data only; the fake numbers (revenue, retention, "AI agents active") are gone. |
| Backend API (`toto/app/server.py`) | ✅ 66 routes, every `/api` route behind login, admin-only for writes, every admin write audited. |
| Server-side video render | ✅ Dashboard → Write lyrics → upload Suno song → Render on server → Approve → Schedule & upload to YouTube. Runs as a background job with progress and log in the dashboard; a retry skips scenes already paid for. |
| YouTube upload from the server | ✅ The token is made once on your PC (`toto/scripts/youtube_authorise.py`) and uploaded in the dashboard. |
| Deployment (`toto/deploy/`) | ✅ `full_deploy.sh` installs everything on Ubuntu 24.04: nginx, HTTPS, systemd services, swap, nightly backups. |
| Lightsail server | ❌ Not created yet. You do this (guide Step 3). |
| DNS | ❌ totomimi.com has no A record yet. You do this (guide Step 4). |
| API keys | ❌ Needed in `/srv/toto/toto.env` (guide Steps 1 and 6). |

## Verified in this session

- **Backend tests:** `toto/tests/run_all.py --unit` gives 67 passed (with the provider and autopilot suites). The 3 failures are pre-flight checks for real API keys and `client_secret.json`, which only exist on your server.
  - auth: 12/12
  - authorization: 7/7, including a sweep of the whole route table
  - dashboard API: 8/8, including a check that every API path the React dashboard calls exists on the server
- **Render job, end to end:**
  - Steps proven: song creation, Suno WAV upload, the background job, timing analysis.
  - It stopped where API keys are missing, with a clear message, and the video moved to `failed`.
  - Path traversal on `/api/media` is blocked.
- **Production stack, locally:** nginx + Node + FastAPI with `APP_ENV=prod`.
  - Pages return 200, `/api/overview` returns 401, `/api/docs` returns 404.
  - Login is rate-limited (429 after a few tries), and security headers are present.
- **Browser (Chromium), through nginx with Secure cookies:**
  - The dashboard redirects to sign-in, and a wrong password is rejected.
  - Login works, and all 20 tabs open with no console errors and no failed API calls.
  - After logout the old session is rejected.

## What changed (summary)

- **Security**
  - Removed the fake login that returned "admin" to anyone.
  - Removed a hardcoded backdoor password.
  - Removed middleware that auto-created an admin for any website signup.
  - Auth logs are now HMAC-signed with a secret.
  - Cookies are `Secure` in prod.
  - The interactive API docs are off in prod.
  - The DNS checker can no longer be pointed at arbitrary hosts.
- **Email OTP removed:** the server has no mail sender, so the "code sent to your email" never arrived and nobody could log in. Second factor is now the authenticator app.
- **Database**
  - Restored the missing functions: stats, events, calendar, top videos, input guards.
  - Fixed the list→SQLite bug.
  - Stopped re-inserting the roadmap rows on every start.
  - The roadmap follows the approved project roadmap instead of invented "completed" phases.
- **Removed fake data:**
  - The revenue agent no longer invents +5%/day revenue.
  - Retention is no longer randomly 32–41% or a hardcoded 38.5% that auto-unlocked stage 1.
  - Instagram sync no longer pretends to succeed.
  - The sync loop no longer writes a health row every second.
- **Languages:** the selected pilot publishes balanced Telugu, English, Hindi, and Tamil localized videos. Each destination channel and OAuth token must be independently configured and verified.
- **Cleanup**
  - The ~40 one-off "fix" scripts and the outdated deploy docs (which claimed a verified deployment at an IP that was never set up) are in `archive/`.
  - `toto.db` is no longer tracked.

## Low-cost AI stack (2026-10-01, second pass)

| Step | Default | Cost | Optional paid switch (toto.env) |
|---|---|---|---|
| Lyrics + plan | Gemini `gemini-flash-latest` (moving alias, survives retirements) | free quota | `LLM_PROVIDER=claude` |
| Scene images | Gemini `gemini-3.1-flash-image`, character sheet + scene 1 sent as references | free quota, then ~$0.04/image | `IMAGE_PROVIDER=leonardo` |
| Clips | Ken Burns zoom/pan with ffmpeg on the server (`pipeline/kenburns.py`) | free | `VIDEO_PROVIDER=kling` |
| Song | Suno upload (manual) | Suno Pro $10/mo for monetisation rights | `SONG_PROVIDER=lyria` (~$0.08/song; Telugu is not an officially supported vocal language) |

- `gemini-2.5-flash-image` retires 2 Oct 2026, so the default image model is `gemini-3.1-flash-image`. All model ids can be overridden in toto.env.
- A Google AI Pro app subscription does not pay for API calls. The key has its own free quota and billing; AI Pro includes $10/month of Google Cloud credits once activated in the Google Developer Program.
- `tests/test_13_providers.py` covers this stack. It mocks only the Gemini network calls and runs a real render end to end: plan → Lyria song → timing → images → Ken Burns clips → assemble → thumbnail → 3 shorts → `awaiting_approval`.
  - That run found and fixed a crash: a short near the end of the video asked for footage past the end.
- Not tested here: real Gemini, Lyria or YouTube calls. There are no keys in this sandbox, and Google's API host is blocked from it. The first real render on the server is the live check.

## Autopilot with Telegram as the only gateway (2026-10-01, third pass)

- **`app/autopilot.py`** runs every minute inside the API. In priority order it:
  1. uploads approved videos into the next free publish slot;
  2. resumes renders that are ready or were interrupted;
  3. keeps the pipeline full: picks a topic (Gemini ideas or a 30-topic bank, never repeating), then renders it.
- **Spend guards:** max renders per day (default 1), max videos in flight (default 3), one job at a time, and no automatic retry of a failure until Retry is pressed.
- **Autopilot starts paused.** Send `/resume` to the bot.
- **`app/telegram_bot.py`** (long polling, only the configured chat is obeyed):
  - Review message: thumbnail, 480p preview, and Approve / Redo visuals / Reject buttons.
  - In manual song mode it sends the lyrics; the Suno MP3 sent as a reply is attached to the right video.
  - Upload confirmations, and failure messages with a Retry button.
  - Commands: `/status`, `/slots`, `/pause`, `/resume`, `/topic`.
- **YouTube upload:**
  - Sets `containsSyntheticMedia` (AI disclosure) and `selfDeclaredMadeForKids`.
  - Fixed an old bug: the upload sent `categoryId`/`language` and the read-only `madeForKids` inside `status`.
  - The manual "Altered content" step in Studio is gone.
- **Daily maintenance:** subscriber/view sync, publish promotion, and 30-second retention read from the YouTube Analytics API (`audienceWatchRatio`). The stage-0 gate now fills in automatically.
- **Dashboard:** new Autopilot tab for start/pause, slots, limits and theme.
- **`tests/test_14_autopilot.py`:** 13 cases.
  - The key one runs the full loop with in-process jobs: autopilot → lyrics → Telegram asks for the song → song sent by reply → render → review sent → Approve → YouTube upload (video + shorts) → scheduled.
  - Only Gemini, Telegram and YouTube network calls are faked.
- **`run_all --unit`:** 67 passed. The only 3 failures are the pre-flight checks for real keys.

## Still open (not code)

1. **Rotate the Supabase service-role key.** It was committed in `toto/deploy/toto.env.example` (commits `d5bb272`, `0a1dfec`). It's removed from the file, but git history can't be rewritten (AGENTS.md).
2. Rotate any API key that was ever pasted in a chat or screenshot.
3. Steps 1–8 in `docs/GO_LIVE_TELUGU.md`.
4. After 30 days: enter Magic Box's 30-second retention and review it alongside the per-language pilot metrics in `docs/ORIGINAL_CHANNEL_GROWTH_STRATEGY.md`.

## Known limits

- **Suno** has no public API.
- **Suno song (manual mode):** you send the MP3 as a Telegram reply. Set `SONG_PROVIDER=lyria` to make that automatic too, after checking how Telugu sounds.
- **Only one render or upload runs at a time** (a 4 GB server has room for one video assembly).
- **The dashboard does not work inside the Lovable preview** (there is no backend there). The public pages do.
