#!/usr/bin/env bash
# Toto & Mimi — 24/7 YouTube live stream from the server (no PC needed).
#
#   bash /srv/toto/app/toto/deploy/lightsail/live_stream.sh setup     # first time
#   bash /srv/toto/app/toto/deploy/lightsail/live_stream.sh status    # is it live? what is in the loop?
#   bash /srv/toto/app/toto/deploy/lightsail/live_stream.sh refresh   # add new videos now (also runs nightly)
#   bash /srv/toto/app/toto/deploy/lightsail/live_stream.sh stop | start | restart | logs
#
# What plays in the loop:
#   * every MP4 copied into /srv/toto/live/inbox/ (sub-folders too)
#   * every server-made video with a confirmed YouTube upload, once its publish time arrives
# Each video is converted once to the same 720p / 30 fps format and the set is
# joined into one file. ffmpeg then sends that file to YouTube in an endless
# loop WITHOUT re-encoding, so streaming costs almost no CPU.
# Internet use: about 2.1 Mbit/s = ~690 GB a month (Mumbai 4 GB plan includes 2 TB).
set -uo pipefail

LIVE=${TOTO_LIVE_DIR:-/srv/toto/live}
APP=${TOTO_APP:-/srv/toto/app/toto}
ENV_FILE=${TOTO_ENV_FILE:-/etc/toto.env}
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
INBOX=$LIVE/inbox
READY=$LIVE/ready
PLAYLIST=$LIVE/playlist.mp4
LIST=$LIVE/list.txt
VKBPS=${LIVE_VIDEO_KBPS:-2000}
UNITS="toto-live.service toto-live-refresh.service toto-live-refresh.timer"
UNIT_DIR=${TOTO_UNIT_DIR:-/etc/systemd/system}

B=$'\033[1m'; G=$'\033[32m'; R=$'\033[31m'; Y=$'\033[33m'; C=$'\033[36m'; N=$'\033[0m'
FAILS=0
ok()      { printf '  %s[ OK ]%s %s\n' "$G" "$N" "$*"; }
bad()     { printf '  %s[FAIL]%s %s\n' "$R" "$N" "$*"; FAILS=$((FAILS + 1)); }
warn()    { printf '  %s[WARN]%s %s\n' "$Y" "$N" "$*"; }
fix()     { printf '         %sfix:%s %s\n' "$C" "$N" "$*"; }
section() { printf '\n%s== %s ==%s\n' "$B" "$*" "$N"; }
mask()    { if [ -z "$1" ]; then echo "(empty)"; else echo "****${1: -4}"; fi; }
yes_no()  { local a; read -rp "  $1 [Y/n]: " a; [[ ! "$a" =~ ^[Nn] ]]; }
active()  { systemctl is-active --quiet toto-live 2>/dev/null; }
hms()     { awk -v s="${1%.*}" 'BEGIN { printf "%d:%02d:%02d", s/3600, (s%3600)/60, s%60 }'; }
duration() { ffprobe -v error -show_entries format=duration -of csv=p=0 "$1" 2>/dev/null || echo 0; }

# ── /etc/toto.env (same rules as setup_keys.sh: the LAST line of a key counts) ─
env_get() {
  sudo awk -v k="$1" 'index($0, k "=") == 1 { v = substr($0, length(k) + 2) }
    END { gsub(/\r/, "", v); gsub(/^["'\'']|["'\'']$/, "", v); print v }' "$ENV_FILE"
}
env_set() {  # replace the key's line, drop duplicates, keep everything else
  local current new
  sudo cp -p "$ENV_FILE" "$ENV_FILE.bak-$(date +%Y%m%d-%H%M%S)"
  current=$(sudo cat "$ENV_FILE")
  new=$(printf '%s\n' "$current" | K="$1" V="$2" python3 -c '
import os, sys
k, v = os.environ["K"], os.environ["V"]
out, done = [], False
for line in sys.stdin.read().splitlines():
    if not line.lstrip().startswith("#") and line.split("=", 1)[0].strip() == k:
        if not done:
            out.append(k + "=" + v)
            done = True
        continue
    out.append(line)
if not done:
    out.append(k + "=" + v)
print("\n".join(out))')
  printf '%s\n' "$new" | sudo tee "$ENV_FILE" >/dev/null
}

# ── which videos go in the loop ─────────────────────────────────────────────
sources() {  # prints "name<TAB>path", in play order
  if [ -d "$INBOX" ]; then
    find "$INBOX" -type f -iname '*.mp4' ! -name '*.part.mp4' | sort | while IFS= read -r f; do
      name=$(basename "$f" | sed -e 's/\.[Mm][Pp]4$//' -e 's/[^A-Za-z0-9._-]/_/g')
      printf 'in-%s\t%s\n' "$name" "$f"
    done
  fi
  local db=${TOTO_DB:-$APP/totomimi.db}
  [ -f "$db" ] || return 0
  DBF="$db" OUT="$APP/output" python3 -c '
import datetime as dt, os, sqlite3
c = sqlite3.connect("file:" + os.environ["DBF"] + "?mode=ro", uri=True, timeout=10)
now = dt.datetime.now(dt.timezone.utc)
rows = c.execute("SELECT id, video_path, publish_at FROM videos "
                 "WHERE stage IN (?, ?) AND video_path != \"\" "
                 "AND youtube_id IS NOT NULL AND youtube_id != \"\" ORDER BY publish_at",
                 ("scheduled", "published"))
for vid, path, when in rows:
    try:
        live = when and dt.datetime.fromisoformat(when) <= now   # never show a video before its premiere
    except ValueError:
        live = False
    full = os.path.join(os.environ["OUT"], path)
    if live and os.path.isfile(full):
        print(f"vid-{vid}\t{full}")' 2>/dev/null || true
}

normalize() {  # one fixed format, so the joined file can be streamed without re-encoding
  local src=$1 dest=$2 tmp="$2.part.mp4" extra=() amap=(-map 0:a:0)
  if [ -z "$(ffprobe -v error -select_streams a -show_entries stream=index -of csv=p=0 "$src" | head -1)" ]; then
    extra=(-f lavfi -i anullsrc=r=44100:cl=stereo); amap=(-map 1:a:0 -shortest)
  fi
  nice -n 10 ffmpeg -hide_banner -loglevel error -nostdin -y -i "$src" "${extra[@]}" -map 0:v:0 "${amap[@]}" \
    -vf "scale=1280:720:force_original_aspect_ratio=decrease,pad=1280:720:(ow-iw)/2:(oh-ih)/2:color=black,fps=30,format=yuv420p" \
    -c:v libx264 -preset veryfast -profile:v high -b:v "${VKBPS}k" -maxrate "${VKBPS}k" -bufsize "$((VKBPS * 2))k" \
    -g 60 -keyint_min 60 -sc_threshold 0 \
    -c:a aac -b:a 128k -ar 44100 -ac 2 -movflags +faststart "$tmp" && mv "$tmp" "$dest"
}

refresh() {  # convert new videos, rebuild the loop when the set changed; returns 1 if empty
  mkdir -p "$INBOX" "$READY"
  local changed=0 start_stream=${1:-yes} new_list="$LIST.new" name src dest
  : > "$new_list"
  while IFS=$'\t' read -r name src; do
    [ -n "$name" ] || continue
    dest="$READY/$name.mp4"
    if [ ! -s "$dest" ] || [ "$src" -nt "$dest" ]; then
      echo "  converting $(basename "$src") ..."
      if ! normalize "$src" "$dest"; then
        warn "could not convert $src (skipped)"; rm -f "$dest.part.mp4"; continue
      fi
    fi
    printf "file '%s'\n" "$dest" >> "$new_list"
  done < <(sources)

  if [ ! -s "$new_list" ]; then
    rm -f "$new_list"
    return 1
  fi
  if [ ! -s "$PLAYLIST" ] || ! cmp -s "$new_list" "$LIST" \
     || [ -n "$(find "$READY" -name '*.mp4' -newer "$PLAYLIST" -print -quit)" ]; then
    echo "  joining $(wc -l < "$new_list") videos into the live loop ..."
    if ffmpeg -hide_banner -loglevel error -nostdin -y -f concat -safe 0 -i "$new_list" -c copy \
         -movflags +faststart "$PLAYLIST.part.mp4"; then
      mv "$PLAYLIST.part.mp4" "$PLAYLIST"; mv "$new_list" "$LIST"; changed=1
    else
      rm -f "$PLAYLIST.part.mp4" "$new_list"; bad "could not build the live loop"; return 1
    fi
  else
    rm -f "$new_list"
  fi

  # Setup waits for an explicit OBS-stopped confirmation; scheduled refreshes
  # can start a configured stream once its first playlist is ready.
  if [ "$start_stream" = yes ]; then
    if active; then
      local since age
      since=$(systemctl show -p ActiveEnterTimestamp --value toto-live 2>/dev/null)
      age=$(( $(date +%s) - $(date -d "$since" +%s 2>/dev/null || date +%s) ))
      if [ $changed = 1 ] || [ "$age" -gt $((6 * 86400)) ]; then
        echo "  restarting the stream (a few seconds' gap) ..."
        sudo systemctl restart toto-live
      fi
    elif [ -f "$UNIT_DIR/toto-live.service" ] && [ -n "$(env_get YOUTUBE_STREAM_KEY)" ]; then
      echo "  starting the stream with the ready playlist ..."
      if ! sudo systemctl start toto-live; then
        bad "could not start toto-live"
        return 1
      fi
    fi
  fi
  return 0
}

run() {  # systemd ExecStart: send the loop to YouTube forever
  if [ ! -s "$PLAYLIST" ]; then
    echo "No live loop yet. Copy videos to $INBOX and run: live_stream.sh refresh"; sleep 300; exit 1
  fi
  local key=${YOUTUBE_STREAM_KEY:-}
  if [ -z "$key" ]; then
    echo "YOUTUBE_STREAM_KEY is not set in $ENV_FILE. Run: live_stream.sh setup"; sleep 300; exit 1
  fi
  local url=${LIVE_URL:-rtmps://a.rtmps.youtube.com:443/live2}
  exec ffmpeg -hide_banner -loglevel warning -nostdin -re -stream_loop -1 -i "$PLAYLIST" \
    -c copy -f flv -flvflags no_duration_filesize "$url/$key"
}

install_units() {
  for u in $UNITS; do sudo cp "$HERE/$u" "$UNIT_DIR/$u"; done
  sudo systemctl daemon-reload
  sudo systemctl enable --now toto-live-refresh.timer >/dev/null 2>&1
  sudo systemctl enable toto-live >/dev/null 2>&1
}

status() {
  section "Stream key"
  local key; key=$(env_get YOUTUBE_STREAM_KEY)
  if [ -n "$key" ]; then ok "saved ($(mask "$key"))"; else bad "not saved"; fix "bash $HERE/live_stream.sh setup"; fi

  section "Videos in the loop"
  if [ -s "$LIST" ] && [ -s "$PLAYLIST" ]; then
    ok "$(wc -l < "$LIST") videos, loop length $(hms "$(duration "$PLAYLIST")")"
    sed -e "s|^file '$READY/||" -e "s|'$||" -e 's/^/         /' "$LIST"
  else
    bad "no videos yet"
    fix "copy MP4s to $INBOX, then: bash $HERE/live_stream.sh refresh"
  fi
  local waiting; waiting=$(find "$INBOX" -type f -iname '*.mp4' -newer "$PLAYLIST" 2>/dev/null | wc -l)
  [ "${waiting:-0}" -gt 0 ] && warn "$waiting new file(s) in the inbox; they join the loop at 3:30 AM or now with: live_stream.sh refresh"

  section "Streaming"
  if active; then
    ok "sending to YouTube since $(systemctl show -p ActiveEnterTimestamp --value toto-live)"
  elif [ -f "$UNIT_DIR/toto-live.service" ]; then
    bad "stopped"; fix "bash $HERE/live_stream.sh start"
  else
    bad "not installed"; fix "bash $HERE/live_stream.sh setup"
  fi
  local errs; errs=$(sudo journalctl -u toto-live --since "-10 min" --no-pager -o cat 2>/dev/null | grep -iE "error|fail|refused|denied|broken" | tail -3)
  if [ -n "$errs" ]; then warn "recent problems:"; printf '         %s\n' "$errs"; fi
  local next; next=$(systemctl show -p NextElapseUSecRealtime --value toto-live-refresh.timer 2>/dev/null)
  [ -n "$next" ] && ok "new published videos are added nightly (next: $next)"
  echo
  echo "  YouTube side: studio.youtube.com -> Create -> Go live -> the stream page should show the preview."
}

setup() {
  printf '%sToto & Mimi — server live stream setup%s\n' "$B" "$N"
  if [ "$(id -u)" -eq 0 ]; then echo "Run as the ubuntu user (without sudo)."; exit 1; fi
  if ! command -v ffmpeg >/dev/null; then sudo apt-get install -y ffmpeg; fi
  mkdir -p "$INBOX" "$READY"

  section "1. YouTube stream key"
  local key new
  key=$(env_get YOUTUBE_STREAM_KEY)
  echo "  saved now: $(mask "$key")"
  echo "  Studio -> Create -> Go live -> the copy icon next to 'Key: Default stream key'."
  read -rsp "  Paste the stream key (Enter = keep saved): " new; echo
  new=$(printf '%s' "$new" | tr -d '\r\n ' )
  if [ -n "$new" ]; then
    if [[ "$new" == rtmp* ]]; then
      bad "that is the Stream URL, not the key. Copy the key (xxxx-xxxx-xxxx-xxxx-xxxx) and run setup again"; exit 1
    fi
    [[ "$new" =~ ^[A-Za-z0-9]{4}(-[A-Za-z0-9]{4}){3,4}$ ]] || warn "unusual key format; check you copied all of it"
    env_set YOUTUBE_STREAM_KEY "$new"; key=$new; ok "saved ($(mask "$new"))"
  fi
  [ -n "$key" ] || { bad "no stream key; run setup again"; exit 1; }

  section "2. Service"
  install_units && ok "installed toto-live (stream) and a nightly refresh at 3:30 AM"

  section "3. Videos"
  if ! refresh no-start; then
    warn "the stream key and refresh timer are saved, but there are no videos to stream yet"
    fix "approve and publish a video, or add an approved MP4 to $INBOX; refresh will start the stream when ready"
    return 0
  fi
  ok "$(wc -l < "$LIST") videos in the loop ($(hms "$(duration "$PLAYLIST")"))"

  section "4. Go live"
  echo "  Only ONE sender may use a stream key: stop OBS on your PC first (Stop Streaming)."
  yes_no "Is OBS stopped? Start the server stream now?" || { echo "  Start later with: bash $HERE/live_stream.sh start"; exit 0; }
  sudo systemctl restart toto-live
  echo "  checking for 20 seconds ..."
  sleep 20
  if active && ! sudo journalctl -u toto-live --since "-30 sec" --no-pager -o cat 2>/dev/null | grep -qiE "error|refused|denied|broken"; then
    ok "the server is sending the loop to YouTube"
    echo
    echo "  Next (YouTube Studio): the stream page shows the preview in about 30 seconds."
    echo "  With Auto-start on it goes live by itself; otherwise press Go live once."
  else
    bad "the stream did not start cleanly:"
    sudo journalctl -u toto-live -n 8 --no-pager -o cat | sed 's/^/         /'
    fix "check the stream key (run setup again) and that OBS is stopped"
  fi
}

case "${1:-status}" in
  setup)   setup ;;
  refresh) if refresh; then echo "  live loop is up to date"; else echo "  no inbox videos or confirmed, due YouTube uploads"; fi ;;
  run)     run ;;
  status)  status ;;
  start)   sudo systemctl start toto-live && echo "started" ;;
  stop)    sudo systemctl stop toto-live && echo "stopped (YouTube shows the stream as offline)" ;;
  restart) sudo systemctl restart toto-live && echo "restarted" ;;
  logs)    sudo journalctl -u toto-live -n 50 --no-pager ;;
  *)       echo "usage: live_stream.sh setup|status|refresh|start|stop|restart|logs"; exit 1 ;;
esac
exit $(( FAILS > 0 ))
