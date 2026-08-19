#!/bin/bash
# Master deployment script for Toto & Mimi on Lightsail

set -e

echo "--- Toto & Mimi Full Deployment Starting ---"

# 1. Repair and Sync Repo
/srv/toto/app/toto/deploy/repair_repo.sh

# 2. Setup Environment
cd /srv/toto/app
source .venv/bin/activate
pip install -r requirements.txt

# 3. Initialize DB
python3 -c "from app import db; db.init()"

# 4. Setup Systemd
sudo cp /srv/toto/app/toto/deploy/toto.service /etc/systemd/system/toto.service
sudo systemctl daemon-reload
sudo systemctl enable toto
sudo systemctl restart toto

# 5. Activate HTTPS (Nginx + Certbot)
/srv/toto/app/toto/deploy/activate_https.sh

# 6. Verify Deployment
python3 verify_live.py

echo "--- Deployment Successful ---"
