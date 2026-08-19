#!/bin/bash
# Master deployment script for Toto & Mimi on Lightsail

set -e

echo "--- Toto & Mimi Full Deployment Starting ---"

# 1. Repair and Sync Repo
/srv/toto/app/toto/deploy/repair_repo.sh

# 2. Check for YouTube OAuth Secret
if [ ! -f "client_secret.json" ]; then
    echo "WARNING: client_secret.json not found. YouTube uploads will fail."
fi

# 3. Setup Environment
cd /srv/toto/app
if [ ! -d ".venv" ]; then
    python3 -m venv .venv
fi
source .venv/bin/activate
pip install -r toto/requirements.txt

# 4. Initialize DB (SQLite fallback)
python3 -c "from app import db; db.init()"

# 5. Setup Systemd
sudo cp /srv/toto/app/toto/deploy/toto.service /etc/systemd/system/toto.service
sudo systemctl daemon-reload
sudo systemctl enable toto
sudo systemctl restart toto

# 6. Activate HTTPS (Nginx + Certbot)
# This will request SSL for totomimi.com
/srv/toto/app/toto/deploy/activate_https.sh

# 7. Verify Deployment
python3 toto/verify_live.py

echo "--- Deployment Successful ---"

