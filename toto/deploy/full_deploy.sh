#!/bin/bash
# Master deployment script for Toto & Mimi on Lightsail
set -e

echo "--- Toto & Mimi Full Deployment Starting ---"

# Ensure we are in the right directory
cd /srv/toto/app

# Ensure we have a user 'toto' if the service expects it
if ! id "toto" &>/dev/null; then
    echo "Creating system user 'toto'..."
    sudo useradd -r -s /bin/false toto || true
fi

# 1. Syncing code...
echo "Step 1: Syncing code..."
git fetch origin main || echo "Git fetch failed, but continuing if files exist..."
git reset --hard origin/main || echo "Git reset failed, but continuing..."

# 2. Check for Environment File
echo "Step 2: Checking environment secrets..."
if [ ! -f "toto.env" ]; then
    echo "ERROR: toto.env missing. Create it first using nano toto.env"
    exit 1
fi

# Load env vars for current script if needed, but primarily for the service
sudo cp toto.env /etc/toto.env
sudo chmod 600 /etc/toto.env
sudo chown toto:toto /etc/toto.env

# 3. Setup Python Environment
echo "Step 3: Installing dependencies..."
sudo apt-get update && sudo apt-get install -y python3-venv python3-pip nginx certbot python3-certbot-nginx
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
pip install --upgrade pip
pip install -r toto/requirements.txt

# 4. Setup Systemd (Toto Engine)
echo "Step 4: Configuring services..."
sudo cp toto/deploy/toto.service /etc/systemd/system/toto.service
sudo systemctl daemon-reload
sudo systemctl enable toto
sudo systemctl restart toto

# 5. Activate HTTPS (Nginx + Certbot)
echo "Step 5: Activating HTTPS..."
# Check if nginx config exists
if [ -f "toto/deploy/nginx-toto.conf" ]; then
    sudo cp toto/deploy/nginx-toto.conf /etc/nginx/sites-available/toto
    sudo ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/
    sudo nginx -t && sudo systemctl reload nginx
fi
# Note: User needs to run certbot manually once if not already done
# sudo certbot --nginx -d totomimi.com

echo "--- Deployment Complete! ---"
echo "Next: Create admin account with: source .venv/bin/activate && python3 -m app.auth create-admin"