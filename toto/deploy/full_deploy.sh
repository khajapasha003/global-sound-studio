#!/usr/bin/env bash
# Toto & Mimi - one-command install / update for AWS Lightsail (Ubuntu 24.04).
#
#   cd /srv/toto/app && sudo bash toto/deploy/full_deploy.sh
#
# Safe to run again after every `git pull`: each step checks before it acts.
# Layout it creates:
#   /srv/toto/app        this git repo (website + toto/ backend)
#   /srv/toto/venv       Python environment for the backend
#   /srv/toto/toto.env   secrets (API keys) - never in git, chmod 600
#   /srv/toto/data       SQLite database
#   /srv/toto/backups    nightly database backups (14 kept)
set -euo pipefail

DOMAIN="${DOMAIN:-totomimi.com}"
CERT_EMAIL="${CERT_EMAIL:-}"
APP_USER="${SUDO_USER:-ubuntu}"
BASE=/srv/toto
APP=$BASE/app
VENV=$BASE/venv
ENV_FILE=$BASE/toto.env
DB=$BASE/data/totomimi.db

say() { printf '\n\033[1;32m==> %s\033[0m\n' "$*"; }
warn() { printf '\033[1;33m!!  %s\033[0m\n' "$*"; }

[ "$(id -u)" -eq 0 ] || { echo "Run with sudo: sudo bash toto/deploy/full_deploy.sh"; exit 1; }
[ -f "$APP/toto/app/server.py" ] || { echo "Clone the repo to $APP first (see docs/GO_LIVE_TELUGU.md)"; exit 1; }
as_app() { sudo -u "$APP_USER" -H "$@"; }

say "1/10 System packages"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q python3-venv python3-dev build-essential nginx certbot python3-certbot-nginx \
    sqlite3 ffmpeg git curl ca-certificates libsndfile1 fonts-dejavu-core
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y -q nodejs
fi
echo "node $(node -v), python $(python3 -V | cut -d' ' -f2), $(ffmpeg -version | head -1 | cut -d' ' -f1-3)"

say "2/10 Swap (video assembly needs headroom on a 4 GB box)"
if ! swapon --show | grep -q .; then
  fallocate -l 4G /swapfile && chmod 600 /swapfile && mkswap /swapfile && swapon /swapfile
  grep -q '/swapfile' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
else
  echo "swap already on"
fi

say "3/10 Folders"
mkdir -p $BASE/data $BASE/backups
chown -R "$APP_USER":"$APP_USER" $BASE

say "4/10 Secrets file ($ENV_FILE)"
if [ ! -f "$ENV_FILE" ]; then
  cp "$APP/toto/deploy/toto.env.example" "$ENV_FILE"
  sed -i "s|^AUTH_LOG_SECRET=.*|AUTH_LOG_SECRET=$(openssl rand -hex 32)|" "$ENV_FILE"
  warn "Created $ENV_FILE. Put your API keys in it:  nano $ENV_FILE  then run this script again."
fi
chown "$APP_USER":"$APP_USER" "$ENV_FILE"
chmod 600 "$ENV_FILE"

say "5/10 Python backend"
[ -x "$VENV/bin/python" ] || as_app python3 -m venv "$VENV"
as_app "$VENV/bin/pip" install -q --upgrade pip
as_app "$VENV/bin/pip" install -q -r "$APP/toto/requirements.txt"
as_app env TOTO_DB="$DB" bash -c "cd $APP/toto && $VENV/bin/python -c 'from app import auth; auth.init()'"

say "6/10 Website build (Node server)"
as_app bash -c "cd $APP && npm install --no-audit --no-fund --no-package-lock --loglevel=error && npm run build:server"

say "7/10 Services"
cp "$APP/toto/deploy/toto.service" /etc/systemd/system/toto.service
cp "$APP/toto/deploy/toto-web.service" /etc/systemd/system/toto-web.service
sed -i "s/^User=.*/User=$APP_USER/" /etc/systemd/system/toto.service /etc/systemd/system/toto-web.service
systemctl daemon-reload
systemctl enable toto toto-web >/dev/null
systemctl restart toto toto-web

say "8/10 nginx"
cp "$APP/toto/deploy/nginx-toto.conf" /etc/nginx/sites-available/toto
if [ -d "/etc/letsencrypt/live/$DOMAIN" ]; then
  # certificate already issued: let certbot re-add its ssl lines to the fresh copy
  certbot install --nginx -n --cert-name "$DOMAIN" -d "$DOMAIN" -d "www.$DOMAIN" --redirect >/dev/null || true
fi
ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/toto
rm -f /etc/nginx/sites-enabled/default
nginx -t
systemctl reload nginx

say "9/10 HTTPS certificate"
PUBLIC_IP=$(curl -fs https://checkip.amazonaws.com || true)
DNS_IP=$(getent ahostsv4 "$DOMAIN" | awk 'NR==1{print $1}' || true)
if [ -d "/etc/letsencrypt/live/$DOMAIN" ]; then
  echo "certificate present (auto-renews via certbot.timer)"
elif [ -n "$PUBLIC_IP" ] && [ "$PUBLIC_IP" = "$DNS_IP" ]; then
  if [ -z "$CERT_EMAIL" ]; then
    warn "DNS is ready. Re-run with your email for Let's Encrypt:  sudo CERT_EMAIL=you@gmail.com bash toto/deploy/full_deploy.sh"
  else
    certbot --nginx -n --agree-tos -m "$CERT_EMAIL" -d "$DOMAIN" -d "www.$DOMAIN" --redirect
  fi
else
  warn "$DOMAIN points to '${DNS_IP:-nothing}', this server is '$PUBLIC_IP'. Fix the GoDaddy A record, wait 10-30 min, run again."
fi

say "10/10 Nightly backup + record this deploy"
cat > /etc/cron.d/toto-backup <<CRON
# nightly SQLite backup, 02:30 server time
30 2 * * * $APP_USER /bin/bash $APP/toto/deploy/backup.sh >> $BASE/backups/backup.log 2>&1
CRON
REV=$(as_app git -C "$APP" rev-parse HEAD)
echo "$REV" > $BASE/deployed_rev.txt
chown "$APP_USER":"$APP_USER" $BASE/deployed_rev.txt
as_app sqlite3 "$DB" "INSERT INTO deployments (ts, rev, status) VALUES (strftime('%Y-%m-%dT%H:%M:%S+00:00','now'), '$REV', 'success');"

sleep 3
API=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:8000/api/health/live || true)
WEB=$(curl -s -o /dev/null -w '%{http_code}' http://127.0.0.1:3000/ || true)
echo
echo "API  (127.0.0.1:8000) -> $API   (want 200; logs: journalctl -u toto -n 50)"
echo "Site (127.0.0.1:3000) -> $WEB   (want 200; logs: journalctl -u toto-web -n 50)"
echo
if [ "$(as_app env TOTO_DB="$DB" sqlite3 "$DB" 'SELECT COUNT(*) FROM users')" = "0" ]; then
  echo "Create your admin login:"
  echo "  cd $APP/toto && sudo -u $APP_USER env TOTO_DB=$DB $VENV/bin/python -m app.auth create-admin you@example.com"
fi
echo "Done: https://$DOMAIN"
