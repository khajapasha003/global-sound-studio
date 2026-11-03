"""
pipeline/gemini.py
──────────────────
Every Google Gemini API call the pipeline makes, in one place:

  plan_json(system, prompt)          lyrics + scene plan (text -> JSON)
  image(prompt, references, dest)    one 16:9 scene image, characters held
                                     consistent by passing reference images
  song(prompt, dest)                 a full song with vocals (Lyria)
  json_reply(system, prompt, parts)  any JSON answer, optionally about audio/images
  animate(image, prompt, secs, dest) an animated shot from a first frame (Veo)

Uses the official `google-genai` SDK. Model ids come from config.py so a
retired model is a one-line change in toto.env, not a code change.

Errors are raised as GeminiError with a plain-English message; the job runner
shows that message on the video card.
"""
from __future__ import annotations

import datetime as dt
import re
import time
from pathlib import Path

import config
from config import (GEMINI_API_KEY, GEMINI_FREE_API_KEY, GEMINI_TEXT_MODEL, GEMINI_IMAGE_MODEL,
                    LYRIA_MODEL, VEO_MODEL, VEO_RESOLUTION, VEO_PRICE_PER_SEC, IMAGE_PRICE,
                    SONG_PRICE, TEXT_PRICE_IN_PER_M, TEXT_PRICE_OUT_PER_M)


class GeminiError(RuntimeError):
    code = None                 # HTTP status from Google, when there was one


class DailyLimit(GeminiError):
    """Google's per-day request limit for a model is used up (429). It resets at
    midnight Pacific time; retrying before that only fails again."""
    code = 429
    resume_at = None            # aware UTC datetime of the reset


IST = dt.timezone(dt.timedelta(hours=5, minutes=30))


def next_reset(now: dt.datetime | None = None) -> dt.datetime:
    """When per-day limits reset: midnight Pacific time (Gemini API rate-limit docs)."""
    now = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc)
    try:
        from zoneinfo import ZoneInfo
        pt = ZoneInfo("America/Los_Angeles")
        day = now.astimezone(pt).date() + dt.timedelta(days=1)
        return dt.datetime.combine(day, dt.time(0), tzinfo=pt).astimezone(dt.timezone.utc)
    except Exception:                           # no tz database: assume PST (the later one)
        reset = now.replace(hour=8, minute=0, second=0, microsecond=0)
        return reset if reset > now else reset + dt.timedelta(days=1)


def ist_text(when: dt.datetime) -> str:
    return when.astimezone(IST).strftime("%a %d %b %I:%M %p IST")


def _quota(e) -> tuple[str, str, float | None]:
    """(which quota, its limit, seconds Google asks to wait) from a 429's details."""
    qid, value, delay = "", "", None
    body = e.details if isinstance(getattr(e, "details", None), dict) else {}
    body = body.get("error", body) if isinstance(body.get("error", body), dict) else {}
    for d in body.get("details") or []:
        if not isinstance(d, dict):
            continue
        kind = str(d.get("@type", ""))
        if kind.endswith("QuotaFailure"):
            for v in d.get("violations") or []:
                if isinstance(v, dict):
                    qid = qid or " ".join(str(v.get(k) or "") for k in ("quotaId", "quotaMetric")).strip()
                    value = value or str(v.get("quotaValue") or "")
        elif kind.endswith("RetryInfo"):
            m = re.match(r"([\d.]+)s", str(d.get("retryDelay", "")))
            if m:
                delay = float(m.group(1))
    return qid, value, delay


def _per_day(qid: str) -> bool:
    flat = qid.lower().replace("_", "")
    return "perday" in flat or "daily" in flat


def _short(e) -> str:
    """Google's own sentence, without the raw JSON (which hid our hint when cut)."""
    msg, status = getattr(e, "message", None), getattr(e, "status", None)
    return f"{status}: {msg}".strip()[:300] if msg else str(e)[:300]


_CLIENT = None
_FREE_CLIENT = None

# Called as on_spend(kind, units, usd, note) after every paid call; the render
# points it at the spend ledger (app/spend.py). Never allowed to break a call.
on_spend = None


def _spend(kind: str, units: float, usd: float, note: str = ""):
    if on_spend is None:
        return
    try:
        on_spend(kind, units, usd, note)
    except Exception as e:
        print(f"   [WARN] spend not recorded: {e}")

# The SDK waits forever by default; one stalled connection then froze a render
# for hours with no error. Every call now gives up after this and is retried.
TIMEOUT_MS = 180_000          # text plan and scene images
SONG_TIMEOUT_MS = 600_000     # a full Lyria song takes longer


def client():
    global _CLIENT
    if _CLIENT is None:
        if not GEMINI_API_KEY:
            raise GeminiError("GEMINI_API_KEY is not set in toto.env "
                              "(get one free at aistudio.google.com -> Get API key)")
        from google import genai
        from google.genai import types
        _CLIENT = genai.Client(api_key=GEMINI_API_KEY,
                               http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    return _CLIENT


def free_client():
    """Client for the optional free-tier key (text-only work), or None."""
    global _FREE_CLIENT
    if _FREE_CLIENT is None and GEMINI_FREE_API_KEY:
        from google import genai
        from google.genai import types
        _FREE_CLIENT = genai.Client(api_key=GEMINI_FREE_API_KEY,
                                    http_options=types.HttpOptions(timeout=TIMEOUT_MS))
    return _FREE_CLIENT


def _text_call(make, what: str, attempts: int = 4):
    """Text-only work: never fall back to a paid key in strict free mode.
    `make(c)` builds the request for client c. Paid text use is recorded."""
    free = free_client()
    if config.FREE_ONLY:
        if free is None:
            raise GeminiError("Strict free mode: set GEMINI_FREE_API_KEY for optional free-tier text, "
                              "or use the offline template.")
        return _call(lambda: make(free), what, attempts=2)
    if free is not None:
        try:
            return _call(lambda: make(free), what, attempts=2)
        except GeminiError as e:
            if e.code not in (402, 403, 429) and "quota" not in str(e).lower():
                raise
            print(f"   {what}: free key busy ({e.code}); using the paid key")
    try:
        resp = _call(lambda: make(client()), what, attempts=attempts)
    except GeminiError as e:
        if getattr(e, 'code', None) == 402 and free is not None:
            print(f'   {what}: paid key depleted (402); retrying with free key')
            return _call(lambda: make(free), what, attempts=attempts)
        raise
    _text_cost(resp, what)
    return resp


def _text_cost(resp, what: str):
    u = getattr(resp, "usage_metadata", None)
    if u is None:
        return
    tin = getattr(u, "prompt_token_count", 0) or 0
    tout = (getattr(u, "candidates_token_count", 0) or 0) + (getattr(u, "thoughts_token_count", 0) or 0)
    if not isinstance(tin, (int, float)) or not isinstance(tout, (int, float)):
        return
    usd = tin * TEXT_PRICE_IN_PER_M / 1e6 + tout * TEXT_PRICE_OUT_PER_M / 1e6
    if usd > 0:
        _spend("text", 1, usd, what)


# Waits after a 429 that names no limit. Per-minute limits clear within a minute,
# so a 429 that is still there after ~2 minutes of waiting is a per-day limit (or
# the project's spend cap), and waiting longer only burns time.
LIMIT_WAITS = (20, 45, 60)
MINUTE_WINDOW = 60


def _daily(what: str, why: str, e) -> DailyLimit:
    reset = next_reset()
    err = DailyLimit(f"{what} failed (429): {why}. It resets at midnight Pacific time = "
                     f"{ist_text(reset)}. Work already made is kept. Your limits: "
                     "aistudio.google.com/rate-limit")
    err.resume_at = reset
    return err


def _call(fn, what: str, attempts: int = 4):
    """Retry rate limits, server errors and timeouts with backoff; fail fast on the rest."""
    import httpx
    from google.genai import errors
    delay = 8
    limited = 0.0                               # seconds waited on 429s so far
    for i in range(attempts):
        try:
            return fn()
        except (httpx.TimeoutException, httpx.TransportError) as e:
            if i == attempts - 1:
                raise GeminiError(f"{what} failed: no answer from Google after {attempts} tries "
                                  f"({type(e).__name__}). Check the server's internet, then Retry.") from e
            print(f"   {what}: {type(e).__name__}, retrying in {delay}s...")
            time.sleep(delay)
            delay *= 2
        except errors.APIError as e:
            code = getattr(e, "code", None)
            qid, limit, wait = _quota(e) if code == 429 else ("", "", None)
            if code == 429 and _per_day(qid):
                raise _daily(what, f"Google's DAILY limit for this model is used up "
                                   f"({qid}{f', {limit} a day' if limit else ''})", e) from e
            retryable = code in (429, 500, 502, 503, 504)
            if not retryable or i == attempts - 1:
                if code == 429 and limited >= MINUTE_WINDOW:
                    raise _daily(what, f"Google still refused after {limited:.0f} s of waiting, so it is "
                                       "not a per-minute limit: the DAILY limit for this model is used up "
                                       "(or the project's spend cap in AI Studio → Spend)", e) from e
                hint = ""
                if code == 402:
                    hint = (" Gemini prepaid credits are used up: AI Studio → Billing → Buy credits "
                            "(minimum $5), then /credits <balance> in Telegram and Retry.")
                elif code == 429:
                    hint = (f" Google's rate limit{f' ({qid}, limit {limit})' if qid else ''}. "
                            "It usually clears within minutes; then Retry. Your limits: "
                            "aistudio.google.com/rate-limit")
                elif code == 404 or (code == 400 and "not found" in str(e).lower()):
                    hint = " The model id may be retired; set a current one in toto.env."
                text = _short(e) if code in (402, 429) else str(e)
                err = GeminiError(f"{what} failed ({code}): {text}.{hint}")
                err.code = code
                raise err from e
            if code == 429:
                pause = min(max(wait, 1), 120) if wait else LIMIT_WAITS[min(i, len(LIMIT_WAITS) - 1)]
                limited += pause
            else:
                pause = delay
            print(f"   {what}: HTTP {code}{f' ({qid})' if qid else ''}, retrying in {pause:g}s...")
            time.sleep(pause)
            delay *= 2


def _parts(response):
    for cand in (response.candidates or []):
        if cand.content and cand.content.parts:
            yield from cand.content.parts


def plan_json(system: str, prompt: str) -> str:
    """Return the model's JSON text for the lyrics/scene plan."""
    from google.genai import types
    resp = _text_call(lambda c: c.models.generate_content(
        model=GEMINI_TEXT_MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            max_output_tokens=16000,
            temperature=0.9,
        ),
    ), "Gemini plan")
    text = "".join(p.text for p in _parts(resp) if p.text and not p.thought)
    if not text.strip():
        reason = resp.candidates[0].finish_reason if resp.candidates else "no candidates"
        raise GeminiError(f"Gemini returned no text (finish reason: {reason}). "
                          "Try rewording the topic.")
    return text


def _mime(path: Path) -> str:
    return {".png": "image/png", ".webp": "image/webp"}.get(path.suffix.lower(), "image/jpeg")


def image(prompt: str, references: list[Path], dest: Path) -> Path:
    """Generate one 16:9 image. `references` hold the characters on-model."""
    if config.FREE_ONLY:
        raise GeminiError("Gemini image generation is disabled in strict free mode.")
    from google.genai import types
    contents = [types.Part.from_bytes(data=r.read_bytes(), mime_type=_mime(r))
                for r in references if r and r.exists()]
    contents.append(prompt)
    resp = _call(lambda: client().models.generate_content(
        model=GEMINI_IMAGE_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            response_modalities=["IMAGE"],
            image_config=types.ImageConfig(aspect_ratio="16:9"),
        ),
    ), "Gemini image")
    _spend("image", 1, IMAGE_PRICE, dest.name)       # billed per generated image
    for p in _parts(resp):
        if p.inline_data and (p.inline_data.mime_type or "").startswith("image/"):
            dest.parent.mkdir(parents=True, exist_ok=True)
            _save_as_jpeg(p.inline_data.data, dest)
            return dest
    reason = resp.candidates[0].finish_reason if resp.candidates else "no candidates"
    raise GeminiError(f"Gemini returned no image (finish reason: {reason}). "
                      "The scene prompt may have been filtered; edit it in job.json.")


def _save_as_jpeg(data: bytes, dest: Path):
    from io import BytesIO
    from PIL import Image
    img = Image.open(BytesIO(data)).convert("RGB")
    img.save(dest, "JPEG", quality=92)


def song(prompt: str, dest: Path) -> Path:
    """Full song with vocals from Lyria. Saved as MP3."""
    if config.FREE_ONLY:
        raise GeminiError("Lyria song generation is disabled in strict free mode.")
    from google.genai import types
    resp = _call(lambda: client().models.generate_content(
        model=LYRIA_MODEL, contents=prompt,
        config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=SONG_TIMEOUT_MS)),
    ), "Lyria song", attempts=3)
    _spend("song", 1, SONG_PRICE, dest.name)
    for p in _parts(resp):
        if p.inline_data and (p.inline_data.mime_type or "").startswith("audio/"):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(p.inline_data.data)
            return dest
    raise GeminiError("Lyria returned no audio. Use the manual Suno upload for this video.")


def json_reply(system: str, prompt: str, parts: list | None = None, what: str = "Gemini") -> str:
    """JSON text from the text model; `parts` can carry audio or images to look at."""
    from google.genai import types
    contents = list(parts or []) + [prompt]
    resp = _text_call(lambda c: c.models.generate_content(
        model=GEMINI_TEXT_MODEL,
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system,
            response_mime_type="application/json",
            max_output_tokens=16000,
            temperature=0.4,
        ),
    ), what)
    text = "".join(p.text for p in _parts(resp) if p.text and not p.thought)
    if not text.strip():
        raise GeminiError(f"{what}: no answer from Gemini")
    return text


def image_part(path: Path):
    from google.genai import types
    return types.Part.from_bytes(data=path.read_bytes(), mime_type=_mime(path))


def audio_part(path: Path):
    from google.genai import types
    mime = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4"}.get(
        path.suffix.lower(), "audio/mpeg")
    return types.Part.from_bytes(data=path.read_bytes(), mime_type=mime)


class VeoFiltered(GeminiError):
    """Veo refused this shot (safety filter). The caller can fall back to a still."""


VEO_POLL_SECONDS = 10
VEO_WAIT_SECONDS = 600          # one shot normally takes 1-3 minutes
_UNSUPPORTED = re.compile(r"`(\w+)` isn't supported by this model")
# API parameter name -> google-genai GenerateVideosConfig field, where they differ
_API_NAMES = {"sampleCount": "number_of_videos", "numberOfVideos": "number_of_videos"}


# A Veo operation can finish with "high demand, try again later" (Google overloaded).
# That is not a fault of the shot: it is sent again after these waits.
VEO_BUSY_WAITS = (60, 180)
_BUSY_CODES = (4, 13, 14)                     # DEADLINE_EXCEEDED, INTERNAL, UNAVAILABLE
_BUSY_WORDS = ("high demand", "overloaded", "try again later", "temporarily", "unavailable",
               "internal error", "deadline exceeded")
_FILTERED = re.compile(r"safety|filter|blocked|responsible ai|\brai\b", re.I)


def _snake(name: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", name).lower()


def animate(first_frame: Path, prompt: str, seconds: int, dest: Path,
            negative: str = "") -> Path:
    """
    Animate one shot with Veo from its first frame (keeps the characters on-model).
    Veo also makes sound; the assembler drops it and uses the song.
    """
    if config.FREE_ONLY:
        raise GeminiError("Veo video generation is disabled in strict free mode.")
    from google.genai import types
    image = types.Image(image_bytes=first_frame.read_bytes(), mime_type=_mime(first_frame))
    # Veo 3.1 Lite rejects `negativePrompt`, so what to avoid goes into the prompt text.
    # Only settings the Veo docs list for Lite are sent (aspectRatio, resolution,
    # durationSeconds); the number of videos is left at its default of 1.
    text = prompt + (f" Avoid: {negative}." if negative else "")
    settings = {"aspect_ratio": "16:9", "resolution": VEO_RESOLUTION,
                "duration_seconds": int(seconds)}
    def once():
        while True:
            try:
                op = _call(lambda: client().models.generate_videos(
                    model=VEO_MODEL, prompt=text, image=image,
                    config=types.GenerateVideosConfig(**settings)), "Veo shot")
                break
            except GeminiError as e:
                # "`fooBar` isn't supported by this model": send the shot without that setting
                m = _UNSUPPORTED.search(str(e))
                key = _API_NAMES.get(m.group(1), _snake(m.group(1))) if m else ""
                if e.code != 400 or key not in settings or key == "duration_seconds":
                    raise
                print(f"   Veo: {m.group(1)} is not supported by {VEO_MODEL}; sending without it")
                settings.pop(key)
        waited = 0
        while not op.done:
            if waited >= VEO_WAIT_SECONDS:
                raise GeminiError(f"Veo shot not ready after {VEO_WAIT_SECONDS // 60} minutes "
                                  "(Google busy); try again later")
            time.sleep(VEO_POLL_SECONDS)
            waited += VEO_POLL_SECONDS
            op = _call(lambda: client().operations.get(op), "Veo status")
        # Counted even when Veo then refuses the shot: over-counting keeps the budget safe.
        _spend("veo", int(seconds), int(seconds) * VEO_PRICE_PER_SEC, dest.name)
        return op

    for attempt in range(len(VEO_BUSY_WAITS) + 1):
        op = once()
        if not op.error:
            break
        msg = str(op.error.get("message") if isinstance(op.error, dict) else op.error)
        code = op.error.get("code") if isinstance(op.error, dict) else None
        # "This model is currently experiencing high demand ... try again later" arrives
        # inside the finished operation, not as an HTTP error: wait and send the shot again
        busy = code in _BUSY_CODES or any(w in msg.lower() for w in _BUSY_WORDS)
        if busy and attempt < len(VEO_BUSY_WAITS):
            print(f"   Veo busy ({msg[:80]}); trying the shot again in {VEO_BUSY_WAITS[attempt]}s")
            time.sleep(VEO_BUSY_WAITS[attempt])
            continue
        if busy:
            raise GeminiError(f"Veo shot failed (Google busy): {msg[:300]}")
        if _FILTERED.search(msg):
            raise VeoFiltered(f"Veo refused the shot: {msg[:200]}")
        raise GeminiError(f"Veo shot failed: {msg[:300]}")
    res = op.response or op.result
    videos = list(getattr(res, "generated_videos", None) or [])
    if not videos:
        reasons = "; ".join(getattr(res, "rai_media_filtered_reasons", None) or []) or "no video returned"
        raise VeoFiltered(f"Veo returned no video: {reasons[:200]}")
    video = videos[0].video
    data = video.video_bytes or _call(lambda: client().files.download(file=video), "Veo download")
    if not data:
        raise GeminiError("Veo video could not be downloaded")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(".part.mp4")
    tmp.write_bytes(data)
    tmp.replace(dest)
    return dest
