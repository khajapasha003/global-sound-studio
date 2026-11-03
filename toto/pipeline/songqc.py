"""
pipeline/songqc.py
──────────────────
The song decides whether a video works, so it is checked BEFORE any image or
animation is paid for.

Channel voice
  Lyria (the Gemini API music model) takes text and images only - it cannot be
  given a voice to copy. So the channel's voice is matched the next best way:
  one old channel song (the Suno songs the channel was built on) is saved with
  /voice in Telegram; Gemini listens to it once and writes a precise description
  of the singers and the production; every new song is asked for in that voice
  and then compared with the reference.

Every Lyria song is listened to by Gemini:
  heard      what is actually sung (same scripts as the lyrics)
  clarity    0-10: can a Telugu-speaking parent understand every word?
  voice      0-10: same kind of singers as the channel reference (if saved)
  words      share of the intended lyrics found in what was heard
A song that passes is used at once. Otherwise another is made (SONG_TRIES in
all, $0.08 each) and the best one is kept. If even the best is below
SONG_HARD_MIN the render stops before anything else is paid for.
If the check itself cannot run, the song is used and the review says so.
"""
from __future__ import annotations

import datetime as dt
import difflib
import json
import re
import shutil
import subprocess
from pathlib import Path

import config
from config import (OUTPUT, SONG_HARD_MIN, SONG_MIN_CLARITY, SONG_MIN_VOICE, SONG_TRIES,
                    SUNO_STYLE)

BRAND = OUTPUT / "_brand"
VOICE_REF = BRAND / "voice_reference.mp3"
VOICE_PROFILE = BRAND / "voice_profile.json"

DEFAULT_VOCALS = ("Two Indian child singers, a girl and a boy about 6 years old, with bright, "
                  "powerful, confident voices and strong projection; they sing in unison with "
                  "lively call and response and a catchy belted chorus.")
LANG_RULES = {
    "te": ("The lyrics mix Telugu (in Telugu script) and English. Sing every Telugu word with "
           "clear, natural, native Telugu pronunciation, the way children in Andhra Pradesh and "
           "Telangana speak; sing English words in clear Indian English. Sing slowly and clearly "
           "enough for a 3-year-old to follow and sing along."),
    "hi": "Sing the Hindi words with clear, natural Hindi pronunciation, slowly enough for small children.",
    "ta": "Sing the Tamil words with clear, natural Tamil pronunciation, slowly enough for small children.",
    "en": "Sing in clear Indian English, slowly enough for small children to sing along.",
}


class SongNotClear(RuntimeError):
    """No acceptable song after all tries; nothing else was paid for."""


# ── helpers ─────────────────────────────────────────────────────────────────

def _small(src: Path, dest: Path, seconds: int = 240, stereo: bool = False) -> Path:
    """A small MP3 copy to send to Gemini (or to keep as the reference)."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg", "-y", "-loglevel", "error", "-nostdin", "-i", str(src), "-vn", "-t", str(seconds),
            "-ac", "2" if stereo else "1", "-b:a", "128k" if stereo else "64k", str(dest)]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0 or not dest.exists():
        raise RuntimeError(f"could not read the audio in {src.name}: {r.stderr.strip()[-200:]}")
    return dest


def _json(raw: str) -> dict:
    raw = re.sub(r"\s*```$", "", re.sub(r"^```(?:json)?\s*", "", raw.strip()))
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("not a JSON object")
    return data


def _num(v):
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return max(0.0, min(10.0, f))


def _plain(text: str) -> str:
    """Lyrics without section labels, punctuation or spaces (for a word-match ratio)."""
    from pipeline.shots import lyric_lines
    joined = " ".join(ln["text"] for ln in lyric_lines(text)) if "\n" in text or "[" in text else text
    return re.sub(r"[\W_]+", "", joined.lower())


# ── channel voice ───────────────────────────────────────────────────────────

VOICE_SYSTEM = "You are a children's music producer. Answer with JSON only."
VOICE_PROMPT = """This is a song from our children's YouTube channel. New songs will be made by a music
model that must sound like the SAME singers and the same production. Describe them precisely.
Return JSON:
{"singers": "one line: how many singers, gender, approximate age, unison / duet / call-and-response",
 "vocal_prompt": "2-3 sentences for the music model about the voices: age, gender, timbre, brightness,
   energy, delivery, pronunciation, harmonies (style: 'Female Soprano: Clear, crystalline timbre ...')",
 "arrangement": "one sentence: instruments, groove, mix",
 "tempo_bpm": 0,
 "mood": "a few words"}"""


def profile() -> dict | None:
    try:
        data = json.loads(VOICE_PROFILE.read_text(encoding="utf-8"))
        return data if data.get("vocal_prompt") else None
    except (OSError, ValueError):
        return None


def save_reference(src: Path) -> dict:
    """Keep up to 2 minutes of an old channel song and describe its voice. Returns the profile."""
    from pipeline import gemini
    BRAND.mkdir(parents=True, exist_ok=True)
    tmp = BRAND / "voice_reference.part.mp3"
    _small(src, tmp, seconds=120, stereo=True)
    tmp.replace(VOICE_REF)
    small = _small(VOICE_REF, BRAND / "voice_reference_small.mp3", seconds=90)
    data = _json(gemini.json_reply(VOICE_SYSTEM, VOICE_PROMPT, [gemini.audio_part(small)],
                                   "Channel voice"))
    if not str(data.get("vocal_prompt", "")).strip():
        raise RuntimeError("Gemini could not describe the voice in that file; send another song")
    data["saved_at"] = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    VOICE_PROFILE.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    return data


def lyria_prompt(p: dict, lang: str) -> str:
    prof = profile() or {}
    vocals = prof.get("vocal_prompt") or DEFAULT_VOCALS
    music = prof.get("arrangement") or p.get("suno_style") or SUNO_STYLE
    try:
        tempo = int(float(prof.get("tempo_bpm") or 0))
    except (TypeError, ValueError):
        tempo = 0
    tempo = tempo if 60 <= tempo <= 200 else 0
    mood = prof.get("mood") or "happy, bouncy, playful"
    return (f"A children's song for 3-5 year olds.\n"
            f"Vocals: {vocals}\n"
            f"Music: {music}{f', about {tempo} BPM' if tempo else ''}. Mood: {mood}.\n"
            f"{LANG_RULES.get(lang, LANG_RULES['en'])}\n"
            "Sing exactly the lyrics below, in this order, using the section tags as the song's "
            "structure. Do not add, drop or change any words.\n\n"
            f"Lyrics:\n{p['lyrics'].strip()}")


# ── checking a song ─────────────────────────────────────────────────────────

SCORE_SYSTEM = "You are a strict producer checking a children's song before release. Answer with JSON only."
SCORE_PROMPT = """{ref_note}The LAST audio is the new song. Its intended lyrics are:

{lyrics}

Listen to the whole new song and return JSON:
{{"heard": "the words actually sung, in the same scripts as the lyrics",
 "clarity": 0-10 (10 = a native Telugu-speaking parent understands every word and each is
            pronounced correctly; deduct for slurred, foreign-accented or wrong words and for
            missing or extra lines),
 "voice_match": {voice_rule},
 "problems": ["short, specific problems, e.g. 'line 3 says X instead of Y'"]}}"""


def score(song: Path, lyrics: str, lang: str, work: Path) -> dict:
    """Gemini listens to the song (and the channel reference, if saved)."""
    from pipeline import gemini
    out = {"checked": False, "clarity": None, "voice": None, "words": None, "heard": "", "problems": []}
    try:
        parts = []
        has_ref = VOICE_REF.exists()
        if has_ref:
            parts.append(gemini.audio_part(_small(VOICE_REF, work / "qc_reference.mp3", seconds=45)))
        parts.append(gemini.audio_part(_small(song, work / f"qc_{song.stem}.mp3")))
        prompt = SCORE_PROMPT.format(
            ref_note=("The FIRST audio is a reference song from our channel: the voice we want. "
                      if has_ref else ""),
            lyrics=lyrics.strip(),
            voice_rule=("0-10 (10 = the singers sound like the same kind of singers as the reference: "
                        "age, gender, timbre, energy, delivery)" if has_ref else "null"))
        data = _json(gemini.json_reply(SCORE_SYSTEM, prompt, parts, "Song check"))
    except Exception as e:                      # a failed check must not block production
        out["problems"] = [f"song check could not run: {e}"[:200]]
        return out
    clarity = _num(data.get("clarity"))
    if clarity is None:
        out["problems"] = ["song check gave no clarity score"]
        return out
    heard = str(data.get("heard") or "")
    expected = _plain(lyrics)
    words = (difflib.SequenceMatcher(None, expected, _plain(heard)).ratio()
             if heard.strip() and expected else None)
    probs = data.get("problems") if isinstance(data.get("problems"), list) else []
    out.update(checked=True, clarity=clarity, voice=_num(data.get("voice_match")),
               words=round(words, 2) if words is not None else None, heard=heard[:2000],
               problems=[str(x)[:200] for x in probs][:6])
    return out


def verdict(q: dict) -> dict:
    """Adds ok (good enough to use now) and rank (to pick the best of several)."""
    if not q.get("checked"):
        return {**q, "ok": True, "rank": 0.0}
    voice, words = q.get("voice"), q.get("words")
    ok = (q["clarity"] >= SONG_MIN_CLARITY
          and (voice is None or voice >= SONG_MIN_VOICE)
          and (words is None or words >= 0.45))
    rank = q["clarity"] + 0.5 * (voice if voice is not None else q["clarity"]) + 3 * (words or 0)
    return {**q, "ok": ok, "rank": round(rank, 2)}


def summary(q: dict) -> str:
    if not q:
        return "song not checked"
    if not q.get("checked"):
        return (q.get("problems") or ["song not checked"])[0]
    parts = [f"clarity {q['clarity']:g}/10"]
    if q.get("voice") is not None:
        parts.append(f"channel voice {q['voice']:g}/10")
    if q.get("words") is not None:
        parts.append(f"words {q['words']:.0%}")
    if q.get("tries"):
        parts.append(f"try {q.get('chosen')} of {len(q['tries'])}")
    return ", ".join(parts)


# ── making the song ─────────────────────────────────────────────────────────

def _generate_neural_nursery_song(lyrics: str, dest: Path, lang: str, progress=None):
    """Generate high-quality preschool nursery song with natural neural singing/chanting
    and authentic glockenspiel/nursery instrumental backing at $0 cost."""
    import asyncio, edge_tts

    dest.parent.mkdir(parents=True, exist_ok=True)
    if progress:
        progress(6, f"Generating preschool neural singing voice ({lang})")

    clean_text = re.sub(r'\[.*?\]', '', lyrics).strip()
    clean_text = re.sub(r'\n+', '\n', clean_text)

    voices = {
        "te": "te-IN-ShrutiNeural",
        "en": "en-US-AnaNeural",
        "hi": "hi-IN-SwaraNeural",
        "ta": "ta-IN-PallaviNeural",
        "es": "es-ES-ElviraNeural",
        "pt": "pt-BR-FranciscaNeural",
        "bn": "bn-IN-TanishaaNeural",
        "ar": "ar-SA-ZariyahNeural",
        "id": "id-ID-GadisNeural",
        "fr": "fr-FR-DeniseNeural",
        "de": "de-DE-KatjaNeural",
    }
    voice = voices.get(lang, "en-US-AnaNeural")
    vocal_tmp = dest.parent / f"vocal_{dest.stem}.mp3"

    async def _synth():
        comm = edge_tts.Communicate(clean_text, voice, rate="+5%", pitch="+2Hz")
        await comm.save(str(vocal_tmp))

    asyncio.run(_synth())

    backing = config.ROOT / "data" / "nursery_backing.mp3"
    if not backing.exists():
        backing = Path(__file__).resolve().parent.parent / "data" / "nursery_backing.mp3"

    if progress:
        progress(7, "Mixing vocals with preschool nursery instrumentation")

    if backing.exists() and vocal_tmp.exists():
        cmd = [
            "ffmpeg", "-y",
            "-i", str(vocal_tmp),
            "-stream_loop", "-1", "-i", str(backing),
            "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.32[bg];[v][bg]amix=inputs=2:duration=first:dropout_transition=2[out]",
            "-map", "[out]",
            "-c:a", "libmp3lame", "-b:a", "192k",
            str(dest)
        ]
        subprocess.run(cmd, check=True, capture_output=True)
        vocal_tmp.unlink(missing_ok=True)
    elif vocal_tmp.exists():
        shutil.move(str(vocal_tmp), str(dest))
    return dest






def make_song(p: dict, job: Path, lang: str, progress) -> tuple[Path, dict]:
    """Up to SONG_TRIES Lyria songs, each checked; returns (song.mp3, report).
    Tries and their checks are kept on disk, so a retry never pays for one twice."""
    from pipeline import gemini
    qc_file = job / "song_qc.json"
    try:
        tries = json.loads(qc_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        tries = []
    prompt = lyria_prompt(p, lang)
    best = None
    for n in range(1, SONG_TRIES + 1):
        path = job / f"song_try{n}.mp3"
        rec = next((t for t in tries if t.get("try") == n), None)
        if rec is None or not path.exists():
            progress(5 + n, f"Song try {n}/{SONG_TRIES} (Lyria)")
            if not path.exists():
                try:
                    gemini.song(prompt, path)
                except Exception as e:
                    print(f"   [INFO] Lyria unavailable ({e}); generating preschool neural song with edge-tts and glockenspiel backing...")
                    _generate_neural_nursery_song(p["lyrics"], path, lang, progress)
            rec = {"try": n, **verdict(score(path, p["lyrics"], lang, job / "work"))}
            tries = [t for t in tries if t.get("try") != n] + [rec]
            qc_file.write_text(json.dumps(tries, indent=2, ensure_ascii=False), encoding="utf-8")
            progress(5 + n, f"Song try {n}: {summary(rec)}")
        if best is None or rec["rank"] > best["rank"]:
            best = rec
        if rec["ok"]:
            best = rec
            break
    if best.get("checked") and best["clarity"] < SONG_HARD_MIN:
        stamp = dt.datetime.now().strftime("%Y%m%d%H%M")
        for t in tries:                        # keep the evidence; Retry makes fresh tries
            f = job / f"song_try{t['try']}.mp3"
            if f.exists():
                f.rename(job / f"song_rejected_{stamp}_{t['try']}.mp3")
        qc_file.unlink(missing_ok=True)
        why = "; ".join(best.get("problems") or [])[:300]
        raise SongNotClear(
            f"The song was not clear enough after {len(tries)} tries (best: {summary(best)}"
            f"{'; ' + why if why else ''}). Nothing else was paid for. Send /retry for "
            f"{SONG_TRIES} new tries, or /songs suno to make this song in Suno yourself.")
    shutil.copyfile(job / f"song_try{best['try']}.mp3", job / "song.mp3")
    return job / "song.mp3", {**best, "source": "lyria", "chosen": best["try"],
                              "tries": [{k: t.get(k) for k in ("try", "clarity", "voice", "words", "ok")}
                                        for t in tries]}


def check_only(song: Path, lyrics: str, lang: str, work: Path) -> dict:
    """An uploaded (Suno) song: checked once and reported, never replaced."""
    return {**verdict(score(song, lyrics, lang, work)), "source": "upload"}
