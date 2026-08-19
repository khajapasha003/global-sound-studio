#!/bin/bash
# Database and Config Backup Script

set -e

BACKUP_DIR="/srv/toto/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_PATH="/srv/toto/app/toto.db"
ENV_PATH="/etc/toto.env"

mkdir -p "$BACKUP_DIR"

echo "--- Starting Backup $TIMESTAMP ---"

# 1. SQLite Backup (Safe copy via .backup command)
if [ -f "$DB_PATH" ]; then
    sqlite3 "$DB_PATH" ".backup '$BACKUP_DIR/toto_$TIMESTAMP.db'"
    echo "✅ Database backed up to $BACKUP_DIR/toto_$TIMESTAMP.db"
else
    echo "⚠️ Database not found at $DB_PATH"
fi

# 2. Config Backup
if [ -f "$ENV_PATH" ]; then
    cp "$ENV_PATH" "$BACKUP_DIR/toto_$TIMESTAMP.env"
    echo "✅ Env file backed up to $BACKUP_DIR/toto_$TIMESTAMP.env"
fi

# 3. Cleanup old backups (keep last 7 days)
find "$BACKUP_DIR" -type f -mtime +7 -delete
echo "✅ Old backups cleaned up."

echo "--- Backup Complete ---"
