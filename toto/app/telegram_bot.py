"""
app/telegram_bot.py
───────────────────
Telegram is the operator's only control surface for daily production:

  * finished video  -> thumbnail + 480p preview + [Approve] [Redo visuals] [Reject]
  * song needed     -> lyrics + style; reply to that message with the MP3
  * uploaded/failed -> a short message (failures get a [Retry] button)
  * commands        -> /status /make /check /cost /budget /voice /songs /retry /pause /resume
                      /topic <text> /slots [new times] /help

Only messages and button presses from TELEGRAM_CHAT_ID are acted on; anything
from any other chat is ignored. Long polling runs inside the API process
(no public webhook needed).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

import requests

from app import db, notify

MAX_UPLOAD = 49 * 1024 * 1024        # bot API sendVideo limit is 50 MB
MAX_DOWNLOAD = 20 * 1024 * 1024      # bot API getFile limit is 20 MB


# ── low-level API (tests replace _api / _download) ──────────────────────────

def _api(method: str, files: dict | None = None, timeout: int = 60, **payload):
    token, _ = notify.telegram_config()
    url = f"https://api.telegram.org/bot{token}/{method}"
    if files:
        r = requests.post(url, data=payload, files=files, timeout=timeout)
    else:
        r = requests.post(url, json=payload, timeout=timeout)
    data = r.json()
    if not data.get("ok"):
        raise RuntimeError(f"Telegram {method}: {data.get('description', r.status_code)}")
    return data["result"]


def _download(file_path: str) -> bytes:
    token, _ = notify.telegram_config()
    r = requests.get(f"https://api.telegram.org/file/bot{token}/{file_path}", timeout=120)
    r.raise_for_status()
    return r.content


def configured() -> bool:
    return all(notify.telegram_config())


def _chat() -> str:
    return str(notify.telegram_config()[1])


def send(text: str, buttons: list | None = None) -> int | None:
    if not configured():
        return None
    payload = {"chat_id": _chat(), "text": text[:4000]}
    if buttons:
        payload["reply_markup"] = {"inline_keyboard": buttons}
    return _api("sendMessage", **payload)["message_id"]


# ── what the pipeline sends ─────────────────────────────────────────────────

def _review_buttons(video_id: int) -> list:
    return [[{"text": "✅ Approve", "callback_data": f"ap:{video_id}"}],
            [{"text": "🔁 Redo visuals", "callback_data": f"rd:{video_id}"},
             {"text": "❌ Reject", "callback_data": f"rj:{video_id}"}]]


def make_preview(final: Path) -> Path | None:
    """480p, small enough for a bot to send. None if ffmpeg is missing or it fails."""
    out = final.with_name("preview_480p.mp4")
    if out.exists():
        return out
    if not shutil.which("ffmpeg"):
        return None
    r = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(final),
                        "-vf", "scale=-2:480", "-c:v", "libx264", "-preset", "veryfast",
                        "-crf", "30", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
                        str(out)], capture_output=True)
    return out if r.returncode == 0 and out.exists() else None


def _veo_line(v: dict) -> str:
    """For animated (Veo) videos: how many shots moved, how the timing was found, the cost."""
    try:
        from pipeline import runner
        r = runner._load(runner.job_dir_for(v)).get("veo_report")
    except Exception:
        return ""
    if not r:
        return ""
    line = f"\n🎞 Animated shots {r.get('animated', 0)}/{r.get('shots', 0)}"
    if r.get("still"):
        line += f" ({r['still']} still: Veo refused them)"
    timing = "from the song audio" if r.get("timing") == "audio" else "ESTIMATED, check the sync"
    return line + f"\n⏱ Lyric timing {timing}\n💰 About ${r.get('cost_usd', 0):.2f}"


def _qc_text(v: dict) -> str:
    """Automatic quality check, song scores and what this video cost."""
    try:
        from pipeline import qc as qcmod, runner
        from app import spend
        q = runner._load(runner.job_dir_for(v)).get("qc")
        if not q:
            return ""
        cost = q.get("cost_usd") or spend.video_total(v["id"])
        return (qcmod.report_text(q) + f"\n💰 This video ${cost:.2f} ({spend.inr(cost)}); "
                f"month ${spend.month_total():.2f} of ${spend.budget():.0f}")
    except Exception as e:
        return f"(quality report unavailable: {e})"


def send_review(video_id: int):
    """Called by the job runner when a render finishes."""
    from config import OUTPUT, ALL_LANGUAGES
    if not configured():
        return
    v = db.get_video(video_id)
    title = v["title"] or v["topic"]
    lang_name = ALL_LANGUAGES.get(v.get("lang"), {}).get("name", v.get("lang", ""))
    caption = (f"🎬 Ready for review #{video_id}\n{title}\n"
               f"{lang_name} · {v['duration_sec']:.0f}s")
    caption += _veo_line(v)
    thumb = OUTPUT / v["thumb_path"] if v.get("thumb_path") else None
    final = OUTPUT / v["video_path"] if v.get("video_path") else None
    if thumb and thumb.exists():
        with thumb.open("rb") as f:
            _api("sendPhoto", files={"photo": f}, chat_id=_chat(), caption=caption)
    preview = make_preview(final) if final and final.exists() else None
    if preview and preview.stat().st_size <= MAX_UPLOAD:
        with preview.open("rb") as f:
            _api("sendVideo", files={"video": f}, timeout=300, chat_id=_chat(),
                 supports_streaming="true", caption="Preview (480p). YouTube gets full 1080p.")
    else:
        send("Preview too large for Telegram - watch it in the dashboard.")
    qc_line = _qc_text(v)
    if qc_line:
        send(qc_line)
    send(f"Approve #{video_id}? Approving schedules it for the next free slot.",
         _review_buttons(video_id))


def send_preview_video(video_id: int, custom_caption: str = "") -> bool:
    """Send the 480p preview video of a video to Telegram so the user can watch it immediately."""
    from config import OUTPUT, ALL_LANGUAGES
    if not configured():
        return False
    v = db.get_video(video_id)
    if not v:
        send(f"Video #{video_id} not found.")
        return False
    final = OUTPUT / v["video_path"] if v.get("video_path") else None
    if not final or not final.exists():
        send(f"Video file for #{video_id} is not ready yet.")
        return False
    preview = make_preview(final)
    lang_name = ALL_LANGUAGES.get(v.get("lang"), {}).get("name", v.get("lang", ""))
    caption = custom_caption or f"🎬 Video #{video_id}: {v.get('title') or v.get('topic')}\n{lang_name} ({v.get('duration_sec', 0):.0f}s)"
    if preview and preview.stat().st_size <= MAX_UPLOAD:
        with preview.open("rb") as f:
            _api("sendVideo", files={"video": f}, timeout=300, chat_id=_chat(),
                 supports_streaming="true", caption=caption[:1024])
        return True
    elif final.stat().st_size <= MAX_UPLOAD:
        with final.open("rb") as f:
            _api("sendVideo", files={"video": f}, timeout=300, chat_id=_chat(),
                 supports_streaming="true", caption=caption[:1024])
        return True
    else:
        send(f"Video #{video_id} is too large for Telegram ({final.stat().st_size // (1024*1024)} MB). Watch it in the dashboard.")
        return False


def ask_for_song(video_id: int):
    """Manual song mode: send lyrics + style, wait for an MP3 reply."""
    from pipeline import runner
    if not configured():
        return
    v = db.get_video(video_id)
    job = runner.job_dir_for(v)
    lyrics = (job / "lyrics.txt").read_text(encoding="utf-8") if (job / "lyrics.txt").exists() else ""
    style = (job / "suno_style.txt").read_text(encoding="utf-8") if (job / "suno_style.txt").exists() else ""
    send(f"🎵 Song needed for #{video_id}: {v['title'] or v['topic']}\n\nSTYLE:\n{style}")
    mid = send(f"LYRICS (paste into Suno → Custom):\n\n{lyrics}\n\n"
               f"➡️ Reply to THIS message with the MP3 from Suno (under 20 MB).")
    if mid:
        db.set_config(f"tg_song_msg_{mid}", str(video_id))


def send_upload_pack(video_id: int, r: dict):
    """No audited YouTube API project yet (YouTube would lock server uploads as
    Private): everything to upload in YouTube Studio comes here - each text as its
    own message to copy, every file, and when each one goes live."""
    from config import OUTPUT
    if not configured():
        return
    lines = [f"📤 #{video_id} approved. Please upload it yourself in YouTube Studio (studio.youtube.com) "
             "or the YouTube app: a video uploaded by the server would be locked Private until "
             "Google's YouTube API audit passes.",
             "",
             "MAIN VIDEO (the file and thumbnail are below):",
             "• Title, description, tags: the next 3 messages (long-press → Copy)",
             "• Thumbnail: the picture below",
             "• Audience: Yes, it's made for kids",
             "• Altered or synthetic content: Yes",
             f"• Visibility: Schedule → {_ist(r['when'])} IST",
             "",
             "SHORTS (the same description; Audience and Altered content as above):"]
    lines += [f"• Short {sh['idx']}: Schedule → {_ist(sh['at'])} IST" for sh in r["shorts"]]
    send("\n".join(lines))
    send(r["title"])
    send(r["description"][:4000])
    send(", ".join(r["tags"])[:4000])
    _send_file(OUTPUT, r["video"], f"#{video_id} main video → Schedule {_ist(r['when'])} IST")
    if r.get("thumb"):
        _send_file(OUTPUT, r["thumb"], "Thumbnail for the main video")
    for sh in r["shorts"]:
        _send_file(OUTPUT, sh["path"], f"Short {sh['idx']} → Schedule {_ist(sh['at'])} IST\n"
                                       f"Title: {sh['title']}")
    send("Nothing to send back. /status shows it as scheduled.")


def _send_file(root, rel: str, caption: str):
    """A file as a document (no Telegram re-compression); a link when it is over 49 MB."""
    from config import PUBLIC_URL
    path = root / rel
    try:
        if path.exists() and path.stat().st_size <= MAX_UPLOAD:
            with path.open("rb") as f:
                _api("sendDocument", files={"document": f}, timeout=600, chat_id=_chat(),
                     caption=caption[:1000])
            return
    except Exception as e:                     # the link below still gets it to the operator
        print(f"telegram file not sent: {e}")
    size = f"{path.stat().st_size / 1e6:.0f} MB" if path.exists() else "missing"
    send(f"{caption}\nDownload ({size}): {PUBLIC_URL}/api/media/{rel}\n(log in to the dashboard first)")


def notify_published(video_id: int, youtube_id: str):
    v = db.get_video(video_id)
    send(f"✅ Uploaded #{video_id}: {v['title']}\nhttps://youtu.be/{youtube_id}\n"
         f"Goes live {_ist(v['publish_at'])} IST.")


def notify_failed(video_id: int, kind: str, message: str):
    send(f"❌ {kind} failed for #{video_id}:\n{message[:600]}",
         [[{"text": "🔁 Retry", "callback_data": f"rt:{video_id}"}]])


def _ist(iso: str | None) -> str:
    import datetime as dt
    if not iso:
        return "-"
    t = dt.datetime.fromisoformat(iso).astimezone(dt.timezone(dt.timedelta(hours=5, minutes=30)))
    return t.strftime("%a %d %b %H:%M")


# ── what the operator sends ─────────────────────────────────────────────────

def handle_update(update: dict):
    """Act on one Telegram update. Ignores anything not from the operator's chat."""
    cb = update.get("callback_query")
    msg = update.get("message")
    chat_id = str((cb or {}).get("message", {}).get("chat", {}).get("id")
                  or (msg or {}).get("chat", {}).get("id") or "")
    if not chat_id or chat_id != _chat():
        if chat_id:
            db.log(f"Telegram: ignored update from chat {chat_id}", level="warn", stage="telegram")
        return
    if cb:
        _on_button(cb)
    elif msg:
        _on_message(msg)


def _answer(cb: dict, text: str):
    try:
        _api("answerCallbackQuery", callback_query_id=cb["id"], text=text[:190])
    except Exception:
        pass
    try:   # remove the buttons so a decision cannot be pressed twice
        _api("editMessageReplyMarkup", chat_id=_chat(),
             message_id=cb["message"]["message_id"], reply_markup={"inline_keyboard": []})
    except Exception:
        pass


def _on_button(cb: dict):
    from app import autopilot
    try:
        action, vid = cb.get("data", "").split(":")
        video_id = int(vid)
    except ValueError:
        return _answer(cb, "Unknown button")
    v = db.get_video(video_id)
    if v is None:
        return _answer(cb, "That video no longer exists")

    if action == "ap":
        if v["stage"] != "awaiting_approval":
            return _answer(cb, f"Already {v['stage']}")
        slot = autopilot.next_free_slot()
        db.update_video(video_id, publish_at=slot.isoformat())
        db.set_stage(video_id, "approved")
        db.audit("telegram", "video_approved", f"video {video_id}, slot {slot.isoformat()}")
        _answer(cb, "Approved")
        import config
        if config.YOUTUBE_API_AUDITED:
            send(f"👍 #{video_id} approved. Uploading now; it goes live {_ist(slot.isoformat())} IST.")
        else:
            send(f"👍 #{video_id} approved for {_ist(slot.isoformat())} IST. The files and texts to "
                 "upload in YouTube Studio (video + 3 Shorts) come here in a minute.")
    elif action == "rj":
        db.set_stage(video_id, "rejected", error="Rejected in Telegram")
        db.audit("telegram", "video_rejected", f"video {video_id}")
        _answer(cb, "Rejected")
        send(f"🗑 #{video_id} rejected. Autopilot will make a new song.")
    elif action == "rd":
        autopilot.redo_visuals(video_id)
        db.audit("telegram", "video_redo", f"video {video_id}")
        _answer(cb, "Redoing visuals")
        from app import spend
        send(f"🔁 #{video_id}: new pictures and animation with the same song "
             f"(about ${spend.typical_video():.2f} again).")
    elif action == "rt":
        from app import jobs
        with db.connect() as c:
            c.execute("UPDATE jobs SET status='cancelled', updated_at='1970-01-01T00:00:00+00:00' WHERE video_id=? AND status='failed'", (video_id,))
        autopilot.allow_retry(video_id)
        db.audit("telegram", "video_retry", f"video {video_id}")
        _answer(cb, "Retrying")
        send(f"🔁 #{video_id} will be retried on the next autopilot tick.")
    else:
        _answer(cb, "Unknown button")


HELP = ("Commands:\n/status - what is in production\n/make [idea] - start a new video now in current language\n/makeall [idea] - queue video in ALL languages (te, en, hi, ta, es, pt)\n/cap [n] - set daily videos limit (e.g. /cap 4)\n"
        "/check - test every service with the real keys (3 min, about $0.27)\n"
        "/cost - what Gemini cost this month\n/budget 60 - monthly budget in dollars\n"
        "/credits 50 | /credits off - prepaid balance, or 'off' to disable guard\n"
        "/video kenburns | /video veo - 100% Free Ken Burns camera moves vs paid Veo AI\n"
        "/voice - save the channel's voice (then send an old song)\n"
        "/songs auto | /songs suno - songs made automatically, or by you in Suno\n"
        "/slots - next publish slots\n"
        "/slots daily 20:00 - change the publish times (or: /slots Mon 18:00, Sat 20:00)\n"
        "/lang - current language rotation mode (or: /lang global_balanced, /lang mla_top4, /lang te)\n"
        "/autoapprove on|off - 100% autonomous mode (auto-publish without asking)\n"
        "/retry - try the last failed video again\n"
        "/pause - stop making new videos\n/resume - start again\n"
        "/topic <idea> - queue a song idea\n/help - this list")
VOICE_WAIT_MINUTES = 30


def _on_message(msg: dict):
    from app import autopilot
    text = (msg.get("text") or "").strip()
    audio = msg.get("audio") or msg.get("document") or msg.get("voice") or msg.get("video")
    if audio:
        if _wants_voice(msg):
            return _receive_voice(audio)
        if msg.get("video"):
            return send("For a song, send the MP3 as audio. To save the channel voice, send /voice first.")
        return _receive_song(msg, audio)
    cmd, _, arg = text.partition(" ")
    cmd = cmd.split("@")[0].lower()
    if cmd in ("/start", "/help"):
        send(HELP)
    elif cmd == "/status":
        send(autopilot.status_text())
    elif cmd == "/slots":
        if arg.strip():
            try:
                autopilot.set_setting("slots", arg.strip())
            except ValueError as e:
                return send(f"{e}\nExamples: /slots daily 20:00   or   /slots Mon 18:00, Sat 20:00")
            db.audit("telegram", "autopilot_changed", f"slots: {arg.strip()}")
            send(f"✅ Publish slots set: {autopilot.setting('slots')}")
        send("Next free slots (IST):\n" + "\n".join(_ist(s.isoformat()) for s in autopilot.free_slots(5)))
    elif cmd in ("/clear", "/reset"):
        from app import spend, jobs
        spend.clear_credits()
        db.set_config("song_mode", "lyria")
        db.set_config("video_mode", "kenburns")
        with db.connect() as conn:
            conn.execute("UPDATE jobs SET status='cancelled', updated_at='1970-01-01T00:00:00+00:00' WHERE status='failed'")
        for v in db.list_videos():
            if v["stage"] in ("failed", "song_pending"):
                autopilot.allow_retry(v["id"])
            elif v["stage"] in ("planned", "song_ready"):
                db.set_config(f"autopilot_retry_ok_{v['id']}", db.now())
        first = next((v for v in db.list_videos() if v["stage"] in ("planned", "song_ready")), None)
        started_msg = ""
        if first and not jobs.busy():
            jobs.start("render", first["id"], "telegram")
            started_msg = f"\n🚀 Started render of #{first['id']} ({first['lang']}) right now!"
        send(f"🧹 Cleared credits guard, unblocked all stopped/pending videos, and enabled 100% Free Auto Songs!{started_msg}")
    elif cmd == "/retry":
        from app import spend, jobs
        spend.clear_credits()
        db.set_config("song_mode", "lyria")
        failed = autopilot.stopped_videos()
        if arg.strip().lstrip("#").isdigit():
            target_id = int(arg.strip().lstrip("#"))
            v = db.get_video(target_id)
        elif failed:
            v = max(failed, key=lambda x: x["id"])
        else:
            planned = [v for v in db.list_videos() if v["stage"] in ("planned", "song_pending", "song_ready")]
            if planned:
                v = max(planned, key=lambda x: x["id"])
            else:
                return send("Nothing has failed or pending. /status shows what is in production.")
        if not v:
            return send("Video not found.")
        with db.connect() as conn:
            conn.execute("UPDATE jobs SET status='cancelled', updated_at='1970-01-01T00:00:00+00:00' WHERE video_id=? AND status='failed'", (v["id"],))
        autopilot.allow_retry(v["id"])
        db.audit("telegram", "video_retry", f"video {v['id']}")
        send(f"🔁 #{v['id']} will be retried on the next autopilot tick.")
    elif cmd in ("/watch", "/preview", "/getvideo", "/play"):
        target_id = None
        if arg.strip().lstrip("#").isdigit():
            target_id = int(arg.strip().lstrip("#"))
        else:
            finished = [v for v in db.list_videos() if v.get("video_path")]
            if finished:
                target_id = max(finished, key=lambda x: x["id"])["id"]
        if target_id is not None:
            send(f"Sending video #{target_id} to chat...")
            send_preview_video(target_id)
        else:
            send("No finished videos found to watch.")
    elif cmd == "/check":
        from app import preflight
        song = "song" in arg.lower()
        if preflight.start_background(song=song):
            send("🔎 Checking every service with the real keys (about 3 minutes, about "
                 f"${0.35 if song else 0.27:.2f}). The report comes here.")
        else:
            send("A live check is already running; its report comes here in a few minutes.")
    elif cmd in ("/makeall", "/multilang"):
        vids, note = autopilot.make_all(arg.strip() or None)
        send(note)
    elif cmd in ("/cap", "/max", "/max_per_day"):
        if arg.strip().isdigit() and int(arg.strip()) > 0:
            autopilot.set_setting("max_per_day", arg.strip())
            db.audit("telegram", "autopilot_changed", f"max_per_day: {arg.strip()}")
            send(f"✅ Daily video creation cap set to: {arg.strip()} videos/day")
        else:
            send(f"Current daily cap: {autopilot.setting('max_per_day')} videos/day\nUsage: /cap 4")
    elif cmd == "/buffer":
        if arg.strip().isdigit() and int(arg.strip()) > 0:
            autopilot.set_setting("buffer", arg.strip())
            db.audit("telegram", "autopilot_changed", f"buffer: {arg.strip()}")
            send(f"✅ Pipeline buffer set to: {arg.strip()} in-flight videos")
        else:
            send(f"Current buffer: {autopilot.setting('buffer')}\nUsage: /buffer 5")
    elif cmd == "/make":
        vid, note = autopilot.make_now(arg.strip() or None)
        send(note)
    elif cmd == "/cost":
        from app import spend
        send(spend.report_text())
    elif cmd == "/budget":
        from app import spend
        try:
            if arg.strip():
                spend.set_budget(float(arg.strip().lstrip("$")))
                db.audit("telegram", "budget_changed", arg.strip())
        except ValueError as e:
            return send(f"{e}. Example: /budget 60")
        send(spend.report_text())
    elif cmd == "/credits":
        from app import spend
        if arg.strip().lower() in ("off", "none", "clear", "disable", "reset"):
            spend.clear_credits()
            db.audit("telegram", "credits_cleared", "")
            return send("✅ Prepaid credits guard turned OFF. Videos will run without prepaid balance blocking.")
        if not arg.strip():
            return send("Send the prepaid balance AI Studio shows, e.g. /credits 50 or /credits off\n"
                        + spend.report_text())
        try:
            usd = spend.parse_amount(arg)
            spend.set_credits(usd)
        except ValueError as e:
            return send(f"{e}. Example: /credits 10  or  /credits off")
        db.audit("telegram", "credits_set", arg.strip())
        send(f"✅ Prepaid credits set to ${usd:g} ({spend.inr(usd)}). I count every call down from it "
             "and stop before a video would run out.")
    elif cmd == "/voice":
        mid = send("🎤 Send ONE old Toto & Mimi song (MP3, or the video, under 20 MB) as a reply to "
                   "this message. New songs will be made in that voice and checked against it.")
        db.set_config("tg_voice_wait", db.now())
        if mid:
            db.set_config(f"tg_voice_msg_{mid}", "1")
    elif cmd == "/songs":
        mode = {"auto": "lyria", "lyria": "lyria", "suno": "manual", "manual": "manual"}.get(arg.strip().lower())
        if not mode:
            from pipeline import runner
            now = "automatic (Lyria)" if runner.song_mode() == "lyria" else "Suno (you send the MP3)"
            return send(f"Songs now: {now}.\n/songs auto - made and checked automatically\n"
                        "/songs suno - I send lyrics + style, you reply with the Suno MP3")
        db.set_config("song_mode", mode)
        db.audit("telegram", "song_mode", mode)
        send("✅ Songs: " + ("automatic (Lyria), checked for clarity and the channel voice."
                             if mode == "lyria" else
                             "Suno. For each video I send lyrics + style; reply with the MP3."))
    elif cmd == "/video":
        arg_low = arg.strip().lower()
        mode = {"kenburns": "kenburns", "free": "kenburns", "veo": "veo", "kling": "kling"}.get(arg_low)
        if not mode:
            from pipeline import runner
            now = "Ken Burns (100% Free server FFmpeg moves)" if runner.video_mode() == "kenburns" else f"{runner.video_mode()} (AI video)"
            return send(f"Video animation now: {now}.\n/video kenburns (or /video free) - 100% free server-side camera zoom/pan\n"
                        "/video veo - Google Veo 3.1 AI animated shots (paid)")
        db.set_config("video_mode", mode)
        db.audit("telegram", "video_mode", mode)
        if mode == "kenburns":
            from app import spend
            spend.clear_credits()
        send("✅ Video animation mode: " + ("Ken Burns (100% Free server FFmpeg zoom/pan, $0 cost)."
                                           if mode == "kenburns" else
                                           "Google Veo 3.1 AI (paid animated shots)."))
    elif cmd == "/pause":
        autopilot.set_setting("enabled", "0")
        send("⏸ Autopilot paused. Videos already approved still upload.")
    elif cmd == "/resume":
        autopilot.set_setting("enabled", "1")
        send("▶️ Autopilot running.\n" + autopilot.status_text())
    elif cmd == "/lang":
        if arg.strip():
            try:
                autopilot.set_setting("lang", arg.strip().lower())
                db.audit("telegram", "autopilot_changed", f"lang: {arg.strip().lower()}")
                send(f"✅ Language rotation set to: {arg.strip().lower()}\n(Options: global_balanced, mla_top4, balanced, te, en, es, pt, hi, etc.)")
            except ValueError as e:
                send(f"❌ {e}")
        else:
            send(f"🌐 Current language setting: {autopilot.setting('lang')}\n"
                 f"Modes available:\n"
                 f"• /lang global_balanced - rotates all 11 global languages\n"
                 f"• /lang mla_top4 - Top 4 viral languages (en, es, pt, hi)\n"
                 f"• /lang balanced - Regional 4 (te, en, hi, ta)\n"
                 f"• /lang <code> - Single language (te, en, es, pt, hi, etc.)")
    elif cmd in ("/autoapprove", "/auto_approve"):
        val = arg.strip().lower()
        if val in ("on", "1", "yes", "true", "enable"):
            autopilot.set_setting("auto_approve", "1")
            db.audit("telegram", "autopilot_changed", "auto_approve: 1")
            send("🚀 100% Autonomous Mode ON: Videos will auto-approve and upload directly to YouTube on schedule without manual taps.")
        elif val in ("off", "0", "no", "false", "disable"):
            autopilot.set_setting("auto_approve", "0")
            db.audit("telegram", "autopilot_changed", "auto_approve: 0")
            send("✋ Autonomous Mode OFF: Videos will wait for your review tap in Telegram or Dashboard before uploading.")
        else:
            curr = "ON (Autonomous)" if autopilot.setting("auto_approve") == "1" else "OFF (Requires review)"
            send(f"Auto-Approve status: {curr}\nUsage: /autoapprove on  or  /autoapprove off")
    elif cmd == "/topic":
        if len(arg.strip()) < 3:
            return send("Usage: /topic counting mangoes 1 to 10")
        vid = autopilot.queue_topic(arg.strip(), source="telegram")
        send(f"📝 Queued #{vid}: {arg.strip()}")
    elif text:
        send("I did not understand that.\n" + HELP)


def _wants_voice(msg: dict) -> bool:
    reply = (msg.get("reply_to_message") or {}).get("message_id")
    if reply and db.get_config(f"tg_voice_msg_{reply}"):
        return True
    asked = db.get_config("tg_voice_wait", "")
    if not asked or (reply and db.get_config(f"tg_song_msg_{reply}")):
        return False
    from app.jobs import _age_minutes
    return _age_minutes(asked) <= VOICE_WAIT_MINUTES


def _receive_voice(audio: dict):
    """Save an old channel song as the voice every new song must match."""
    import tempfile
    from pathlib import Path
    from pipeline import songqc
    if (audio.get("file_size") or 0) > MAX_DOWNLOAD:
        return send("That file is over 20 MB (Telegram's bot limit). Send the MP3 of the song.")
    db.set_config("tg_voice_wait", "")
    send("🎧 Listening to it…")
    info = _api("getFile", file_id=audio["file_id"])
    tmp = Path(tempfile.mkdtemp(prefix="toto_voice_")) / (audio.get("file_name") or "reference")
    tmp.write_bytes(_download(info["file_path"]))
    try:
        prof = songqc.save_reference(tmp)
    except Exception as e:
        return send(f"❌ Could not use that file: {e}"[:600])
    db.audit("telegram", "voice_reference", prof.get("singers", ""))
    send(f"✅ Channel voice saved.\nSingers: {prof.get('singers', '')}\nVoice: {prof.get('vocal_prompt', '')}\n"
         f"Music: {prof.get('arrangement', '')}\nEvery new song is made in this voice and scored "
         "against it before any pictures are paid for.")


def _forget_song_checks(job):
    """A new song makes the old song check and lyric timing wrong."""
    from pipeline import runner
    if not (job / "job.json").exists():
        return
    p = runner._load(job)
    for k in ("song_qc", "veo", "veo_report", "qc"):
        p.pop(k, None)
    runner._save(job, p)
    (job / "final.mp4").unlink(missing_ok=True)


def _receive_song(msg: dict, audio: dict):
    from pipeline import runner
    reply = (msg.get("reply_to_message") or {}).get("message_id")
    target = db.get_config(f"tg_song_msg_{reply}") if reply else ""
    if not target:
        waiting = db.list_videos(stage="song_pending")
        if len(waiting) != 1:
            return send("Reply to the lyrics message of the video this song belongs to.")
        target = str(waiting[0]["id"])
    video_id = int(target)
    if (audio.get("file_size") or 0) > MAX_DOWNLOAD:
        return send("That file is over 20 MB (Telegram's bot limit). Send the MP3, not the WAV.")
    name = (audio.get("file_name") or "song.mp3").lower()
    ext = ".wav" if name.endswith(".wav") or audio.get("mime_type") == "audio/wav" else ".mp3"
    info = _api("getFile", file_id=audio["file_id"])
    data = _download(info["file_path"])
    v = db.get_video(video_id)
    job = runner.job_dir_for(v)
    job.mkdir(parents=True, exist_ok=True)
    for n in runner.SONG_NAMES:
        (job / n).unlink(missing_ok=True)
    (job / f"song{ext}").write_bytes(data)
    _forget_song_checks(job)
    if not v.get("job_dir"):
        db.update_video(video_id, job_dir=str(job))
    db.set_stage(video_id, "song_ready")
    db.audit("telegram", "song_uploaded", f"video {video_id} ({len(data) // 1024} KB)")
    send(f"🎶 Got the song for #{video_id}. Rendering starts on the next autopilot tick.")


# ── polling loop (runs inside the API process) ──────────────────────────────

# Last polling result, shown by the dashboard smoke test: "ok", "not configured"
# or the problem in plain words. Only written when it changes.
POLL_STATUS_KEY = "tg_poll_status"
_last_status: str | None = None


class PollError(RuntimeError):
    """Telegram refused getUpdates. `wait` is how long to back off (seconds)."""

    def __init__(self, message: str, wait: int):
        super().__init__(message)
        self.wait = wait


def _poll_problem(data: dict, http_status: int) -> PollError:
    code = data.get("error_code") or http_status
    desc = data.get("description") or f"HTTP {http_status}"
    if code in (401, 404):
        return PollError(f"{desc}: TELEGRAM_BOT_TOKEN is wrong or was revoked in @BotFather", 300)
    if code == 409 and "webhook" in desc.lower():
        return PollError(f"{desc}: a webhook is set on this bot. Remove it with "
                         "deploy/lightsail/setup_keys.sh (or the bot API deleteWebhook)", 120)
    if code == 409:
        return PollError(f"{desc}: another program is reading this bot's messages "
                         "(old main.py, another server or a PC). Stop it.", 30)
    if code == 429:
        wait = int((data.get("parameters") or {}).get("retry_after") or 30)
        return PollError(f"{desc}: Telegram rate limit", max(wait, 5))
    return PollError(desc, 30)


def _set_status(status: str):
    """Remember the polling status; log once when it changes, not every poll."""
    global _last_status
    if status == _last_status:
        return
    previous, _last_status = _last_status, status
    try:
        db.set_config(POLL_STATUS_KEY, status)
        if status not in ("ok", "not configured"):
            db.log(f"Telegram polling failed: {status}", level="error", stage="telegram")
        elif status == "ok" and previous not in (None, "ok", "not configured"):
            db.log("Telegram polling is working again", stage="telegram")
    except Exception as e:                       # status is best effort
        print(f"telegram status not saved: {e}")


def poll_once(timeout: int = 25) -> int:
    offset = int(db.get_config("tg_offset", "0") or 0)
    token, _ = notify.telegram_config()
    r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates",
                     params={"offset": offset, "timeout": timeout,
                             "allowed_updates": json.dumps(["message", "callback_query"])},
                     timeout=timeout + 10)
    try:
        data = r.json()
    except ValueError:
        data = {}
    if not data.get("ok"):
        # A refused poll used to return [] silently and re-poll at once, so a
        # wrong token or a second reader of the bot looked like "no messages".
        problem = _poll_problem(data, r.status_code)
        _set_status(str(problem))
        raise problem
    _set_status("ok")
    updates = data.get("result", [])
    for u in updates:
        db.set_config("tg_offset", str(u["update_id"] + 1))   # never re-handle on crash
        try:
            handle_update(u)
        except Exception as e:
            db.log(f"Telegram update failed: {type(e).__name__}: {e}", level="error", stage="telegram")
    return len(updates)


def run_forever():
    while True:
        if not configured():
            _set_status("not configured")
            time.sleep(60)
            continue
        try:
            poll_once()
        except PollError as e:
            print(f"telegram poll refused: {e}")
            time.sleep(e.wait)
        except Exception as e:
            print(f"telegram poll error: {e}")
            time.sleep(10)
