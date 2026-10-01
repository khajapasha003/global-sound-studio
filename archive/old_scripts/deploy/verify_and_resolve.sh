#!/bin/bash
# verify_and_resolve.sh - Super Senior Diagnostic & Fix Script
# Focuses on the DNS 403 / ACME challenge failures seen in screenshots.

set -e

DOMAIN="totomimi.com"
EXPECTED_IP="35.154.47.136"

echo "--- 🔍 Toto & Mimi: Super Senior Diagnostic & Resolution ---"

# 1. Ownership & Permissions
echo "[1/5] Fixing ownership and git safety..."
sudo chown -R ubuntu:ubuntu /srv/toto/app
git config --global --add safe.directory /srv/toto/app

# 2. DNS Verification (The Critical Blocker)
echo "[2/5] Checking DNS Resolution..."
ACTUAL_IP=$(dig +short $DOMAIN | tail -n1)
echo "Current $DOMAIN IP: $ACTUAL_IP"
echo "Expected IP: $EXPECTED_IP"

if [ "$ACTUAL_IP" != "$EXPECTED_IP" ]; then
    echo "❌ ERROR: DNS is still pointing to GoDaddy ($ACTUAL_IP)."
    echo "Wait for propagation or check GoDaddy DNS settings."
else
    echo "✅ SUCCESS: DNS is pointing to the correct Lightsail IP."
fi

# 3. Nginx ACME Challenge Preparation
echo "[3/5] Fixing Nginx ACME challenge path..."
sudo mkdir -p /var/www/html/.well-known/acme-challenge
sudo chown -R www-data:www-data /var/www/html

# Create a clean temporary Nginx config for SSL issuance if it's failing
cat <<EOF | sudo tee /etc/nginx/sites-available/toto_temp
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }
    location / {
        return 301 https://\$host\$request_uri;
    }
}
EOF

sudo ln -sf /etc/nginx/sites-available/toto_temp /etc/nginx/sites-enabled/toto
sudo nginx -t && sudo systemctl reload nginx

# 4. Port Conflicts
echo "[4/5] Clearing port 8000 (FastAPI)..."
sudo pkill -9 -f uvicorn || true

# 5. Service Refresh
echo "[5/5] Refreshing systemd..."
sudo systemctl daemon-reload

echo "--- 🚀 NEXT STEPS ---"
echo "1. If DNS was ❌, wait and retry this script."
echo "2. If DNS was ✅, run: sudo bash toto/deploy/verified_deploy.sh"
