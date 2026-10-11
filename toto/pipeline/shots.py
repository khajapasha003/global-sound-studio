"""
pipeline/shots.py
─────────────────
VIDEO_PROVIDER=veo: one animated shot per lyric line, cut exactly on the song.

Why: the still-image pipeline placed scenes by loudness, not by words, and only
moved a camera over pictures. Small children watch characters that move, sing
and do what the song says ("clap" -> they clap). So:

  1. lyric_lines()  the plan's lyrics, one entry per sung line (section kept)
  2. align()        Gemini listens to the song and returns when each line is
                    sung; checked and repaired, with an estimate as fallback
  3. plan_shots()   one shot per distinct line (a repeated chorus line reuses
                    its shot), written in English for the image/video models,
                    plus a "spike" close-up: Toto and Mimi on bright yellow,
                    looking at the viewer (the 1:05 retention spike)
  4. fit_budget()   merges neighbouring verse lines until Veo seconds <= cap and
                    shots <= VEO_MAX_SHOTS (one video per day of Google's Veo limit)
  5. make_shots()   first frame per shot (Gemini image, character sheet as
                    reference) -> Veo animates it; cached per shot on disk;
                    a shot Veo refuses falls back to camera moves on its frame
  6. timeline()     contiguous slots for assemble.build(): every line's shot
                    starts when the line starts; intro/outro/long breaks use
                    the spike shot

Editing rules (what a human music-video editor would do):
  * cuts land on the beat: each line's cut moves to the nearest beat within 0.25 s
  * a repeated shot (chorus) starts at a different point of its clip each time
  * the yellow close-up is the channel's signature: made once, reused in every
    video (same opening for the brand, and no cost after the first video)
  * every first frame is compared with the character sheet before Veo is paid;
    an off-model frame is redrawn once with the problems spelled out
  * Ammamma appears only when a line is about her, always with silver-white hair

Everything a retry needs (lines, timing, shots) is stored in job.json, and
every finished frame/clip is on disk, so a retry never pays twice.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from config import (AMMAMMA, CHARACTER_REF, FRAME_MIN_SCORE, IMAGE_NEGATIVE, IMAGE_PRICE, MIMI,
                    OUTPUT, STYLE_SUFFIX, TOTO, VEO_MAX_SECONDS, VEO_MAX_SHOTS, VEO_PRICE_PER_SEC,
                    VIDEO_NEGATIVE)

VEO_LENGTHS = (4, 6, 8)          # seconds Veo can make
MIN_SPEED = 0.8                  # a shot may be slowed this much to fill its line
SPIKE_ID = 0                     # shot id of the yellow close-up
CHARS = f"Toto ({TOTO}) and Mimi ({MIMI})"
SPIKE_ACTION = ("Close-up of Toto and Mimi side by side on a plain bright yellow background, "
                "both looking straight into the camera with big happy smiles, waving and "
                "bouncing to the beat")

BRAND = OUTPUT / "_brand"
SIGNATURE_FRAME = BRAND / "signature.jpg"     # the yellow close-up, shared by every video
SIGNATURE_CLIP = BRAND / "signature.mp4"
SNAP_WINDOW = 0.25                           # a cut moves to a beat at most this far
_GRANNY = re.compile(r"ammamma|grand ?m|granny|అమ్మమ్మ|నానమ్మ|బామ్మ", re.I)


def cast(text: str) -> str:
    """The characters for a prompt: Ammamma only when the shot is about her."""
    return CHARS + (f", and {AMMAMMA}" if _GRANNY.search(text or "") else "")


_LABEL = re.compile(r"^\s*(\[[^\]]*\]|\([^)]*\)|(verse|chorus|bridge|intro|outro|hook|pre-chorus)"
                    r"\s*\d*\s*:?)\s*$", re.I)


# ── 1. lyric lines ──────────────────────────────────────────────────────────

def lyric_lines(lyrics: str) -> list[dict]:
    """[{i, text, section}] for every sung line; section labels are not lines."""
    out, section = [], "verse"
    for raw in lyrics.splitlines():
        line = raw.strip()
        if not line:
            continue
        if _LABEL.match(line):
            section = re.sub(r"[\[\]():\d]", "", line).strip().lower() or section
            continue
        out.append({"i": len(out) + 1, "text": line, "section": section})
    return out


def _key(text: str) -> str:
    return re.sub(r"[\W_]+", " ", text.lower()).strip()


# ── 2. timing ───────────────────────────────────────────────────────────────

ALIGN_SYSTEM = "You align song lyrics to the audio of the song. Answer with JSON only."
ALIGN_PROMPT = """The audio is a children's song. These are its lyric lines, in the order they are sung
(a line that is repeated in the song is listed again each time):

{lines}

For EVERY numbered line give the time in seconds when singing of that line starts and ends.
Return {{"lines": [{{"i": 1, "start": 0.0, "end": 0.0}}, ...]}} with one entry per number."""


def _estimate(lines: list[dict], duration: float) -> list[dict]:
    """Spread the lines over the sung part, in proportion to their length."""
    intro = min(6.0, duration * 0.08)
    outro = min(5.0, duration * 0.06)
    span = max(1.0, duration - intro - outro)
    weights = [max(4, len(ln["text"])) for ln in lines]
    total, t, out = sum(weights), intro, []
    for ln, w in zip(lines, weights):
        d = span * w / total
        out.append({**ln, "start": round(t, 2), "end": round(t + d * 0.92, 2)})
        t += d
    return out


def check_timing(lines: list[dict], answer: dict, duration: float) -> list[dict] | None:
    """Turn Gemini's answer into ordered, gap-repaired timings, or None if unusable."""
    got = {}
    for e in (answer or {}).get("lines", []):
        try:
            i, a, b = int(e["i"]), float(e["start"]), float(e["end"])
        except (KeyError, TypeError, ValueError):
            continue
        if 0 <= a < b <= duration + 1.0 and b - a <= 20:
            got[i] = (a, min(b, duration))
    # keep the longest in-order run: a line may not start before the one above it
    last, ordered = -1.0, {}
    for ln in lines:
        if ln["i"] in got and got[ln["i"]][0] >= last - 0.25:
            ordered[ln["i"]] = got[ln["i"]]
            last = got[ln["i"]][0]
    if len(ordered) < max(2, int(len(lines) * 0.6)):
        return None
    # fill the missing lines between known neighbours, in proportion to their length
    out = [{**ln, "start": ordered[ln["i"]][0], "end": ordered[ln["i"]][1]} if ln["i"] in ordered
           else dict(ln) for ln in lines]
    k = 0
    while k < len(out):
        if "start" in out[k]:
            k += 1
            continue
        j = k
        while j < len(out) and "start" not in out[j]:
            j += 1
        lo = out[k - 1]["end"] if k > 0 else min(3.0, (out[j]["start"] if j < len(out) else duration) / 2)
        hi = out[j]["start"] if j < len(out) else duration - 1.0
        hi = max(hi, lo + 0.5 * (j - k))
        w = [max(4, len(out[m]["text"])) for m in range(k, j)]
        t = lo
        for m, wt in zip(range(k, j), w):
            d = (hi - lo) * wt / sum(w)
            out[m]["start"], out[m]["end"] = round(t, 2), round(t + d * 0.92, 2)
            t += d
        k = j
    return out


def align(song: Path, lines: list[dict], duration: float, work: Path) -> tuple[list[dict], str]:
    """(timed lines, 'audio' | 'estimate')."""
    from pipeline import gemini
    work.mkdir(parents=True, exist_ok=True)
    small = work / "song_for_timing.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-nostdin", "-i", str(song), "-ac", "1",
                    "-b:a", "64k", str(small)], capture_output=True)
    if not small.exists():
        small = song
    listing = "\n".join(f"{ln['i']}. {ln['text']}" for ln in lines)
    try:
        raw = gemini.json_reply(ALIGN_SYSTEM, ALIGN_PROMPT.format(lines=listing),
                                [gemini.audio_part(small)], "Lyric timing")
        timed = check_timing(lines, json.loads(_strip(raw)), duration)
    except (ValueError, gemini.GeminiError) as e:
        print(f"   [WARN] lyric timing from audio failed ({e}); estimating")
        timed = None
    if timed is None:
        print("   [WARN] lyric timing could not be read from the audio; estimating it")
        return _estimate(lines, duration), "estimate"
    return timed, "audio"


def beat_times(song: Path) -> list[float]:
    try:
        import librosa
        y, sr = librosa.load(str(song), sr=22050, mono=True)
        _, frames = librosa.beat.beat_track(y=y, sr=sr)
        return [round(float(t), 3) for t in librosa.frames_to_time(frames, sr=sr)]
    except Exception as e:                      # no beats: cut on the sung times
        print(f"   [WARN] beat tracking failed ({e}); cutting on the sung times")
        return []


def snap(timed: list[dict], beats: list[float], window: float = SNAP_WINDOW) -> list[dict]:
    """Each line gets a 'cut': its start moved to the nearest beat within `window`
    seconds (never out of order). Cutting on the beat is what makes edits feel musical."""
    out, last = [], -1.0
    for ln in timed:
        cut = ln["start"]
        if beats:
            b = min(beats, key=lambda t: abs(t - cut))
            if abs(b - cut) <= window:
                cut = b
        cut = max(cut, last + 0.3) if last >= 0 else cut
        out.append({**ln, "cut": round(cut, 3)})
        last = cut
    return out


def _strip(raw: str) -> str:
    return re.sub(r"\s*```$", "", re.sub(r"^```(?:json)?\s*", "", raw.strip()))


# ── 3. shots ────────────────────────────────────────────────────────────────

SHOT_SYSTEM = (f"You are the director and editor of a 3D animated children's music video. "
               f"Characters: {CHARS}. {AMMAMMA} appears ONLY in lines about the grandmother "
               f"(Ammamma, అమ్మమ్మ). Style: {STYLE_SUFFIX}. Answer with JSON only, in English.")
SHOT_PROMPT = """Song topic: {topic}
For each lyric line below write ONE short animated shot that shows exactly what the words say,
so a 3-year-old sees the meaning at once: if the line says clap, they clap; if it names a colour,
a number or an object, show it big, clear and centred. Toto and Mimi are in every shot, moving
and acting the words out with big happy expressions.
Edit like a professional: never the same shot size twice in a row (alternate close-up, medium,
wide); close-ups for actions and feelings, wide shots for places; keep one bright, simple,
uncluttered setting per verse for continuity; no text or letters anywhere in the picture.
Show exactly one Toto and one Mimi with the reference-sheet designs. Show each named prop
exactly once; do not duplicate characters or objects. The action must depict the lyric literally,
with no unrelated props or background activity.

{lines}

Return {{"shots": [{{"line": 1, "meaning": "what the line means, in English",
"action": "what happens, in one sentence", "setting": "where",
"camera": "close-up | medium | wide, and one camera move"}}, ...]}}
with one entry per numbered line."""


def plan_shots(topic: str, lines: list[dict], scenes: list[dict]) -> dict:
    """{key: {id, prompt, lines:[i..]}} - one shot per distinct line text."""
    from pipeline import gemini
    uniq, order = {}, []
    for ln in lines:
        k = _key(ln["text"])
        if k not in uniq:
            uniq[k] = {"id": len(order) + 1, "lines": [], "first": ln}
            order.append(k)
        uniq[k]["lines"].append(ln["i"])
    listing = "\n".join(f"{uniq[k]['first']['i']}. ({uniq[k]['first']['section']}) "
                        f"{uniq[k]['first']['text']}" for k in order)
    by_line = {}
    try:
        raw = gemini.json_reply(SHOT_SYSTEM, SHOT_PROMPT.format(topic=topic, lines=listing),
                                what="Shot plan")
        for e in json.loads(_strip(raw)).get("shots", []):
            if str(e.get("action", "")).strip():
                by_line[int(e["line"])] = e
    except (ValueError, KeyError, TypeError, gemini.GeminiError) as e:
        print(f"   [WARN] shot plan failed ({e}); using the scene plan")
    shots = {}
    for n, k in enumerate(order):
        first = uniq[k]["first"]
        e = by_line.get(first["i"])
        if e:
            action = f"{str(e['action']).rstrip('.')}. Setting: {e.get('setting', 'bright playful place')}"
            camera = e.get("camera", "medium shot, gentle push in")
        else:   # fall back to the scene whose lyric mentions this line, else by position
            sc = next((s for s in scenes if first["text"][:12] in str(s.get("lyric", ""))),
                      scenes[min(len(scenes) - 1, n * len(scenes) // max(1, len(order)))])
            action, camera = sc["prompt"], sc.get("motion", "medium shot, gentle push in")
        shots[k] = {"id": uniq[k]["id"], "lines": uniq[k]["lines"], "section": first["section"],
                    "action": action, "camera": camera, "meaning": (e or {}).get("meaning", "")}
    return shots


def fit_budget(shots: dict, need: dict, cap: int = VEO_MAX_SECONDS,
               max_shots: int = VEO_MAX_SHOTS) -> dict:
    """Merge neighbouring shots (one shot covers both lines) until the Veo seconds
    fit the cap AND there are at most `max_shots` shots, so a video fits in one
    day of Google's Veo limit. Verse lines merge before chorus lines, and a merged
    shot stays within one clip (8 s, played down to 80 % speed) while possible.
    `need` = {shot id: seconds}. Returns the new shots."""
    longest = 8 / MIN_SPEED + 0.01

    def total():
        return 8 + sum(_veo_len(need.get(s["id"], 4)) for s in shots.values())

    def verse(k):
        return "chorus" not in shots[k]["section"]

    def fits(a, b):
        return need.get(shots[a]["id"], 4) + need.get(shots[b]["id"], 4) <= longest

    keys = sorted(shots, key=lambda k: shots[k]["id"])
    while total() > cap or len(keys) > max_shots:
        pairs = list(zip(keys, keys[1:]))
        pair = (next(((a, b) for a, b in pairs if verse(a) and verse(b) and fits(a, b)
                      and shots[a]["section"] == shots[b]["section"]), None)
                or next(((a, b) for a, b in pairs if verse(a) and verse(b) and fits(a, b)), None)
                or next(((a, b) for a, b in pairs if fits(a, b)), None)
                or next(((a, b) for a, b in pairs if verse(a) and shots[a]["section"] == shots[b]["section"]),
                        None)
                or (pairs[0] if pairs else None))
        if pair is None:
            break
        a, b = pair
        shots[a]["lines"] += shots[b]["lines"]
        shots[a]["action"] = f"{shots[a]['action']} Then: {shots[b]['action']}"
        need[shots[a]["id"]] = max(need.get(shots[a]["id"], 4), 0) + need.get(shots[b]["id"], 4)
        del shots[b]
        keys.remove(b)
    return shots


def _veo_len(seconds: float) -> int:
    return next((n for n in VEO_LENGTHS if n >= seconds - 0.05), VEO_LENGTHS[-1])


# ── 5. timeline ─────────────────────────────────────────────────────────────

def timeline(timed: list[dict], shots: dict, duration: float) -> list[dict]:
    """Contiguous slots [{start, end, duration, scene_id, speed, line}] covering the song."""
    shot_of = {i: s["id"] for s in shots.values() for i in s["lines"]}
    marks = []                         # (start, shot id, first line or None, last line or None)
    first = timed[0].get("cut", timed[0]["start"]) if timed else duration
    if first >= 1.0:
        marks.append((0.0, SPIKE_ID, None, None))
    for n, ln in enumerate(timed):
        start = 0.0 if (n == 0 and first < 1.0) else ln.get("cut", ln["start"])
        sid = shot_of.get(ln["i"], SPIKE_ID)
        prev = marks[-1] if marks else None
        # a shot that covers this line and the one before it plays on, without restarting
        if prev and prev[1] == sid and prev[3] == ln["i"] - 1 and sid != SPIKE_ID:
            marks[-1] = (prev[0], sid, prev[2], ln["i"])
        else:
            marks.append((start, sid, ln["i"], ln["i"]))
        nxt = timed[n + 1].get("cut", timed[n + 1]["start"]) if n + 1 < len(timed) else duration
        if nxt - ln["end"] >= 4.0:                      # instrumental break: yellow close-up
            marks.append((ln["end"] + 0.5, SPIKE_ID, None, None))
    slots = []
    for n, (a, sid, line, _last) in enumerate(marks):
        b = marks[n + 1][0] if n + 1 < len(marks) else duration
        if b - a < 0.2:
            continue
        slots.append({"slot": len(slots) + 1, "start": round(a, 2), "end": round(b, 2),
                      "duration": round(b - a, 2), "scene_id": sid, "line": line})
    return slots


def shot_needs(slots: list[dict]) -> dict:
    """Longest stretch each shot must cover (decides 4, 6 or 8 s)."""
    need = {}
    for s in slots:
        need[s["scene_id"]] = max(need.get(s["scene_id"], 0), min(s["duration"], 8 / MIN_SPEED))
    return need


def set_speeds(slots: list[dict], lengths: dict) -> list[dict]:
    """Play at normal speed; slow a little if the line is slightly longer than the clip.
    A shot used again (a repeated chorus line, the close-up) starts at a different
    point of its clip each time, so a repeat never looks like a copy."""
    uses = {}
    for s in slots:
        clip = lengths.get(s["scene_id"], 8)
        s["speed"] = 1.0 if s["duration"] <= clip else round(max(MIN_SPEED, clip / s["duration"]), 3)
        k = uses.get(s["scene_id"], 0)
        uses[s["scene_id"]] = k + 1
        spare = clip - s["duration"] * s["speed"]       # seconds of the clip this slot leaves unused
        s["offset"] = round((k * 1.7) % spare, 2) if k and spare >= 0.8 else 0.0
    return slots


# ── 4. frames and animation ─────────────────────────────────────────────────

def _frame_prompt(action: str, camera: str, fix: str = "") -> str:
    who = cast(action)
    return ("Draw the FIRST FRAME of a shot from a 3D animated children's music video. Keep Toto and "
            "Mimi exactly as in the reference image(s): same faces, colours, outfits and proportions.\n"
            f"Characters: {who}.\nShot: {action}.\nCamera: {camera}.\n"
            f"Style: {STYLE_SUFFIX}. 16:9, no text or letters anywhere. Exactly one Toto and one "
            f"Mimi; show each described object once, with no duplicate props.\nAvoid: {IMAGE_NEGATIVE}."
            + (f"\nThe previous attempt had these problems, fix them: {fix}" if fix else ""))


def _motion_prompt(action: str, camera: str) -> str:
    return (f"{cast(action)}. {action}. Camera: {camera}. {STYLE_SUFFIX}. Smooth, lively character "
            "animation: they move, dance and act out the words with big expressive faces, mouths "
            "moving as if singing along to an upbeat children's song. Keep their designs "
            "identical to the first frame. Exactly one Toto and one Mimi; each prop appears once "
            "and stays consistent. No text, subtitles, new characters, duplicate props, morphing, "
            "or objects appearing or disappearing.")


FRAME_SYSTEM = ("You check frames of a 3D children's cartoon against the official character sheet. "
                "Be strict. Answer with JSON only.")
FRAME_PROMPT = """The FIRST image is the official character sheet: Toto ({toto}) and Mimi ({mimi}).
The SECOND image is a new frame for this shot: {action}
Score the new frame 0-10. 10 = Toto and Mimi look exactly like the sheet (faces, colours, outfits,
proportions), the shot shows what is described, nothing creepy, no text or letters, no extra or
missing limbs, no unexplained extra characters, no duplicated characters or props{granny}.
Return JSON {{"score": 0-10, "problems": ["short, specific problems"]}}"""


def check_frame(frame: Path, ref: Path, action: str) -> tuple[float | None, list[str]]:
    """Gemini compares a first frame with the character sheet (free key when set)."""
    from pipeline import gemini
    if not Path(ref).exists():
        return None, ["no character sheet to compare with"]
    granny = (f"; Ammamma must have SILVER-WHITE hair" if _GRANNY.search(action) else "")
    try:
        raw = gemini.json_reply(FRAME_SYSTEM, FRAME_PROMPT.format(toto=TOTO, mimi=MIMI, action=action,
                                                                  granny=granny),
                                [gemini.image_part(Path(ref)), gemini.image_part(frame)], "Frame check")
        data = json.loads(_strip(raw))
        score = float(data["score"])
    except Exception as e:                      # a failed check never blocks the render
        return None, [f"frame check could not run: {e}"[:160]]
    probs = data.get("problems") if isinstance(data.get("problems"), list) else []
    return max(0.0, min(10.0, score)), [str(x)[:160] for x in probs][:4]


def _paths(sid: int, out_dir: Path) -> tuple[Path, Path, Path]:
    if sid == SPIKE_ID:
        return SIGNATURE_FRAME, SIGNATURE_CLIP, BRAND / "signature_still.mp4"
    return (out_dir / f"shot_{sid:02d}.jpg", out_dir / f"shot_{sid:02d}.mp4",
            out_dir / f"shot_{sid:02d}_still.mp4")


def estimate(shot_list: list[dict], lengths: dict, out_dir: Path) -> float:
    """Dollars still to spend on these shots (finished frames and clips are free)."""
    usd = 0.0
    for shot in shot_list:
        frame, clip, still = _paths(shot["id"], out_dir)
        if not frame.exists():
            usd += IMAGE_PRICE * 1.3                # 1 in 3 frames may be redrawn
        if not clip.exists() and not still.exists():
            usd += lengths[shot["id"]] * VEO_PRICE_PER_SEC
    return round(usd, 2)


def make_shots(shot_list: list[dict], lengths: dict, out_dir: Path,
               on_shot=None) -> tuple[dict, dict, dict]:
    """({shot id: clip}, {shot id: frame}, report). Cached per shot; a frame that does not
    match the character sheet is redrawn once; a shot Veo refuses becomes a still."""
    from pipeline import gemini, kenburns
    out_dir.mkdir(parents=True, exist_ok=True)
    BRAND.mkdir(parents=True, exist_ok=True)
    ref = Path(CHARACTER_REF)
    if not ref.exists():
        raise FileNotFoundError(
            f"Character reference not found at {ref}. Add the Toto+Mimi "
            "character sheet before generating animated shots."
        )
    qc_file = out_dir / "frame_qc.json"
    try:
        frame_qc = json.loads(qc_file.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        frame_qc = {}
    clips, frames, anchor = {}, {}, None
    report = {"animated": 0, "still": 0, "images": 0, "veo_seconds": 0, "refused": [],
              "frames_redrawn": 0, "frames_off": [], "signature_reused": False}
    for n, shot in enumerate(shot_list, 1):
        sid = shot["id"]
        secs = 8 if sid == SPIKE_ID else lengths[sid]
        frame, clip, still = _paths(sid, out_dir)
        if sid == SPIKE_ID and SIGNATURE_CLIP.exists():
            report["signature_reused"] = True
        if not frame.exists():
            refs = [ref] + ([anchor] if anchor else [])
            gemini.image(_frame_prompt(shot["action"], shot["camera"]), refs, frame)
            report["images"] += 1
            score, probs = check_frame(frame, ref, shot["action"])
            if score is not None and score < FRAME_MIN_SCORE:
                retry = frame.with_name(frame.stem + "_redo.jpg")
                gemini.image(_frame_prompt(shot["action"], shot["camera"], "; ".join(probs)), refs, retry)
                report["images"] += 1
                report["frames_redrawn"] += 1
                score2, probs2 = check_frame(retry, ref, shot["action"])
                if score2 is None or score2 >= score:
                    retry.replace(frame)
                    score, probs = score2, probs2
                else:
                    retry.unlink(missing_ok=True)
            frame_qc[str(sid)] = {"score": score, "problems": probs}
            qc_file.write_text(json.dumps(frame_qc, indent=2, ensure_ascii=False), encoding="utf-8")
        q = frame_qc.get(str(sid)) or {}
        if q.get("score") is not None and q["score"] < FRAME_MIN_SCORE:
            report["frames_off"].append(sid)
        anchor = anchor or (frame if sid != SPIKE_ID else None)
        frames[sid] = frame
        if clip.exists():
            report["animated"] += 1
        elif still.exists():
            report["still"] += 1
            clip = still
        else:
            try:
                gemini.animate(frame, _motion_prompt(shot["action"], shot["camera"]), secs, clip,
                               negative=f"{VIDEO_NEGATIVE}, text, subtitles, watermark")
                report["animated"] += 1
                report["veo_seconds"] += secs
            except gemini.VeoFiltered as e:
                print(f"   [WARN] shot {sid}: {e}; using camera moves on its frame instead")
                kenburns.make_clip(frame, still, kenburns.pick_move("", n), seconds=secs)
                report["still"] += 1
                report["refused"].append(sid)
                clip = still
        clips[sid] = clip
        if on_shot:
            on_shot(n, len(shot_list))
    report["frame_scores"] = {k: v.get("score") for k, v in frame_qc.items()}
    return clips, frames, report


# ── one call from the runner ────────────────────────────────────────────────

def build(p: dict, song: Path, duration: float, job: Path, progress,
          save=None, guard=None) -> tuple[list, dict, dict, dict]:
    """Returns (slots, clips, frames, report). Stores lines/timing/shots in p (job.json)
    and calls save() before any paid animation, so a retry reuses the same plan.
    guard(usd) raises if spending that much more would pass the monthly budget."""
    if p.get("veo_version") != 2:
        p.pop("veo", None)
        p.pop("veo_report", None)
        p["veo_version"] = 2
    if not p.get("veo"):
        progress(12, "Reading when each lyric line is sung")
        lines = lyric_lines(p["lyrics"])
        if not lines:
            raise RuntimeError("The plan has no lyric lines to animate")
        timed, source = align(song, lines, duration, job / "work")
        timed = snap(timed, beat_times(song))
        progress(16, f"Planning {len({_key(ln['text']) for ln in lines})} animated shots")
        shots = plan_shots(p.get("title", ""), timed, p.get("scenes") or [{"prompt": "", "motion": ""}])
        slots = timeline(timed, shots, duration)
        shots = fit_budget(shots, shot_needs(slots))
        slots = timeline(timed, shots, duration)
        need = shot_needs(slots)
        shot_list = [{"id": SPIKE_ID, "action": SPIKE_ACTION, "camera": "close-up, slight push in",
                      "lines": []}] + sorted(shots.values(), key=lambda s: s["id"])
        lengths = {s["id"]: _veo_len(need.get(s["id"], 4)) if s["id"] != SPIKE_ID else 8
                   for s in shot_list}
        p["veo"] = {"timing": source, "lines": timed, "shots": shot_list,
                    "lengths": {str(k): v for k, v in lengths.items()}, "slots": slots}
        if save:
            save()
    v = p["veo"]
    lengths = {int(k): n for k, n in v["lengths"].items()}
    todo = estimate(v["shots"], lengths, job / "shots")
    if guard:
        guard(todo)
    progress(20, f"Animating {len(v['shots'])} shots (about ${todo:.2f} still to spend)")
    clips, frames, report = make_shots(v["shots"], lengths, job / "shots",
                                       on_shot=lambda d, t: progress(20 + 55 * d // t,
                                                                     f"Animated shot {d}/{t}"))
    slots = set_speeds([dict(s) for s in v["slots"]], lengths)
    report["timing"] = v["timing"]
    report["shots"] = len(v["shots"])
    return slots, clips, frames, report
