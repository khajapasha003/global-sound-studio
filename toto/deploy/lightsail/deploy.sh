#!/usr/bin/env bash
# Toto & Mimi — one-command deploy for AWS Lightsail (Ubuntu 24.04).
#
# First time (on the server, as the `ubuntu` user):
#   git clone https://github.com/khajapasha003/global-sound-studio.git /srv/toto/app
#   bash /srv/toto/app/toto/deploy/lightsail/deploy.sh
#
# Every later update: run the same deploy.sh again. It is safe to re-run.
#
# Layout on the server:
#   /srv/toto/app     this repo
#   /srv/toto/venv    Python virtualenv for the backend
#   /etc/toto.env     backend secrets      (created on first run, edit it)
#   /etc/toto-web.env website secrets      (created on first run, edit it)
#   nginx :80/:443 -> website on 127.0.0.1:3000, /api/* -> backend on 127.0.0.1:8000
set -euo pipefail

DOMAIN="${DOMAIN:-totomimi.com}"
APP_DIR=/srv/toto/app
VENV=/srv/toto/venv
HERE="$APP_DIR/toto/deploy/lightsail"

step() { printf '\n\033[1;34m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!!  %s\033[0m\n' "$*"; }

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as the ubuntu user (not with sudo); it calls sudo itself."
  exit 1
fi

step "1/9 System packages"
sudo apt-get update -y
sudo DEBIAN_FRONTEND=noninteractive apt-get install -y \
  nginx python3-venv python3-pip python3-dev build-essential ffmpeg git sqlite3 curl \
  certbot python3-certbot-nginx libsndfile1
# The website build needs Node 20.19+; Ubuntu's own nodejs is too old.
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 22 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | sudo -E bash -
  sudo apt-get install -y nodejs
fi
node --version

step "2/9 Swap (keeps builds and video renders from running out of memory)"
if ! swapon --show | grep -q /swapfile; then
  sudo fallocate -l 2G /swapfile
  sudo chmod 600 /swapfile
  sudo mkswap /swapfile
  sudo swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' | sudo tee -a /etc/fstab >/dev/null
fi

step "3/9 Code"
sudo mkdir -p /srv/toto
sudo chown ubuntu:ubuntu /srv/toto
# 24/7 live stream: copy MP4s here from your PC (see live_stream.sh)
mkdir -p /srv/toto/live/inbox
if [ ! -d "$APP_DIR/.git" ]; then
  git clone https://github.com/khajapasha003/global-sound-studio.git "$APP_DIR"
fi
cd "$APP_DIR"
git fetch origin main
git checkout main
git pull --ff-only origin main
git rev-parse --short HEAD

step "4/9 Secrets files"
if [ ! -f /etc/toto.env ]; then
  sudo install -m 600 -o ubuntu -g ubuntu /dev/null /etc/toto.env
  echo "APP_ENV=prod" > /etc/toto.env
  echo "Created /etc/toto.env"
fi
# Add any setting the app reads that the file doesn't have yet (never overwrites).
add_env() { grep -q "^$1=" /etc/toto.env || echo "$1=$2" >> /etc/toto.env; }
add_env APP_ENV prod
add_env AUTH_LOG_SECRET "$(openssl rand -hex 32)"
# Telegram: daily approvals, alerts and password-reset codes
add_env TELEGRAM_BOT_TOKEN ""
add_env TELEGRAM_CHAT_ID ""
# AI providers (Gemini is the low-cost default)
add_env GEMINI_API_KEY ""
add_env ANTHROPIC_API_KEY ""
add_env SUNO_API_KEY ""
add_env LEONARDO_API_KEY ""
add_env KLING_ACCESS_KEY ""
add_env KLING_SECRET_KEY ""
# YouTube stats
add_env YOUTUBE_API_KEY ""
# Optional email alerts
add_env SMTP_HOST ""
add_env SMTP_PORT 587
add_env SMTP_USER ""
add_env SMTP_PASS ""
add_env ALERT_EMAIL_TO ""
if [ ! -f /etc/toto-web.env ]; then
  sudo install -m 600 -o ubuntu -g ubuntu /dev/null /etc/toto-web.env
  cat > /etc/toto-web.env <<EOF
SITE_URL=https://$DOMAIN
# Supabase service-role key (Supabase -> Project Settings -> API). Needed by the
# DNS Status tab and the Stripe webhook; the rest of the site works without it.
SUPABASE_SERVICE_ROLE_KEY=
# Stripe. Without STRIPE_SECRET_KEY the Buy buttons go to a test checkout page.
STRIPE_SECRET_KEY=
STRIPE_WEBHOOK_SECRET=
EOF
  echo "Created /etc/toto-web.env"
fi

step "5/9 Backend (Python)"
[ -d "$VENV" ] || python3 -m venv "$VENV"
"$VENV/bin/pip" install --upgrade pip wheel
"$VENV/bin/pip" install -r toto/requirements.txt
PYTHONPATH="$APP_DIR/toto:$APP_DIR" "$VENV/bin/python" -c "from app import db, auth; db.init(); auth.init()"

step "6/9 Website (Node build)"
npm install --no-audit --no-fund
NITRO_PRESET=node-server npx vite build
test -f .output/server/index.mjs

step "7/9 Services"
sudo cp "$HERE/toto-api.service" /etc/systemd/system/toto-api.service
sudo cp "$HERE/toto-web.service" /etc/systemd/system/toto-web.service
# keep the live-stream units current once live_stream.sh setup has installed them
# (the running stream is not restarted here; it picks changes up at its next restart)
if [ -f /etc/systemd/system/toto-live.service ]; then
  for u in toto-live.service toto-live-refresh.service toto-live-refresh.timer; do
    sudo cp "$HERE/$u" "/etc/systemd/system/$u"
  done
fi
# Older guides installed the backend as `toto`; make sure it isn't also holding port 8000.
if systemctl list-unit-files toto.service >/dev/null 2>&1 && systemctl is-enabled toto.service >/dev/null 2>&1; then
  sudo systemctl disable --now toto.service || true
fi
sudo systemctl daemon-reload
sudo systemctl enable toto-api toto-web
sudo systemctl restart toto-api toto-web

step "8/9 nginx + HTTPS"
write_nginx() {  # $1 = http | https
  sudo cp "$HERE/nginx-$1.conf" /etc/nginx/sites-available/toto
  sudo sed -i "s/__DOMAIN__/$DOMAIN/g" /etc/nginx/sites-available/toto
  sudo ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/toto
  sudo rm -f /etc/nginx/sites-enabled/default
  sudo nginx -t
  sudo systemctl reload nginx || sudo systemctl restart nginx
}
if sudo test -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem"; then
  write_nginx https
else
  write_nginx http
  MY_IP=$(curl -4 -s https://checkip.amazonaws.com || true)
  DNS_IP=$(getent ahostsv4 "$DOMAIN" | awk 'NR==1{print $1}')
  if [ -n "$MY_IP" ] && [ "$MY_IP" = "$DNS_IP" ]; then
    sudo certbot certonly --webroot -w /var/www/html -d "$DOMAIN" -d "www.$DOMAIN" \
      --non-interactive --agree-tos --register-unsafely-without-email
    write_nginx https
  else
    warn "$DOMAIN points to '${DNS_IP:-nothing}', this server is '$MY_IP'."
    warn "Skipping HTTPS for now. Fix the GoDaddy A record, wait for DNS, then re-run this script."
  fi
fi

step "9/9 Health check"
sleep 3
for svc in toto-api toto-web; do
  if systemctl is-active --quiet "$svc"; then echo "$svc: running"; else warn "$svc is NOT running — see: journalctl -u $svc -n 50"; fi
done
echo "website: HTTP $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/)"
echo "backend: HTTP $(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health/live)"

cat <<EOF

Done. Open https://$DOMAIN (or http://$DOMAIN if HTTPS was skipped).

First time only — create your dashboard login:
  cd $APP_DIR/toto && sudo -u ubuntu env PYTHONPATH=$APP_DIR/toto:$APP_DIR TOTO_DB=$APP_DIR/toto/totomimi.db $VENV/bin/python -m app.auth create-admin you@example.com
Then enter the keys (asks for each one, tests it, saves it, restarts the backend):
  bash $HERE/setup_keys.sh
Check everything later, without changing anything:
  bash $HERE/setup_keys.sh --check
The dashboard's "Setup Checklist" tab shows which keys are still missing.
EOF
