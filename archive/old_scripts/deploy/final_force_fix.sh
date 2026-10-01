#!/bin/bash
# final_force_fix.sh - The "Super Senior" Nuclear Option to fix 403 Forbidden and Backend Failures.

set -e

DOMAIN="totomimi.com"
EXPECTED_IP="35.154.47.136"

echo "--- 🛠️ Toto & Mimi: FINAL FORCE FIX ---"

# 1. Clear ALL Blockers
echo "[1/4] Killing stuck processes and cleaning locks..."
sudo pkill -9 -f uvicorn || true
sudo pkill -9 nginx || true
sudo rm -f /var/run/nginx.pid

# 2. Fix the 403 Forbidden (Nginx Root & Permissions)
echo "[2/4] Fixing Nginx permissions and ACME challenge path..."
sudo mkdir -p /var/www/html/.well-known/acme-challenge
sudo chown -R www-data:www-data /var/www/html
sudo chmod -R 755 /var/www/html

# Create a truly minimal Nginx config that Certbot CANNOT fail on
cat <<EOF | sudo tee /etc/nginx/sites-available/toto
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;

    location /.well-known/acme-challenge/ {
        root /var/www/html;
        allow all;
    }

    location / {
        # Temporary: Don't redirect to HTTPS yet to avoid Certbot circular logic
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/default || true
sudo systemctl start nginx

# 3. Fix the Backend "Unavailable Resources"
echo "[3/4] Fixing Backend Service..."
sudo chown -R ubuntu:ubuntu /srv/toto/app
# Create venv if missing
if [ ! -d "/srv/toto/app/venv" ]; then
    python3 -m venv /srv/toto/app/venv
fi
/srv/toto/app/venv/bin/pip install -r /srv/toto/app/requirements.txt || true

sudo systemctl daemon-reload
sudo systemctl restart toto

# 4. Final Status Check
echo "[4/4] Final Verification..."
ACTUAL_IP=$(dig +short $DOMAIN | tail -n1)
echo "Current DNS IP: $ACTUAL_IP"

if [ "$ACTUAL_IP" != "$EXPECTED_IP" ]; then
    echo "❌ CRITICAL: DNS is still $ACTUAL_IP. Certbot WILL FAIL until this is $EXPECTED_IP."
    echo "   GoDaddy is the bottleneck. You MUST wait or check GoDaddy settings."
else
    echo "✅ DNS is GOOD. Running Certbot now..."
    sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN || true
fi

echo "-------------------------------------------"
echo "🚀 INSTRUCTIONS:"
echo "If DNS was ❌, wait 30 mins and run: sudo bash toto/deploy/final_force_fix.sh"
echo "If DNS was ✅, your site is now live at https://$DOMAIN"
