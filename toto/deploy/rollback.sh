#!/bin/bash
# Rollback script for Toto & Mimi
# Usage: ./rollback.sh [backup_db_path] [backup_env_path]

set -e

BACKUP_DB=$1
BACKUP_ENV=$2
APP_DIR="/srv/toto/app"
DB_PATH="$APP_DIR/toto.db"
ENV_PATH="/etc/toto.env"

echo "--- Starting Emergency Rollback ---"

if [ -z "$BACKUP_DB" ]; then
    # Auto-find latest backup if not provided
    BACKUP_DB=$(ls -t /srv/toto/backups/toto_*.db | head -n 1)
    echo "Found latest DB backup: $BACKUP_DB"
fi

if [ -z "$BACKUP_ENV" ]; then
    BACKUP_ENV=$(ls -t /srv/toto/backups/toto_*.env | head -n 1)
    echo "Found latest ENV backup: $BACKUP_ENV"
fi

# 1. Stop service
echo "🛑 Stopping service..."
sudo systemctl stop toto

# 2. Restore Database
if [ -f "$BACKUP_DB" ]; then
    echo "🔄 Restoring database..."
    cp "$BACKUP_DB" "$DB_PATH"
else
    echo "❌ DB Backup not found!"
    exit 1
fi

# 3. Restore Config
if [ -f "$BACKUP_ENV" ]; then
    echo "🔄 Restoring configuration..."
    cp "$BACKUP_ENV" "$ENV_PATH"
fi

# 4. Git Rollback (Reset to previous commit)
echo "⏪ Rolling back code to previous commit..."
cd $APP_DIR
sudo -u toto git reset --hard HEAD~1

# 5. Start service
echo "🚀 Restarting service..."
sudo systemctl start toto

# 6. Verify
sleep 3
python3 verify_live.py

echo "--- Rollback Complete ---"
