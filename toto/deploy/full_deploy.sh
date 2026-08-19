#!/bin/bash
# Master deployment script for Toto & Mimi on Lightsail
set -e

echo "--- Toto & Mimi Full Deployment Starting ---"

# Ensure we are in the right directory
cd /srv/toto/app

# 1. Repair and Sync Repo
echo "Step 1: Syncing code..."
bash toto/deploy/repair_repo.sh

# 2. Check for Environment File
echo "Step 2: Checking environment secrets..."
if [ ! -f "toto.env" ]; then
    if [ -f "toto.env.template" ]; then
        cp toto.env.template toto.env
        echo "WARNING: Created toto.env from template. You MUST edit it with real keys!"
    else
        echo "ERROR: toto.env missing. Please create it first."
        exit 1
    fi
fi

# 3. Setup Python Environment
echo "Step 3: Installing dependencies..."
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
pip install -r toto/requirements.txt

# 4. Setup Systemd (Toto Engine)
echo "Step 4: Configuring services..."
sudo cp toto/deploy/toto.service /etc/systemd/system/toto.service
sudo systemctl daemon-reload
sudo systemctl enable toto
sudo systemctl restart toto

# 5. Activate HTTPS (Nginx + Certbot)
echo "Step 5: Activating HTTPS..."
bash toto/deploy/activate_https.sh

# 6. Verify Deployment
echo "Step 6: Running health checks..."
python3 toto/verify_live.py

echo "--- Deployment Successful! ---"

