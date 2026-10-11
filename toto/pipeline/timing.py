"""
pipeline/timing.py
──────────────────
Step 3: Analyse the finished WAV song and build an exact slot plan.

This is THE CORE FIX (identical logic to the top-level timing.py but
living inside the package so main.py can import it consistently).
"""
import math
import re

import numpy as np
import librosa
from config import CLIP_SECONDS, MIN_SPEED, MAX_SPEED, HERO_REPEAT_MAX


def analyse(song_path: str) -> dict:
    """
    Load the WAV and extract:
      duration, tempo, energy[], boundaries[], peak_seconds[]
    """
    y, sr = librosa.load(song_path, sr=22050, mono=True)
    dur = float(librosa.get_duration(y=y, sr=sr))
    tempo = float(np.atleast_1d(librosa.beat.beat_track(y=y, sr=sr)[0])[0])

    hop = 512
    rms = librosa.feature.rms(y=y, hop_length=hop)[0]
    times = librosa.frames_to_time(np.arange(len(rms)), sr=sr, hop_length=hop)

    # energy per second bucket
    per_sec: dict = {}
    for t, v in zip(times, rms):
        per_sec.setdefault(int(t), []).append(v)
    energy = np.array([np.mean(per_sec[s]) for s in sorted(per_sec)])

    # section boundaries = local energy minima
    boundaries = [0]
    for i in range(2, len(energy) - 2):
        window = energy[i - 2:i + 3]
        if energy[i] == window.min() and i - boundaries[-1] >= 4:
            boundaries.append(i)
    boundaries.append(int(dur))

    return {
        "duration":     dur,
        "tempo":        round(tempo, 1),
        "energy":       energy.tolist(),
        "boundaries":   boundaries,
        "peak_seconds": [int(s) for s in np.argsort(energy)[-8:]],
    }


def build_slots(analysis: dict, scenes: list) -> list:
    """
    Map scenes onto song sections.
    Returns: [{slot, start, end, duration, scene_id, speed}]
    """
    bounds = analysis["boundaries"]
    peaks  = set(analysis["peak_seconds"])
    hero   = next((s for s in scenes if s["role"] == "chorus_hero"), scenes[0])
    others = [s for s in scenes if s["id"] != hero["id"]]

    sections = [(bounds[i], bounds[i + 1]) for i in range(len(bounds) - 1)]

    # split long sections so no clip needs stretching beyond limits
    max_len = CLIP_SECONDS / MIN_SPEED   # ~9.1 s
    split = []
    for a, b in sections:
        n = max(1, int(np.ceil((b - a) / max_len)))
        step = (b - a) / n
        for k in range(n):
            split.append((round(a + k * step, 2), round(a + (k + 1) * step, 2)))

    slots, hero_used, oi = [], 0, 0
    for i, (a, b) in enumerate(split):
        mid = int((a + b) / 2)
        is_chorus = mid in peaks or any(abs(mid - p) <= 1 for p in peaks)

        if is_chorus and hero_used < HERO_REPEAT_MAX:
            scene_id, hero_used = hero["id"], hero_used + 1
        elif oi < len(others):
            scene_id = others[oi]["id"]; oi += 1
        else:
            scene_id = hero["id"]   # ran out of unique scenes

        dur   = b - a
        speed = round(min(MAX_SPEED, max(MIN_SPEED, CLIP_SECONDS / dur)), 2)
        slots.append({
            "slot": i + 1, "start": a, "end": b,
            "duration": round(dur, 2),
            "scene_id": scene_id, "speed": speed,
        })
    return slots


def _lyric_tokens(text: str) -> list[str]:
    return re.findall(r"[^\W_]+", (text or "").casefold(), flags=re.UNICODE)


def build_lyric_slots(timed_lines: list[dict], scenes: list, duration: float) -> list[dict]:
    """Map audio-timed lyric lines to their scene lyrics and make contiguous slots."""
    if not timed_lines:
        raise ValueError("Cannot build lyric-timed slots without sung lines")
    if not scenes:
        raise ValueError("Cannot build lyric-timed slots without scenes")
    if duration <= 0:
        raise ValueError(f"Song duration must be positive, got {duration}")

    scene_lyrics = []
    for scene in scenes:
        text = str(scene.get("lyric") or "")
        scene_lyrics.append((_lyric_tokens(text), " ".join(_lyric_tokens(text))))

    assignments = []
    previous_index = 0
    for line_index, line in enumerate(timed_lines):
        tokens = _lyric_tokens(line.get("text", ""))
        normalized = " ".join(tokens)
        best_index, best_score = None, 0.0
        for index, (scene_tokens, scene_text) in enumerate(scene_lyrics):
            if not tokens or not scene_tokens:
                continue
            if normalized in scene_text or scene_text in normalized:
                score = 2.0 + min(len(tokens), len(scene_tokens)) / max(len(tokens), len(scene_tokens))
            else:
                score = len(set(tokens) & set(scene_tokens)) / max(1, len(set(tokens)))
            if score > best_score or (score == best_score and index == previous_index):
                best_index, best_score = index, score
        matched = best_index is not None and best_score >= 0.5
        if best_index is None or not matched:
            best_index = min(len(scenes) - 1, line_index * len(scenes) // len(timed_lines))
        previous_index = best_index
        assignments.append((line, scenes[best_index]["id"], matched))

    marks = [(0.0, assignments[0][1], None, False)]
    for line, scene_id, matched in assignments:
        start = max(0.0, min(float(line["start"]), duration))
        if start - marks[-1][0] < 0.15:
            marks[-1] = (marks[-1][0], scene_id, line["i"], matched)
        else:
            marks.append((start, scene_id, line["i"], matched))

    slots = []
    max_slot = CLIP_SECONDS / MIN_SPEED
    for index, (start, scene_id, line_id, lyric_match) in enumerate(marks):
        end = marks[index + 1][0] if index + 1 < len(marks) else duration
        end = min(duration, max(start, end))
        span = end - start
        if span < 0.2:
            continue
        pieces = max(1, math.ceil(span / max_slot))
        for piece in range(pieces):
            piece_start = start + span * piece / pieces
            piece_end = start + span * (piece + 1) / pieces
            piece_duration = piece_end - piece_start
            slots.append({
                "slot": len(slots) + 1,
                "start": round(piece_start, 2),
                "end": round(piece_end, 2),
                "duration": round(piece_duration, 2),
                "scene_id": scene_id,
                "speed": round(min(MAX_SPEED, max(MIN_SPEED, CLIP_SECONDS / piece_duration)), 2),
                "line": line_id if piece == 0 else None,
                "lyric_match": lyric_match if piece == 0 else None,
            })
    if not slots:
        raise RuntimeError("Lyric timing produced no usable scene slots")
    return slots


def print_map(analysis: dict, slots: list):
    print(f"\nSONG: {analysis['duration']:.1f}s @ {analysis['tempo']} BPM")
    print(f"{'#':>3} {'start':>7} {'end':>7} {'dur':>6} {'scene':>6} {'speed':>6}")
    for s in slots:
        print(f"{s['slot']:>3} {s['start']:>7.2f} {s['end']:>7.2f} "
              f"{s['duration']:>6.2f} {s['scene_id']:>6} {s['speed']:>6}")
