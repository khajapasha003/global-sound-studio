#!/usr/bin/env bash
# Toto & Mimi — enter the Gemini + Telegram keys and check the whole server.
# No nano needed (in the browser terminal Ctrl+W closes the tab).
#
#   bash /srv/toto/app/toto/deploy/lightsail/setup_keys.sh           # enter keys, then check
#   bash /srv/toto/app/toto/deploy/lightsail/setup_keys.sh --check   # check only, change nothing
#
# Secret keys are hidden while you paste them (use the "Paste into terminal"
# button, then Enter). An empty answer keeps what is already saved.
# Every key is tested live before it is saved; /etc/toto.env is backed up first.
set -uo pipefail

ENV_FILE=${TOTO_ENV_FILE:-/etc/toto.env}
APP=${TOTO_APP:-/srv/toto/app/toto}
DOMAIN="${DOMAIN:-totomimi.com}"
MODE=setup
[ "${1:-}" = "--check" ] && MODE=check

B=$'\033[1m'; G=$'\033[32m'; R=$'\033[31m'; Y=$'\033[33m'; C=$'\033[36m'; N=$'\033[0m'
FAILS=0; WARNS=0
ok()      { printf '  %s[ OK ]%s %s\n' "$G" "$N" "$*"; }
bad()     { printf '  %s[FAIL]%s %s\n' "$R" "$N" "$*"; FAILS=$((FAILS + 1)); }
warn()    { printf '  %s[WARN]%s %s\n' "$Y" "$N" "$*"; WARNS=$((WARNS + 1)); }
fix()     { printf '         %sfix:%s %s\n' "$C" "$N" "$*"; }
section() { printf '\n%s== %s ==%s\n' "$B" "$*" "$N"; }
mask()    { if [ -z "$1" ]; then echo "(empty)"; else echo "****${1: -4}"; fi; }
yes_no()  { local a; read -rp "  $1 [Y/n]: " a; [[ ! "$a" =~ ^[Nn] ]]; }

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as the ubuntu user (without sudo); it calls sudo itself."; exit 1
fi
if ! sudo test -f "$ENV_FILE"; then
  echo "$ENV_FILE not found. Run deploy.sh first."; exit 1
fi

# If the script stops toto-api (to find the chat id) and is interrupted, start it again.
STOPPED_API=0
trap 'if [ "$STOPPED_API" = 1 ]; then sudo systemctl start toto-api; fi' EXIT

# ── /etc/toto.env helpers ────────────────────────────────────────────────────
# systemd uses the LAST line of a key, so that is the value that counts.
env_get() {
  sudo awk -v k="$1" 'index($0, k "=") == 1 { v = substr($0, length(k) + 2) }
    END { gsub(/\r/, "", v); gsub(/^["'\'']|["'\'']$/, "", v); print v }' "$ENV_FILE"
}
env_count() { sudo grep -c "^$1=" "$ENV_FILE" || true; }
BACKED_UP=""
env_set() {  # env_set KEY VALUE : replace the key's line, drop duplicates, keep everything else
  if [ -z "$BACKED_UP" ]; then
    BACKED_UP="$ENV_FILE.bak-$(date +%Y%m%d-%H%M%S)"
    sudo cp -p "$ENV_FILE" "$BACKED_UP"
  fi
  local current new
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
  printf '%s\n' "$new" | sudo tee "$ENV_FILE" >/dev/null   # tee keeps the owner and chmod 600
}

DB_FILE=$(env_get TOTO_DB); DB_FILE=${DB_FILE:-$APP/totomimi.db}
db_get() {  # a value saved by the dashboard (Admin Settings) or the backend; read-only
  [ -f "$DB_FILE" ] || return 0
  DBF="$DB_FILE" K="$1" python3 -c '
import os, sqlite3
try:
    c = sqlite3.connect("file:" + os.environ["DBF"] + "?mode=ro", uri=True, timeout=5)
    r = c.execute("SELECT value FROM config WHERE key=?", (os.environ["K"],)).fetchone()
    print(r[0] if r else "")
except Exception:
    print("")' 2>/dev/null
}
db_clear_poll_status() {  # so the check below sees a fresh result after the restart
  [ -f "$DB_FILE" ] || return 0
  DBF="$DB_FILE" python3 -c '
import os, sqlite3
c = sqlite3.connect(os.environ["DBF"], timeout=10)
c.execute("DELETE FROM config WHERE key=?", ("tg_poll_status",))
c.commit()' 2>/dev/null || true
}

read_secret() {  # read_secret "prompt" -> REPLY_VALUE (input hidden)
  local v
  read -rsp "  $1: " v; echo
  v=$(printf '%s' "$v" | tr -d '\r\n' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' \
                                             -e 's/^["'\'']//' -e 's/["'\'']$//')
  [ -n "$v" ] && echo "         (received ${#v} characters)"
  REPLY_VALUE=$v
}

# ── Gemini ───────────────────────────────────────────────────────────────────
TEXT_MODEL=$(env_get GEMINI_TEXT_MODEL); TEXT_MODEL=${TEXT_MODEL:-gemini-flash-latest}
IMAGE_MODEL=$(env_get GEMINI_IMAGE_MODEL); IMAGE_MODEL=${IMAGE_MODEL:-gemini-3.1-flash-image}
gemini() {  # gemini KEY PATH [curl args] -> body, then the HTTP code on the last line
  local key=$1 path=$2; shift 2   # the key goes through stdin, so it never shows in `ps`
  printf 'header = "x-goog-api-key: %s"\nurl = "https://generativelanguage.googleapis.com/v1beta/%s"\n' \
    "$key" "$path" | curl -sS --max-time 60 -K - -w '\n%{http_code}' "$@" 2>&1
}
api_error() { python3 -c 'import json, sys
raw = sys.stdin.read()
try:
    e = json.loads(raw).get("error", {})
    print(e.get("status", ""), "-", e.get("message", "")[:160])
except Exception:
    print(" ".join(raw.split())[:160] or "no reply")'; }

GEMINI_RESULT=""   # ok | quota | bad
test_gemini() {
  local key=$1 out code body names wait
  for wait in 5 15 0; do   # 5xx = Google's servers busy: retry like the pipeline does
    out=$(gemini "$key" "models/$TEXT_MODEL:generateContent" -H 'Content-Type: application/json' \
          -d '{"contents":[{"parts":[{"text":"Reply with the single word OK"}]}]}')
    code=${out##*$'\n'}; body=${out%$'\n'*}
    case "$code" in 500|502|503|504) ;; *) break ;; esac
    [ "$wait" -gt 0 ] && { echo "         Gemini is busy (HTTP $code), trying again in ${wait}s..."; sleep "$wait"; }
  done
  case "$code" in
    200) ok "Gemini key works ($TEXT_MODEL answered)"; GEMINI_RESULT=ok ;;
    429) warn "Gemini key is valid but its quota is used up right now: $(api_error <<<"$body")"
         fix "the free quota resets daily; see aistudio.google.com -> Usage"; GEMINI_RESULT=quota ;;
    404) bad "Gemini model '$TEXT_MODEL' not found: $(api_error <<<"$body")"
         fix "add GEMINI_TEXT_MODEL=<a current model id> to $ENV_FILE"; GEMINI_RESULT=ok ;;
    400|401|403)
         bad "Gemini refused the key (HTTP $code): $(api_error <<<"$body")"
         fix "aistudio.google.com -> Get API key, copy the whole key and paste it again"
         GEMINI_RESULT=bad; return ;;
    500|502|503|504)
         warn "Google's Gemini servers are busy right now (HTTP $code), so the key could not be tested"
         fix "nothing to change: it is on Google's side and the pipeline retries by itself; check again later"
         GEMINI_RESULT=busy; return ;;
    *)   bad "Gemini did not answer (HTTP ${code:-none}): $(api_error <<<"$body")"; GEMINI_RESULT=bad; return ;;
  esac
  out=$(gemini "$key" "models/$IMAGE_MODEL"); code=${out##*$'\n'}
  if [ "$code" = 200 ]; then
    ok "Gemini image model '$IMAGE_MODEL' is available"
  else
    warn "Gemini image model '$IMAGE_MODEL' is not available to this key (HTTP $code)"
    names=$(gemini "$key" "models?pageSize=1000" | sed '$d' | python3 -c 'import json, sys
try:
    ms = json.load(sys.stdin).get("models", [])
    print(", ".join(m["name"].split("/")[1] for m in ms if "image" in m["name"]))
except Exception:
    pass')
    fix "add GEMINI_IMAGE_MODEL=<one of: ${names:-see aistudio.google.com}> to $ENV_FILE"
  fi
}

test_billing() {  # one small paid image: free keys get no images at all, so this proves billing is on
  local key=$1 out code body
  out=$(gemini "$key" "models/$IMAGE_MODEL:generateContent" -H 'Content-Type: application/json' \
        -d '{"contents":[{"parts":[{"text":"A simple flat orange circle on a white background"}]}],"generationConfig":{"responseModalities":["IMAGE"]}}')
  code=${out##*$'\n'}; body=${out%$'\n'*}
  case "$code" in
    200) if grep -q '"inlineData"' <<<"$body"; then ok "billing works: Gemini made a test image"
         else warn "Gemini answered without an image: $(api_error <<<"$body")"; fi ;;
    429) bad "images are blocked by quota (billing is not on): $(api_error <<<"$body")"
         fix "aistudio.google.com -> API keys -> Set up billing on this key's project, then run this again" ;;
    500|502|503|504) warn "Google is busy (HTTP $code); billing could not be checked now. Try again later" ;;
    *)   bad "image test failed (HTTP $code): $(api_error <<<"$body")" ;;
  esac
}

# ── Telegram ─────────────────────────────────────────────────────────────────
tg() {  # tg TOKEN METHOD [curl args] -> JSON (the token goes through stdin, never `ps` or history)
  local token=$1 method=$2; shift 2
  printf 'url = "https://api.telegram.org/bot%s/%s"\n' "$token" "$method" |
    curl -sS --max-time 30 -K - "$@" 2>&1
}
jfield() { python3 -c 'import json, sys
try:
    d = json.load(sys.stdin)
    for part in sys.argv[1].split("."):
        d = d[int(part)] if isinstance(d, list) else d.get(part, "")
    print("" if d is None else d)
except Exception:
    print("")' "$1"; }

BOT_NAME=""
test_token() {  # test_token TOKEN -> 0 when Telegram accepts it
  local t=$1 r
  [[ "$t" =~ ^[0-9]{5,}:[A-Za-z0-9_-]{30,}$ ]] ||
    warn "this does not look like a bot token (123456789:AA...); check you copied all of it"
  r=$(tg "$t" getMe)
  if [ "$(jfield ok <<<"$r")" = True ]; then
    BOT_NAME=$(jfield result.username <<<"$r"); ok "Telegram token works: bot @$BOT_NAME"; return 0
  fi
  bad "Telegram refused the token: $(jfield description <<<"$r")"
  fix "@BotFather -> /mybots -> your bot -> API Token (copy all of it; do NOT press Revoke)"
  return 1
}

check_webhook() {  # a webhook makes getUpdates fail, so the server never hears you
  local t=$1 url
  url=$(tg "$t" getWebhookInfo | jfield result.url)
  if [ -z "$url" ]; then ok "no webhook on the bot"; return; fi
  if [ "$MODE" = setup ] && yes_no "A webhook is set on this bot ($url). Remove it so this server can read the bot?"; then
    if [ "$(tg "$t" deleteWebhook | jfield ok)" = True ]; then ok "webhook removed"; else bad "could not remove the webhook"; fi
  else
    bad "a webhook is set on this bot ($url): the server cannot read your messages"
    fix "run this script without --check and answer Y"
  fi
}

check_other_readers() {  # only ONE program may read a bot's messages
  local found=0 pid cwd cmd units u cron
  for pid in $(pgrep -f 'main\.py|run_pipeline|approval\.py' || true); do
    cmd=$(tr '\0' ' ' < "/proc/$pid/cmdline" 2>/dev/null)
    cwd=$(sudo readlink "/proc/$pid/cwd" 2>/dev/null)
    # only Toto & Mimi processes; other projects' main.py on this server are left alone
    printf '%s %s' "$cmd" "$cwd" | grep -qiE 'toto|mimi' || continue
    found=1
    bad "old Toto pipeline process may be reading the bot: pid $pid: $cmd (in $cwd)"
    fix "kill $pid"
  done
  units=$(systemctl list-units --type=service --all --no-legend --plain 2>/dev/null | awk '{print $1}' |
          grep -iE 'toto|mimi' | grep -vE '^toto-(api|web)\.service$' || true)
  for u in $units; do
    systemctl is-active --quiet "$u" || continue
    found=1
    if [ "$MODE" = setup ] && yes_no "Old service '$u' is running. Stop and disable it?"; then
      sudo systemctl disable --now "$u" && ok "stopped $u"
    else
      bad "old service '$u' is running"; fix "sudo systemctl disable --now $u"
    fi
  done
  cron=$( { crontab -l 2>/dev/null; sudo crontab -l 2>/dev/null; } | grep -vE '^[[:space:]]*#' |
          grep -E 'main\.py|run_pipeline' | grep -iE 'toto|mimi' || true)
  if [ -n "$cron" ]; then
    found=1; bad "a cron job starts the old pipeline: $cron"; fix "crontab -e (and sudo crontab -e): delete that line"
  fi
  [ $found = 0 ] && ok "no old pipeline reads the bot on this server (keep 'python main.py' closed on your PC too)"
}

DETECTED=""
detect_chat_id() {  # read the chat id from a message the user sends to the bot now
  local t=$1 r
  echo "  toto-api is paused for a moment so it does not take your message first."
  sudo systemctl stop toto-api; STOPPED_API=1
  read -rp "  Open Telegram, send /start to @$BOT_NAME, then press Enter here: " _
  r=$(tg "$t" getUpdates --data-urlencode 'allowed_updates=["message"]' --data-urlencode 'timeout=0')
  if [ "$(jfield ok <<<"$r")" != True ]; then
    bad "Telegram: $(jfield description <<<"$r")"
    fix "another program is reading this bot (your PC? another server?); stop it and run this again"
    DETECTED="-"; return
  fi
  DETECTED=$(python3 -c 'import json, sys
msgs = [u["message"] for u in json.load(sys.stdin).get("result", []) if "message" in u]
if msgs:
    c = msgs[-1]["chat"]
    print(c["id"], c.get("first_name") or c.get("title") or "")' <<<"$r")
}

test_chat() {  # sends one real test message
  local t=$1 chat=$2 r
  r=$(tg "$t" sendMessage --data-urlencode "chat_id=$chat" \
      --data-urlencode "text=✅ Toto & Mimi server: Telegram is connected. Send /status to test the bot.")
  if [ "$(jfield ok <<<"$r")" = True ]; then
    ok "test message sent to chat $chat (check Telegram)"; return 0
  fi
  bad "cannot send to chat $chat: $(jfield description <<<"$r")"
  fix "use YOUR numeric id (not a phone number), and press Start on @$BOT_NAME first"
  return 1
}

# ═════════════════════════════════════════════════════════════════════════════
printf '%sToto & Mimi — keys and server check (%s mode)%s\n' "$B" "$MODE" "$N"

# Values in use: /etc/toto.env first, else the dashboard's Admin Settings (database).
GEMINI=$(env_get GEMINI_API_KEY); [ -z "$GEMINI" ] && GEMINI=$(env_get GOOGLE_API_KEY)
TG_TOKEN=$(env_get TELEGRAM_BOT_TOKEN); TG_FROM=$ENV_FILE
[ -z "$TG_TOKEN" ] && { TG_TOKEN=$(db_get TELEGRAM_BOT_TOKEN); TG_FROM="dashboard Admin Settings"; }
TG_CHAT=$(env_get TELEGRAM_CHAT_ID); CHAT_FROM=$ENV_FILE
[ -z "$TG_CHAT" ] && { TG_CHAT=$(db_get TELEGRAM_CHAT_ID); CHAT_FROM="dashboard Admin Settings"; }
CHANGED=0

section "0. $ENV_FILE"
DUPES=""
for k in GEMINI_API_KEY TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID; do
  n=$(env_count "$k")
  if [ "$n" -gt 1 ]; then
    DUPES="$DUPES $k"
    if [ "$MODE" = setup ]; then echo "  $k is written $n times; keeping one line."
    else warn "$k is written $n times; only the LAST line counts"; fix "run this script without --check"; fi
  fi
done
[ -z "$DUPES" ] && ok "no duplicate key lines"

section "1. Gemini API key"
echo "  saved now: $(mask "$GEMINI")"
GEMINI_TESTED=0
if [ "$MODE" = setup ]; then
  for try in 1 2 3; do
    read_secret "Paste GEMINI_API_KEY (Enter = keep saved)"
    NEW=$REPLY_VALUE
    [ -z "$NEW" ] && break
    f0=$FAILS; w0=$WARNS
    test_gemini "$NEW"; GEMINI_TESTED=1
    if [ "$GEMINI_RESULT" != bad ]; then GEMINI=$NEW; env_set GEMINI_API_KEY "$NEW"; CHANGED=1; ok "saved"; break; fi
    FAILS=$f0; WARNS=$w0; GEMINI_TESTED=0   # a rejected paste is not saved, so it does not count
    [ $try -lt 3 ] && echo "  Try again (or press Enter to skip)."
  done
fi
if [ -z "$GEMINI" ]; then
  bad "GEMINI_API_KEY is empty: the lyrics plan and the images cannot run"
  fix "run this script again and paste the key"
elif [ $GEMINI_TESTED = 0 ]; then
  test_gemini "$GEMINI"
fi
if [ "$MODE" = setup ] && [ -n "$GEMINI" ] && [ "$GEMINI_RESULT" = ok ] \
   && yes_no "Check billing with one test image (about \$0.07)?"; then
  test_billing "$GEMINI"
fi

section "1b. Free Gemini key for text work (optional)"
FREE=$(env_get GEMINI_FREE_API_KEY)
echo "  saved now: $(mask "$FREE")  (a key from a project WITHOUT billing; plan, timing and checks use it free)"
if [ "$MODE" = setup ]; then
  read_secret "Paste the FREE-tier key (Enter = keep / skip)"
  NEW=$REPLY_VALUE
  if [ -n "$NEW" ]; then
    out=$(gemini "$NEW" "models/$TEXT_MODEL:generateContent" -H 'Content-Type: application/json' \
          -d '{"contents":[{"parts":[{"text":"Reply with the single word OK"}]}]}')
    code=${out##*$'\n'}
    if [ "$code" = 200 ] || [ "$code" = 429 ]; then
      env_set GEMINI_FREE_API_KEY "$NEW"; FREE=$NEW; CHANGED=1; ok "free key saved (text work now costs nothing)"
    else
      warn "that key did not work (HTTP $code): $(api_error <<<"${out%$'\n'*}"); not saved"
    fi
  fi
fi
if [ -n "$FREE" ] && [ "$FREE" = "$GEMINI" ]; then
  warn "the free key is the same as the paid key, so nothing is saved by it"
  fix "aistudio.google.com -> Create API key -> 'Create in new project' (do not add billing to it)"
elif [ -z "$FREE" ]; then
  echo "  not set: text work uses the paid key (a few cents a video). Optional."
fi

section "2. Telegram bot token"
echo "  saved now: $(mask "$TG_TOKEN")${TG_TOKEN:+ (in $TG_FROM)}"
TOKEN_OK=0
if [ "$MODE" = setup ]; then
  for try in 1 2 3; do
    read_secret "Paste TELEGRAM_BOT_TOKEN (Enter = keep saved)"
    NEW=$REPLY_VALUE
    [ -z "$NEW" ] && break
    f0=$FAILS; w0=$WARNS
    if test_token "$NEW"; then
      TG_TOKEN=$NEW; TG_FROM=$ENV_FILE; env_set TELEGRAM_BOT_TOKEN "$NEW"; CHANGED=1; TOKEN_OK=1; ok "saved"; break
    fi
    FAILS=$f0; WARNS=$w0
    [ $try -lt 3 ] && echo "  Try again (or press Enter to skip)."
  done
fi
if [ -z "$TG_TOKEN" ]; then
  bad "TELEGRAM_BOT_TOKEN is empty: no video reviews, no /status"
  fix "run this script again and paste the token from @BotFather"
elif [ $TOKEN_OK = 0 ]; then
  test_token "$TG_TOKEN" && TOKEN_OK=1
fi
if [ $TOKEN_OK = 1 ]; then
  check_webhook "$TG_TOKEN"
  check_other_readers
fi

section "3. Telegram chat id (who may approve videos)"
echo "  saved now: ${TG_CHAT:-(empty)}${TG_CHAT:+ (in $CHAT_FROM)}"
if [ "$MODE" = setup ] && [ $TOKEN_OK = 1 ]; then
  if [ -n "$TG_CHAT" ]; then HINT="keep saved"; else HINT="find it automatically"; fi
  read -rp "  Your numeric chat id (Enter = $HINT): " NEW
  NEW=$(printf '%s' "$NEW" | tr -d ' \r')
  if [ -z "$NEW" ] && [ -z "$TG_CHAT" ]; then
    detect_chat_id "$TG_TOKEN"
    if [ "$DETECTED" = "-" ]; then
      :   # already reported above
    elif [ -n "$DETECTED" ]; then
      echo "  found: chat ${DETECTED%% *} (${DETECTED#* })"
      yes_no "Use this chat?" && NEW=${DETECTED%% *}
    else
      bad "no message found; send /start to @$BOT_NAME and run this script again"
    fi
  fi
  if [ -n "$NEW" ]; then
    if [[ "$NEW" =~ ^-?[0-9]+$ ]]; then
      TG_CHAT=$NEW; CHAT_FROM=$ENV_FILE; env_set TELEGRAM_CHAT_ID "$NEW"; CHANGED=1; ok "saved"
    else
      bad "'$NEW' is not a numeric chat id (send any message to @userinfobot to get yours)"
    fi
  fi
fi
if [ -z "$TG_CHAT" ] && [ "$DETECTED" = "-" ]; then
  :   # the reason was reported above
elif [ -z "$TG_CHAT" ]; then
  bad "TELEGRAM_CHAT_ID is empty"
  fix "run this script again and press Enter at the chat id question to find it automatically"
elif [ $TOKEN_OK = 1 ]; then
  test_chat "$TG_TOKEN" "$TG_CHAT"
fi

if [ "$MODE" = setup ]; then   # one line per key, keeping the value that counts today
  for k in $DUPES; do
    v=$(env_get "$k"); [ -n "$v" ] && { env_set "$k" "$v"; CHANGED=1; }
  done
fi

section "4. Songs"
SONG=$(env_get SONG_PROVIDER); SONG=${SONG:-manual}
if [ "$SONG" = lyria ]; then
  ok "songs are automatic (Lyria): you only Approve or Reject in Telegram"
elif [ "$MODE" = setup ] && yes_no "Songs are manual (you send a Suno MP3). Make them automatic with Lyria (about \$0.08 a song)?"; then
  env_set SONG_PROVIDER lyria; CHANGED=1; ok "songs are now automatic (Lyria)"
else
  warn "songs are manual: every video waits in Telegram for your Suno MP3"
  fix "run this script without --check and answer Y at the songs question"
fi

section "4b. Videos"
VIDEO=$(env_get VIDEO_PROVIDER); VIDEO=${VIDEO:-kenburns}
VEO_MODEL_ID=$(env_get VEO_MODEL); VEO_MODEL_ID=${VEO_MODEL_ID:-veo-3.1-lite-generate-preview}
if [ "$VIDEO" = veo ]; then
  ok "videos are animated: one Veo shot per lyric line"
elif [ "$MODE" = setup ] && yes_no "Videos are still images with camera moves. Animate them with Veo (about \$6 a video)?"; then
  env_set VIDEO_PROVIDER veo; VIDEO=veo; CHANGED=1; ok "videos are now animated with Veo"
else
  warn "videos are still images with camera moves (VIDEO_PROVIDER=$VIDEO)"
  fix "run this script without --check and answer Y at the videos question"
fi
if [ "$VIDEO" = veo ] && [ -n "$GEMINI" ]; then
  out=$(gemini "$GEMINI" "models/$VEO_MODEL_ID"); code=${out##*$'\n'}
  if [ "$code" = 200 ]; then ok "Veo model '$VEO_MODEL_ID' is available to this key"
  else bad "Veo model '$VEO_MODEL_ID' is not available to this key (HTTP $code): $(api_error <<<"${out%$'\n'*}")"
       fix "turn on billing for the key's project (aistudio.google.com), or set VEO_MODEL in $ENV_FILE"; fi
fi

section "5. Backend"
RESTARTED=0
if [ "$MODE" = setup ] && { [ $CHANGED = 1 ] || [ $STOPPED_API = 1 ]; }; then
  [ -n "$BACKED_UP" ] && echo "  old file backed up to $BACKED_UP"
  echo "  restarting toto-api so it loads the keys..."
  db_clear_poll_status
  sudo systemctl restart toto-api; STOPPED_API=0; RESTARTED=1
fi
for _ in $(seq 1 20); do
  [ "$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health/live)" = 200 ] && break
  sleep 1
done
for svc in toto-api toto-web nginx; do
  if systemctl is-active --quiet "$svc"; then ok "$svc running"
  else bad "$svc is not running"; fix "sudo journalctl -u $svc -n 50 --no-pager"; fi
done
code=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health/live)
if [ "$code" = 200 ]; then ok "backend answers"; else bad "backend does not answer (HTTP $code)"; fi

if [ -n "$TG_TOKEN" ] && [ -n "$TG_CHAT" ]; then
  # written by the backend's Telegram thread: "ok", or why Telegram refused it
  status=$(db_get tg_poll_status)
  if [ $RESTARTED = 1 ]; then
    echo "  waiting for the backend to reach Telegram (up to 40 s)..."
    for _ in $(seq 1 20); do status=$(db_get tg_poll_status); [ -n "$status" ] && break; sleep 2; done
  fi
  case "$status" in
    ok)             ok "backend is reading the bot" ;;
    "")             warn "backend has not reported Telegram yet (code older than this script?)"
                    fix "bash $APP/deploy/lightsail/deploy.sh, then: bash $APP/deploy/lightsail/setup_keys.sh --check" ;;
    "not configured") bad "backend does not see the Telegram keys"; fix "sudo systemctl restart toto-api" ;;
    *)              bad "backend cannot read the bot: $status" ;;
  esac
fi

section "6. Website, domain, YouTube, live"
code=$(curl -s -o /dev/null -w '%{http_code}' --max-time 15 --resolve "$DOMAIN:443:127.0.0.1" "https://$DOMAIN/")
if [ "$code" = 200 ]; then ok "https://$DOMAIN works on this server (certificate valid)"
else bad "https://$DOMAIN gives HTTP $code on this server"; fix "bash $APP/deploy/lightsail/deploy.sh"; fi
MY_IP=$(curl -4 -s --max-time 10 https://checkip.amazonaws.com || true)
DNS_IP=$(getent ahostsv4 "$DOMAIN" | awk 'NR==1{print $1}')
if [ -n "$MY_IP" ] && [ "$MY_IP" = "$DNS_IP" ]; then ok "$DOMAIN points to this server ($MY_IP)"
else bad "$DOMAIN points to '${DNS_IP:-nothing}', this server is '${MY_IP:-unknown}'"
     fix "GoDaddy -> DNS -> A record '@' -> $MY_IP"; fi
SAVED_IP=$(db_get SERVER_IP)
if [ -n "$MY_IP" ] && [ "$SAVED_IP" = "$MY_IP" ]; then ok "Admin Settings server IP is $SAVED_IP"
else warn "Admin Settings server IP is '${SAVED_IP:-empty}'"; fix "dashboard -> Admin Settings -> Server IP: ${MY_IP:-your static IP}"; fi
LEGACY_TOKEN_COUNT=0
if [ -d "$APP/tokens" ]; then
  LEGACY_TOKEN_COUNT=$(find "$APP/tokens" -maxdepth 1 -type f -name 'token_*.json' | wc -l | tr -d '[:space:]')
fi
if [ -f "$APP/token.json" ] || [ "$LEGACY_TOKEN_COUNT" = 1 ]; then
  ok "YouTube shared channel token available (canonical or unambiguous legacy token)"
else warn "YouTube shared channel token not uploaded yet"
     fix "PC: python toto/scripts/youtube_authorise.py client_secret.json, then dashboard -> YouTube & Sync"; fi
free=$(df -BG --output=avail "$APP" | tail -1 | tr -dc 0-9)
if [ "${free:-0}" -gt 5 ]; then ok "disk: ${free} GB free"; else bad "disk: only ${free:-?} GB free"; fi
if [ -f /etc/systemd/system/toto-live.service ]; then
  if systemctl is-active --quiet toto-live; then ok "24/7 live stream is sending to YouTube"
  else warn "24/7 live stream is installed but stopped"; fix "bash $APP/deploy/lightsail/live_stream.sh status"; fi
fi
if [ -f /var/run/reboot-required ]; then
  warn "Ubuntu wants a reboot to finish security updates"
  fix "sudo reboot   (the site and bot start again by themselves in about a minute)"
fi

printf '\n%s== Result: %d failed, %d warnings ==%s\n' "$B" "$FAILS" "$WARNS" "$N"
if [ $FAILS = 0 ] && { [ -f "$APP/token.json" ] || [ "$LEGACY_TOKEN_COUNT" = 1 ]; }; then
  echo "Next: in Telegram send /status to @${BOT_NAME:-your bot}, then /resume to start Autopilot."
elif [ $FAILS = 0 ]; then
  echo "Next: send /status to @${BOT_NAME:-your bot} now. Upload the YouTube token first, then send /resume."
else
  echo "Fix the FAIL lines above, then check again: bash $APP/deploy/lightsail/setup_keys.sh --check"
fi
exit $(( FAILS > 0 ))
