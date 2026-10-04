#!/usr/bin/env bash
# Toto & Mimi — one screen that shows why production is (not) moving.
#   bash /srv/toto/app/toto/deploy/lightsail/diagnose.sh
# Read-only: changes nothing. Keys are never printed.
set -uo pipefail
APP=${TOTO_APP:-/srv/toto/app/toto}
ENV_FILE=${TOTO_ENV_FILE:-/etc/toto.env}
B=$'\033[1m'; N=$'\033[0m'
section() { printf '\n%s== %s ==%s\n' "$B" "$*" "$N"; }
env_get() { sudo awk -v k="$1" 'index($0, k "=") == 1 { v = substr($0, length(k) + 2) } END { print v }' "$ENV_FILE"; }
DB=$(env_get TOTO_DB); DB=${DB:-$APP/totomimi.db}
q() {  # read-only query, printed as a small table (python3 only, no sqlite3 tool needed)
  DBF="$DB" SQL="$1" python3 -c '
import os, sqlite3
try:
    c = sqlite3.connect("file:" + os.environ["DBF"] + "?mode=ro", uri=True, timeout=5)
    cur = c.execute(os.environ["SQL"])
    rows = [[("" if v is None else str(v)) for v in r] for r in cur.fetchall()]
    head = [d[0] for d in cur.description]
    if not rows:
        print("(none)")
    else:
        w = [max(len(x) for x in col) for col in zip(head, *rows)]
        for r in [head] + rows:
            print("  ".join(v.ljust(n) for v, n in zip(r, w)).rstrip())
except Exception as e:
    print(f"cannot read the database: {e}")' 2>&1
}

section "Code"
git -C "${APP%/toto}" fetch -q origin main 2>/dev/null
here=$(git -C "${APP%/toto}" rev-parse --short HEAD 2>/dev/null); there=$(git -C "${APP%/toto}" rev-parse --short origin/main 2>/dev/null)
if [ "$here" = "$there" ]; then echo "  up to date ($here)"; else echo "  server $here, GitHub $there  -> run deploy.sh"; fi

section "Services"
for s in toto-api toto-web nginx toto-live; do
  [ -f "/etc/systemd/system/$s.service" ] || [ "$s" != toto-live ] || continue
  printf '  %-9s %s\n' "$s" "$(systemctl is-active "$s" 2>/dev/null)"
done

section "Settings"
printf '  songs: %s   images: %s   gemini key: %s\n' "$(env_get SONG_PROVIDER || true)" \
  "$(env_get IMAGE_PROVIDER || true)" "$( [ -n "$(env_get GEMINI_API_KEY)" ] && echo set || echo MISSING )"
q "SELECT key, value FROM config WHERE key IN ('autopilot_enabled','autopilot_slots','autopilot_max_per_day','tg_poll_status');" | sed 's/^/  /'

section "Spend this month (estimate of the Gemini bill)"
q "SELECT month, kind, ROUND(SUM(units), 1) AS units, ROUND(SUM(usd), 2) AS usd FROM spend
   WHERE month = (SELECT MAX(month) FROM spend) GROUP BY kind ORDER BY usd DESC;" | sed 's/^/  /'
q "SELECT COALESCE(value, '(default 80)') AS monthly_budget_usd FROM config WHERE key='monthly_budget_usd';" | sed 's/^/  /'
for f in voice_profile.json signature.mp4; do
  if [ -f "$APP/output/_brand/$f" ]; then echo "  $f: saved"; else echo "  $f: not yet"; fi
done

section "Videos in production"
q "SELECT id, stage, substr(title,1,40) AS title, publish_at, substr(error,1,80) AS error
   FROM videos WHERE stage NOT IN ('rejected','published') ORDER BY id DESC LIMIT 6;" | sed 's/^/  /'

section "Last jobs"
q "SELECT id, type, video_id AS vid, status, progress AS pct, substr(message,1,70) AS message, updated_at
   FROM jobs ORDER BY id DESC LIMIT 5;" | sed 's/^/  /'

section "Last job log (end)"
log=$(ls -t "$APP"/output/_jobs/*.log 2>/dev/null | head -1)
if [ -n "$log" ]; then echo "  $log"; tail -n 15 "$log" | cut -c1-160 | sed 's/^/  /'; else echo "  no job logs yet"; fi

section "Memory, disk, crashes"
free -m | sed 's/^/  /'
df -h "$APP" | tail -1 | awk '{print "  disk free: " $4 " of " $2}'
oom=$(sudo journalctl -k --since "-3 days" --no-pager 2>/dev/null | grep -iE "out of memory|oom-kill|killed process" | tail -3)
if [ -n "$oom" ]; then echo "  out-of-memory kills (last 3 days):"; echo "$oom" | cut -c1-160 | sed 's/^/    /'
else echo "  no out-of-memory kills in the last 3 days"; fi
echo
