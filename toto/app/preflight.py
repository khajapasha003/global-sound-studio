"""
app/preflight.py
────────────────
A LIVE check of configured outside services. In strict free mode, paid image,
video, and song checks are skipped; free text checks run only with a free-tier key.

  /check in Telegram        results come back to Telegram
  bash deploy/lightsail/live_check.sh   same, printed in the terminal

  1 text          Gemini text model answers JSON          (free key when set)
  2 audio         Gemini listens to a short sound         (how songs are timed and checked)
  3 image         one first frame of Toto and Mimi
  4 frame check   Gemini compares it with the character sheet
  5 Veo           a 4 s 720p shot from that frame
  6 YouTube       the channel the upload token belongs to (free)
  7 song (--song) a short Lyria song
"""
from __future__ import annotations

import datetime as dt
import json
import subprocess
import sys
import time
import traceback
from pathlib import Path

import config
from app import db, notify

WORK = config.OUTPUT / "_preflight"


def _json(raw: str) -> dict:
    from pipeline.songqc import _json as parse
    return parse(raw)
RUNNING_KEY = "preflight_running"


def _tone(path: Path, seconds: int = 5):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-nostdin", "-f", "lavfi", "-i",
                    f"sine=frequency=523:duration={seconds}", "-ac", "1", "-b:a", "64k", str(path)],
                   check=True)


def run(song: bool = False, say=print) -> dict:
    from app import spend
    from pipeline import gemini, shots, upload
    WORK.mkdir(parents=True, exist_ok=True)
    gemini.on_spend = lambda kind, units, usd, note="": spend.record(kind, units, usd, None,
                                                                     f"live check {note}")
    results = []

    def step(name, fn):
        t0 = time.time()
        try:
            status, detail = fn()
        except gemini.DailyLimit as e:          # not a fault: Google's per-day limit
            status, detail = "WAIT", str(e)[:400]
            from app import autopilot           # no new render today: it would stop at this step
            autopilot.wait_for_quota(None, e.resume_at or gemini.next_reset())
        except Exception as e:
            status, detail = "FAIL", f"{type(e).__name__}: {e}"[:400]
            traceback.print_exc()
        results.append({"name": name, "status": status, "detail": detail,
                        "secs": round(time.time() - t0, 1)})
        say(f"{ {'PASS': '✅', 'WARN': '⚠️', 'WAIT': '⏳', 'FAIL': '❌', 'SKIP': '⏭️'}[status]} {name}: {detail}")
        return status

    before = spend.month_total()
    ok, why = spend.can_continue(0.5, credits=False) if not config.FREE_ONLY else (True, "")
    if not ok:
        say(f"⛔ {why}")
        return {"overall": "FAIL", "results": [{"name": "budget", "status": "FAIL", "detail": why}]}

    def text():
        if config.FREE_ONLY and gemini.free_client() is None:
            return "SKIP", "no free-tier text key; offline templates are used"
        raw = gemini.json_reply("Answer with JSON only.", 'Reply with {"ok": true, "word": "Toto"}',
                                what="Live check text")
        data = _json(raw)
        key = "free key" if gemini.free_client() is not None else "paid key"
        return ("PASS", f"{config.GEMINI_TEXT_MODEL} answered ({key})") if data.get("ok") else \
               ("FAIL", f"unexpected answer {raw[:120]!r}")

    def audio():
        if config.FREE_ONLY and gemini.free_client() is None:
            return "SKIP", "no free-tier text key; lyric timing and song checks will be estimated"
        tone = WORK / "tone.mp3"
        _tone(tone)
        raw = gemini.json_reply("Answer with JSON only.",
                                'How many seconds long is this sound, roughly? {"seconds": 0}',
                                [gemini.audio_part(tone)], "Live check audio")
        secs = float(_json(raw).get("seconds") or 0)
        return ("PASS", f"heard the sound ({secs:g}s, really 5s)") if secs > 0 else \
               ("WARN", f"answered but could not time the sound: {raw[:120]!r}")

    frame = WORK / "frame.jpg"
    action = "Toto and Mimi wave hello and bounce happily in a sunny garden full of flowers"

    def image():
        if config.FREE_ONLY:
            return "SKIP", "paid image generation is disabled in strict free mode"
        frame.unlink(missing_ok=True)
        gemini.image(shots._frame_prompt(action, "medium shot"), [Path(config.CHARACTER_REF)], frame)
        return "PASS", f"{config.GEMINI_IMAGE_MODEL} drew a 16:9 frame ({frame.stat().st_size // 1024} KB)"

    def frame_check():
        if config.FREE_ONLY:
            return "SKIP", "requires paid image generation, disabled in strict free mode"
        if not frame.exists():
            return "FAIL", "no frame to check (image step failed)"
        score, probs = shots.check_frame(frame, Path(config.CHARACTER_REF), action)
        if score is None:
            return "FAIL", "; ".join(probs) or "no score"
        status = "PASS" if score >= config.FRAME_MIN_SCORE else "WARN"
        return status, f"on-model {score:g}/10" + (f" — {'; '.join(probs)}" if probs else "")

    def veo():
        if config.FREE_ONLY:
            return "SKIP", "Veo is paid; strict free mode uses Ken Burns camera movement"
        from app import autopilot
        wait = autopilot.quota_wait()
        if wait:
            until = dt.datetime.fromisoformat(wait["until"])
            if until > dt.datetime.now(dt.timezone.utc):
                return "WAIT", (f"not tried: Google's daily limit is used up until {gemini.ist_text(until)} "
                                "(a try now would only fail). Renders continue by themselves then.")
        if not frame.exists():
            return "FAIL", "no frame to animate (image step failed)"
        clip = WORK / "veo.mp4"
        clip.unlink(missing_ok=True)
        try:
            gemini.animate(frame, shots._motion_prompt(action, "medium shot, gentle push in"), 4, clip,
                           negative=config.VIDEO_NEGATIVE)
        except gemini.VeoFiltered as e:
            note = f"Veo refused the Toto + Mimi shot ({e})."
            # the same shot with only Toto (no child character) tells why
            toto = f"Toto ({config.TOTO})"
            solo = f"{toto} waves hello and bounces happily in a sunny garden full of flowers"
            solo_frame = WORK / "frame_toto.jpg"
            gemini.image(f"Draw the FIRST FRAME of a shot from a 3D animated children's music video. "
                         f"Only one character: {solo}. Keep Toto exactly as in the reference image. "
                         f"Style: {config.STYLE_SUFFIX}. 16:9, no text.",
                         [Path(config.CHARACTER_REF)], solo_frame)
            try:
                gemini.animate(solo_frame, f"{solo}. {config.STYLE_SUFFIX}. Smooth, lively character "
                               "animation, big happy expression. No text.", 4, WORK / "veo_toto.mp4",
                               negative=config.VIDEO_NEGATIVE)
                return "WARN", (note + " A Toto-only shot WAS animated, so shots with Mimi may become "
                                "still pictures. Send this report to Claude.")
            except gemini.VeoFiltered as e2:
                return "FAIL", note + f" A Toto-only shot was refused too ({e2})."
        from pipeline import assemble
        info = assemble.probe(clip)
        if not info:
            return "FAIL", "Veo returned a file that cannot be played"
        return "PASS", (f"{config.VEO_MODEL} animated a {info['duration']:.0f}s "
                        f"{info['width']}x{info['height']} shot with Toto and Mimi")

    def youtube():
        yt = upload._youtube_client(config.DEFAULT_LANG)
        items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
        if not items:
            return "FAIL", "the token has no YouTube channel"
        return "PASS", f"upload token works for channel '{items[0]['snippet']['title']}'"

    def lyria():
        if config.FREE_ONLY:
            return "SKIP", "Lyria is paid; upload a song to continue"
        dest = WORK / "song.mp3"
        dest.unlink(missing_ok=True)
        gemini.song("A 20-second cheerful children's jingle, two bright child voices sing in clear "
                    "Telugu: 'Toto Mimi, randi randi, aadukundam!'", dest)
        return "PASS", f"{config.LYRIA_MODEL} made a song ({dest.stat().st_size // 1024} KB)"

    def meta():
        from app import social
        res = social.check()
        bad = [f"{n}: {d}" for n, st, d in res if st == "FAIL"]
        good = [f"{n} {d}" for n, st, d in res if st == "PASS"]
        if bad:
            return "FAIL", "; ".join(bad)
        skipped = [n for n, st, _ in res if st == "SKIP"]
        return "PASS", "; ".join(good) + (f"; {', '.join(skipped)} not connected yet" if skipped else "")

    say("🔎 Live check with the real keys…")
    step("Gemini text", text)
    step("Gemini listening (song timing and checks)", audio)
    step("First frame (image)", image)
    step("Character check", frame_check)
    step("Veo animation", veo)
    step("YouTube upload token", youtube)
    from app import social
    if any(social.ready(pf, config.DEFAULT_LANG) for pf in social.PLATFORMS):
        step("Instagram + Facebook Reels", meta)       # only once connected (setup_meta.sh)
    if song:
        step("Lyria song", lyria)
    if any("(402)" in r["detail"] or "prepayment credits" in r["detail"].lower() for r in results):
        spend.mark_depleted("live check")
        say(f"🛑 Cause: Gemini prepaid credits are used up. {spend.TOP_UP}. Then /check again.")
    elif any(r["name"] == "First frame (image)" and r["status"] == "PASS" for r in results) \
            and spend.clear_depleted():
        say("💳 Google accepts paid calls again (credits topped up). New videos can start. "
            "Send /credits <balance AI Studio shows> so I warn you before they run out.")
    statuses = {r["status"] for r in results}
    overall = next((s for s in ("FAIL", "WAIT", "WARN") if s in statuses), "PASS")
    if overall == "PASS" and "SKIP" in statuses:
        overall = "WARN"
    cost = spend.month_total() - before
    verdict = {"PASS": "✅ Everything works with the real keys. Videos can be made.",
               "WARN": "⚠️ Works, with the warnings above.",
               "WAIT": "⏳ Keys and billing work; Google's daily limit is used up for today (⏳ line). "
                       "Nothing to fix: renders wait and continue by themselves after the reset.",
               "FAIL": "❌ Not ready: fix the ❌ lines above (send this report to Claude)."}[overall]
    say(f"{verdict}\n💰 This check cost about ${cost:.2f}.")
    db.set_config("preflight_last", json.dumps({"overall": overall, "results": results,
                                                "ts": db.now()}, ensure_ascii=False))
    return {"overall": overall, "results": results, "cost_usd": round(cost, 2)}


def start_background(song: bool = False) -> bool:
    """For /check: run in a separate process so the Telegram bot keeps answering."""
    from app.jobs import _age_minutes
    started = db.get_config(RUNNING_KEY, "")
    if started and _age_minutes(started) < 10:
        return False
    db.set_config(RUNNING_KEY, db.now())
    args = [sys.executable, "-u", "-m", "app.preflight", "--telegram"] + (["--song"] if song else [])
    WORK.mkdir(parents=True, exist_ok=True)
    with open(WORK / "check.log", "ab") as log:
        subprocess.Popen(args, cwd=str(config.ROOT), stdout=log, stderr=subprocess.STDOUT,
                         stdin=subprocess.DEVNULL, start_new_session=True)
    return True


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    tele = "--telegram" in sys.argv
    lines = []

    def say(text):
        print(text, flush=True)
        lines.append(text)

    try:
        result = run(song="--song" in sys.argv, say=say)
    finally:
        db.set_config(RUNNING_KEY, "")
        if tele:
            notify.telegram("\n".join(lines)[:4000])
    return 0 if result["overall"] != "FAIL" else 1  # WAIT is not a fault


if __name__ == "__main__":
    sys.exit(main())
