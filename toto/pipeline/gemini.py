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

import time
from pathlib import Path

from config import (GEMINI_API_KEY, GEMINI_TEXT_MODEL, GEMINI_IMAGE_MODEL, LYRIA_MODEL,
                    VEO_MODEL, VEO_RESOLUTION)


class GeminiError(RuntimeError):
    pass


_CLIENT = None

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


def _call(fn, what: str, attempts: int = 4):
    """Retry rate limits, server errors and timeouts with backoff; fail fast on the rest."""
    import httpx
    from google.genai import errors
    delay = 8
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
            retryable = code in (429, 500, 502, 503, 504)
            if not retryable or i == attempts - 1:
                hint = ""
                if code == 429:
                    hint = (" Free-tier daily limit reached; wait until tomorrow or enable "
                            "billing on the key in Google AI Studio.")
                elif code in (400, 404) and "model" in str(e).lower():
                    hint = " The model id may be retired; set a current one in toto.env."
                raise GeminiError(f"{what} failed ({code}): {e}.{hint}") from e
            print(f"   {what}: HTTP {code}, retrying in {delay}s...")
            time.sleep(delay)
            delay *= 2


def _parts(response):
    for cand in (response.candidates or []):
        if cand.content and cand.content.parts:
            yield from cand.content.parts


def plan_json(system: str, prompt: str) -> str:
    """Return the model's JSON text for the lyrics/scene plan."""
    from google.genai import types
    resp = _call(lambda: client().models.generate_content(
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
    from google.genai import types
    resp = _call(lambda: client().models.generate_content(
        model=LYRIA_MODEL, contents=prompt,
        config=types.GenerateContentConfig(http_options=types.HttpOptions(timeout=SONG_TIMEOUT_MS)),
    ), "Lyria song", attempts=3)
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
    resp = _call(lambda: client().models.generate_content(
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


def audio_part(path: Path):
    from google.genai import types
    mime = {".mp3": "audio/mpeg", ".wav": "audio/wav", ".m4a": "audio/mp4"}.get(
        path.suffix.lower(), "audio/mpeg")
    return types.Part.from_bytes(data=path.read_bytes(), mime_type=mime)


class VeoFiltered(GeminiError):
    """Veo refused this shot (safety filter). The caller can fall back to a still."""


VEO_POLL_SECONDS = 10
VEO_WAIT_SECONDS = 600          # one shot normally takes 1-3 minutes


def animate(first_frame: Path, prompt: str, seconds: int, dest: Path,
            negative: str = "") -> Path:
    """
    Animate one shot with Veo from its first frame (keeps the characters on-model).
    Veo also makes sound; the assembler drops it and uses the song.
    """
    from google.genai import types
    image = types.Image(image_bytes=first_frame.read_bytes(), mime_type=_mime(first_frame))
    config = types.GenerateVideosConfig(
        aspect_ratio="16:9", resolution=VEO_RESOLUTION, duration_seconds=int(seconds),
        number_of_videos=1, negative_prompt=negative or None)
    op = _call(lambda: client().models.generate_videos(
        model=VEO_MODEL, prompt=prompt, image=image, config=config), "Veo shot")
    waited = 0
    while not op.done:
        if waited >= VEO_WAIT_SECONDS:
            raise GeminiError(f"Veo shot not ready after {VEO_WAIT_SECONDS // 60} minutes")
        time.sleep(VEO_POLL_SECONDS)
        waited += VEO_POLL_SECONDS
        op = _call(lambda: client().operations.get(op), "Veo status")
    if op.error:
        msg = str(op.error.get("message") if isinstance(op.error, dict) else op.error)
        if any(w in msg.lower() for w in ("safety", "filter", "blocked", "responsible ai", "rai")):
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
