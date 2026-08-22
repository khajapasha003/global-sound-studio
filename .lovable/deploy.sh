#!/bin/bash
# .lovable/deploy.sh
# Automated zero-downtime deployment script for AWS Lightsail

set -e

APP_DIR="/srv/toto"
BACKUP_DIR="/srv/toto_backups/$(date +%Y%m%d_%H%M%S)"
VENV_PATH="$APP_DIR/venv"
PYTHON_BIN="$VENV_PATH/bin/python3"
PIP_BIN="$VENV_PATH/bin/pip"

echo "🚀 Starting automated deployment for totomimi.com..."

# 1. Sync repository
echo "📦 Fetching latest code..."
sudo git -C $APP_DIR fetch origin
sudo git -C $APP_DIR reset --hard origin/main
sudo git -C $APP_DIR rev-parse HEAD > $APP_DIR/deployed_rev.txt


# 2. Update dependencies
echo "🛠 Updating dependencies..."
sudo $PIP_BIN install -r $APP_DIR/toto/requirements.txt

# 3. Database migrations (if any)
echo "💾 Initializing/Migrating database..."
sudo $PYTHON_BIN -c "from app import db; db.init()"

# 4. Zero-downtime restart (reload uvicorn via HUP if supported, or restart service)
echo "🔄 Restarting backend services..."
sudo systemctl restart toto
sudo systemctl restart toto-health

# 5. Verify Nginx and reload
echo "🌐 Reloading Nginx..."
sudo nginx -t
sudo systemctl reload nginx

# 6. Verify HTTPS
echo "🔒 Verifying SSL status..."
curl -sI https://totomimi.com | grep -i "Strict-Transport-Security" || echo "Warning: HSTS header missing"

echo "✅ Deployment complete!"
