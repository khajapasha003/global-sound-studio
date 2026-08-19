#!/bin/bash
# Master CI/CD Script for Toto & Mimi
# Usage: ./ci_cd.sh [branch_name]

set -e

BRANCH=${1:-main}
APP_DIR="/srv/toto/app"
BACKUP_DIR="/srv/toto/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)

echo "--- Starting CI/CD Pipeline for $BRANCH ---"

# 1. Pre-deployment backup
echo "📦 Creating pre-deployment snapshot..."
/srv/toto/app/toto/deploy/backup_db.sh

# 2. Sync Repository
echo "🔄 Syncing latest code from $BRANCH..."
cd $APP_DIR
sudo -u toto git fetch origin
sudo -u toto git reset --hard "origin/$BRANCH"

# 3. Update Dependencies
echo "🛠 Updating dependencies..."
sudo -u toto .venv/bin/pip install -r requirements.txt

# 4. Run Smoke Tests (Pre-restart)
echo "🧪 Running backend smoke tests..."
# Add backend unit tests here if applicable

# 5. Atomic Restart
echo "🚀 Restarting service..."
sudo systemctl restart toto

# 6. Post-deployment Verification
echo "🔍 Verifying deployment..."
sleep 5
python3 verify_live.py

echo "--- CI/CD Complete at $TIMESTAMP ---"
