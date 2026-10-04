#!/usr/bin/env bash
# Toto & Mimi — connect the Facebook Page and its Instagram account (one time).
# After this, every Short is also posted as an Instagram Reel and a Facebook Reel,
# at the same time as its YouTube Short.
#
#   bash /srv/toto/app/toto/deploy/lightsail/setup_meta.sh
#
# It asks for three things from developers.facebook.com (your Meta app):
#   1. App ID          App settings → Basic
#   2. App Secret      App settings → Basic → Show
#   3. A user token    Tools → Graph API Explorer → Generate Access Token
# The short-lived user token is turned into the Page's long-lived token here;
# secrets are hidden while you paste and are only written to /etc/toto.env.
set -uo pipefail

ENV_FILE=${TOTO_ENV_FILE:-/etc/toto.env}
APP=${TOTO_APP:-/srv/toto/app/toto}
PY=${TOTO_PY:-/srv/toto/venv/bin/python}
export PYTHONPATH="$APP:$(dirname "$APP")"

G=$'\033[32m'; R=$'\033[31m'; Y=$'\033[33m'; B=$'\033[1m'; N=$'\033[0m'
ok()   { printf '  %s[ OK ]%s %s\n' "$G" "$N" "$*"; }
bad()  { printf '  %s[FAIL]%s %s\n' "$R" "$N" "$*"; }
warn() { printf '  %s[WARN]%s %s\n' "$Y" "$N" "$*"; }

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as the ubuntu user (without sudo); it calls sudo itself."; exit 1
fi
if ! sudo test -f "$ENV_FILE"; then
  echo "$ENV_FILE not found. Run deploy.sh first."; exit 1
fi

BACKED_UP=""
env_set() {  # env_set KEY VALUE : replace the key's line, keep everything else
  if [ -z "$BACKED_UP" ]; then
    BACKED_UP="$ENV_FILE.bak-$(date +%Y%m%d-%H%M%S)"
    sudo cp -p "$ENV_FILE" "$BACKED_UP"
  fi
  local new
  new=$(sudo cat "$ENV_FILE" | K="$1" V="$2" python3 -c '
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
clean() { printf '%s' "$1" | tr -d '\r\n' | sed -e 's/^[[:space:]]*//' -e 's/[[:space:]]*$//' \
                                               -e 's/^["'\'']//' -e 's/["'\'']$//'; }

printf '\n%s== Facebook Page + Instagram ==%s\n' "$B" "$N"
read -rp  "  App ID: " APP_ID; APP_ID=$(clean "$APP_ID")
read -rsp "  App Secret (hidden): " APP_SECRET; echo; APP_SECRET=$(clean "$APP_SECRET")
read -rsp "  User access token from Graph API Explorer (hidden): " USER_TOKEN; echo
USER_TOKEN=$(clean "$USER_TOKEN")
if [ -z "$APP_ID" ] || [ -z "$APP_SECRET" ] || [ -z "$USER_TOKEN" ]; then
  bad "All three are needed. Nothing was changed."; exit 1
fi
echo "         (received a ${#USER_TOKEN}-character token)"

RESULT=$(cd "$APP" && META_APP_ID="$APP_ID" META_APP_SECRET="$APP_SECRET" META_USER_TOKEN="$USER_TOKEN" \
         "$PY" -m app.social exchange)
FIELD() {  # the JSON is the last line (anything printed while importing comes before it)
  printf '%s\n' "$RESULT" | tail -n 1 | python3 -c "import json, sys
try:
    print(json.loads(sys.stdin.read() or '{}').get('$1', ''))
except ValueError:
    print('could not read the answer' if '$1' == 'error' else '')"; }
ERR=$(FIELD error)
if [ -n "$ERR" ]; then
  bad "$ERR"
  echo "         Nothing was changed. Generate a new token in Graph API Explorer and run this again."
  exit 1
fi
PAGE_ID=$(FIELD page_id); PAGE_NAME=$(FIELD page_name); PAGE_TOKEN=$(FIELD page_token)
IG_ID=$(FIELD ig_id); IG_USER=$(FIELD ig_username)
ok "Facebook Page: $PAGE_NAME"
env_set META_PAGE_ID "$PAGE_ID"
env_set META_PAGE_TOKEN "$PAGE_TOKEN"
env_set IG_APP_ID "$APP_ID"
env_set IG_APP_SECRET "$APP_SECRET"
if [ -n "$IG_ID" ]; then
  ok "Instagram: @$IG_USER"
  env_set IG_USER_ID_TE "$IG_ID"
else
  warn "No Instagram account is linked to this Page yet, so only Facebook is connected."
  echo "         Fix: Facebook Page → Settings → Linked accounts → Instagram → Connect, then run this again."
fi

read -rp "  Your YouTube channel link for Reel captions (Enter to skip): " YT_URL
YT_URL=$(clean "$YT_URL")
[ -n "$YT_URL" ] && env_set YOUTUBE_CHANNEL_URL "$YT_URL"

sudo systemctl restart toto-api
ok "saved to $ENV_FILE (backup: $BACKED_UP) and the backend restarted"

printf '\n%s== Live check (read-only, free) ==%s\n' "$B" "$N"
sudo cat "$ENV_FILE" | (cd "$APP" && "$PY" -c '
import os, runpy, sys
for line in sys.stdin.read().splitlines():
    if "=" in line and not line.lstrip().startswith("#"):
        k, v = line.split("=", 1)
        os.environ[k.strip()] = v.strip().strip("\"'"'"'")
sys.argv = ["app.social", "check"]
runpy.run_module("app.social", run_name="__main__")')
echo
echo "Done. From now on each Short is also posted as a Reel at its YouTube Short time;"
echo "Telegram tells you every post (📱) or why one failed (❌)."
