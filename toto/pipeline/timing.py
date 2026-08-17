"""
pipeline/timing.py
──────────────────
Step 3: Analyse the finished WAV song and build an exact slot plan.

This is THE CORE FIX (identical logic to the top-level timing.py but
living inside the package so main.py can import it consistently).
"""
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


def print_map(analysis: dict, slots: list):
    print(f"\nSONG: {analysis['duration']:.1f}s @ {analysis['tempo']} BPM")
    print(f"{'#':>3} {'start':>7} {'end':>7} {'dur':>6} {'scene':>6} {'speed':>6}")
    for s in slots:
        print(f"{s['slot']:>3} {s['start']:>7.2f} {s['end']:>7.2f} "
              f"{s['duration']:>6.2f} {s['scene_id']:>6} {s['speed']:>6}")
