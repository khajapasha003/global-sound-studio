# Toto & Mimi Production Bot

Automates the pipeline we ran by hand for "Good Morning Song", "Idli Dosa
Song" and "Magic Box Colors" — with the one fix that mattered: **the song is
analysed first and every visual obeys its timing map.**

The app is configured for 11 languages and can publish to YouTube, Facebook,
and Instagram when each integration has valid credentials and approval. It
also ships a local control dashboard; strict-free mode and the quality gate
below deliberately prevent degraded renders from being auto-published.

## Security first

- No website passwords anywhere. Every service uses an **API key** (revocable)
  or **OAuth** (YouTube, Instagram). If a key leaks you rotate one key, not
  your identity.
- Keys live in `.env`, which is git-ignored. Never commit `.env`,
  `tokens/`, or `client_secret.json`.
- `TELEGRAM_CHAT_ID` is a **numeric account id, not your phone number**.
  Get it from `@userinfobot`.
- The dashboard binds to `127.0.0.1` on purpose. It can spend API credits, so
  it must not be reachable from the network.

## Install

```bash
pip install -r requirements.txt
cp .env.example .env             # then fill in your keys
```

ffmpeg is bundled via `imageio[ffmpeg]` — no separate install needed.

Put these in `data/`:
- `master_reference.png` — the Toto + Mimi side-by-side image

## Verify before you spend anything

Strict free mode is enabled by default (`FREE_ONLY=1`). It blocks paid Gemini,
Claude, Leonardo, Kling, Veo, and Lyria routes even when provider overrides are
present. A separate `GEMINI_FREE_API_KEY` may be used for free-tier text only;
quota errors never fall back to a paid key. Without it, lyrics use an offline
template. Songs still require an uploaded audio file, images use the free
fallback (unverified and not eligible for auto-approval), and video uses Ken
Burns camera movement rather than 3D character animation. Auto-approval happens
only when every quality check passes; warnings require review. Set `FREE_ONLY=0`
only if you intentionally accept paid API usage.
The offline lyric templates cover only six locales; the other configured
languages fail explicitly instead of silently publishing English lyrics. A
free-tier text key is required to generate those locales automatically.

Every API has a test case. None of them spend image or video credits.

```bash
python tests/run_all.py              # everything safe (default)
python tests/run_all.py --offline    # no network: setup, timing, render, dashboard
python tests/run_all.py --only kling # one API at a time
python tests/run_all.py --send       # also post a real Telegram test message
python tests/run_all.py --auth       # allow the one-time YouTube consent
```

Exit code is 0 when nothing failed, so this can gate a scheduled run.

## The dashboard

```bash
python -m app.seed        # load the 3 videos you already made
python -m app.server      # then open http://127.0.0.1:8000
```

Shows the 9 pipeline steps with live counts, the release calendar, what is
blocked waiting on you, localized per-video views, and the single channel's
subscriber growth.
Press **Sync from YouTube** to refresh the numbers.

Numbers are never invented — they stay at zero until a real sync fills them in.

## Run a production

```bash
# 1. plan only — free, no API spend
python main.py --topic "counting mangoes 1 to 10" --lang te --dry-run

# 2. full run for one localized upload
python main.py --topic "counting mangoes 1 to 10" --lang te \
               --publish "2026-08-20 06:30" \
               --playlist PLxxxxxxxx

# 3. continue after the manual Suno step
python main.py --resume mango_song_te --publish "2026-08-20 06:30"

# 4. the same topic as separate localized uploads to the same channel
python main.py --topic "counting mangoes 1 to 10" --lang en --publish "2026-08-21 06:30"
python main.py --topic "counting mangoes 1 to 10" --lang ta --publish "2026-08-22 06:30"
python main.py --topic "counting mangoes 1 to 10" --lang hi --publish "2026-08-23 06:30"
```

Each language writes to its own `output/<slug>_<lang>/` folder and uploads to
the same channel using `token.json`. Keep each language's separate output/job
folder; channel-level statistics are recorded once, while video statistics
remain specific to each localized upload.

## What each step does

| Step | Module | Automated? |
|---|---|---|
| 1. Lyrics + scene plan | `pipeline/lyrics.py` | ✅ Claude, per language |
| 2. Song | Suno | ⚠️ manual (no public API) — **once per language** |
| 3. **Timing map** | `pipeline/timing.py` | ✅ lyric/audio alignment; estimated timings are reported |
| 4. Scene images | `pipeline/images.py` | ✅ Leonardo |
| 5. Clips | `pipeline/video.py` | ✅ Kling image-to-video |
| 6. Assembly | `pipeline/assemble.py` | ✅ FFmpeg, retimed per slot |
| 7. Thumbnail + Shorts | `pipeline/thumbnail.py`, `assemble.py` | ✅ |
| 8. **Approval gate** | `pipeline/approval.py` | 🔒 Telegram buttons |
| 9. Upload + schedule | `pipeline/upload.py` | ✅ YouTube, shared channel authorization |
| 10. Instagram Reels | `app/instagram.py` | ⚠️ needs a public video URL |

## Three things stay manual on purpose

1. **Suno** has no official public API. Third-party wrappers break often and
   their commercial-rights position is unclear — with a monetised channel that
   is not a risk worth taking. **Four languages means four Suno sessions per
   topic.** This is the real cost of multi-language, and no code removes it.
2. **AI-disclosure toggle** ("Altered content = Yes") is not exposed by the
   YouTube API. The bot prints a reminder after every upload. It's 30 seconds
   and it protects the channel, so don't skip it.
3. **Instagram** downloads the video from a **public https URL** — it cannot
   read a file on this PC. Host the mp4 first, then pass that URL.

## Why the approval gate exists

YouTube demonetises channels for mass-produced, low-substance uploads. A bot
that publishes unattended is exactly that pattern. This one prepares
everything and stops — same rule as LARA BOT: the bot proposes, you merge.

## Character consistency

Text prompts alone cannot hold a character design across 11 scenes — that is
why videos 1 and 2 drifted. The bot now uses Leonardo's **Character Reference**
ControlNet (`preprocessorId: 133`) and chains the reference:

```
scene 1  →  data/master_reference.png   (initImageType: UPLOADED)
scene 2  →  the generated scene 1       (initImageType: GENERATED)
scene 3  →  the generated scene 1       (initImageType: GENERATED)
...
```

Scene 1 anchors to the official character sheet. Every later scene anchors to
**scene 1**, not to the sheet, because scene 1 is already in the show's render
style and lighting. Chaining to the immediately previous scene instead would
let small drifts compound down the sequence.

The uploaded reference id and the scene-1 anchor id are cached in
`output/<job>/images/_character_ref.json`, so resuming a job does not re-upload
or re-anchor. Delete that file to force a fresh anchor.

Put the Toto + Mimi character sheet at `data/master_reference.png`. If it is
missing or cannot be uploaded, image generation stops before spending credits;
text-only generation is not used because it causes character drift.

Reference strength is `Mid` (`_REFERENCE_STRENGTH` in `pipeline/images.py`).
`High` locks the design harder but fights the scene composition.

Every visual scene is matched to the audio-timed lyric line. Shorts preserve
the complete 16:9 frame inside a 9:16 canvas, using a blurred enlarged copy as
the background instead of cutting off characters at the left or right edges.
The render gate checks each Short's portrait dimensions and audio before review.
Updated renders use versioned `*_v2` assets so existing cached images, clips,
and landscape crops cannot silently override the corrected pipeline.

`VIDEO_PROVIDER=kenburns` moves the camera over a still image; it does not
animate character actions. Use `VIDEO_PROVIDER=kling` or `VIDEO_PROVIDER=veo`
when character animation is required. Veo also creates lyric-specific shots;
Kling animates the lyric-matched scene images and may still need human review.

## Known limits

- Kling occasionally morphs faces or duplicates props. Check every clip; the
  bot skips regeneration if a clip file already exists, so delete the bad one
  and re-run to retry just that scene.
- `--dry-run` prints the inexpensive audio-energy slot estimate. A full render
  aligns scene cuts to sung lyrics and reports whether timings came from audio
  or were estimated.
- A visual scene whose lyric does not match any sung line is assigned by
  sequence as a fallback; the quality report flags these lines as
  `scene meaning` warnings so they can be corrected before approval.
- Costs roughly ₹500–700 per video in Leonardo + Kling credits, **per
  language**.
- Instagram allows 25 published posts per account per 24 hours.
