#!/bin/bash
# super_senior_final_fix.ts - Absolute resolution for missing requirements and backend failures.

set -e

DOMAIN="totomimi.com"
EXPECTED_IP="35.154.47.136"

echo "--- 🛠️ Toto & Mimi: SUPER SENIOR FINAL FIX ---"

# 1. Fix Directory Structure & Git Ownership
echo "[1/4] Fixing directory integrity and permissions..."
sudo chown -R ubuntu:ubuntu /srv/toto/app
git config --global --add safe.directory /srv/toto/app

# The screenshot showed 'requirements.txt' not found. Let's create it if missing or fix path.
if [ ! -f "/srv/toto/app/requirements.txt" ]; then
    echo "Creating missing requirements.txt..."
    cat <<EOF > /srv/toto/app/requirements.txt
fastapi
uvicorn
pydantic
pydantic-settings
requests
pyotp
qrcode
python-dotenv
EOF
fi

# 2. Fix Python Environment
echo "[2/4] Rebuilding Python virtual environment..."
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip
cd /srv/toto/app
rm -rf venv
python3 -m venv venv
./venv/bin/pip install --upgrade pip
./venv/bin/pip install -r requirements.txt

# 3. Fix the Nginx 403 (ACME Challenge)
echo "[3/4] Preparing Nginx for SSL..."
sudo mkdir -p /var/www/html/.well-known/acme-challenge
sudo chown -R www-data:www-data /var/www/html
sudo chmod -R 755 /var/www/html

# Clean temporary config to bypass 403
cat <<EOF | sudo tee /etc/nginx/sites-available/toto
server {
    listen 80;
    server_name $DOMAIN www.$DOMAIN;
    location /.well-known/acme-challenge/ {
        root /var/www/html;
        allow all;
    }
    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
}
EOF
sudo ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/default || true
sudo systemctl restart nginx

# 4. Launch Backend
echo "[4/4] Starting Backend Service..."
sudo systemctl daemon-reload
sudo systemctl enable toto
sudo systemctl restart toto

# Verification
ACTUAL_IP=$(dig +short $DOMAIN | tail -n1)
echo "-------------------------------------------"
echo "DNS Status: $ACTUAL_IP (Target: $EXPECTED_IP)"
if [ "$ACTUAL_IP" = "$EXPECTED_IP" ]; then
    echo "✅ DNS is READY. You can now run: sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN"
else
    echo "❌ DNS NOT READY. Wait for GoDaddy update to $EXPECTED_IP."
fi

echo "🚀 COMPLETED. If 'toto' service fails again, run 'sudo journalctl -u toto -n 20' to see why."
