#!/bin/sh
# /etc/cron.daily/toto-backup   (chmod +x, owned by root)
# Consistent SQLite snapshot even while the dashboard is running, 30-day retention.
set -eu
DB=/srv/toto/app/toto.db
DEST=/srv/toto/backups
DAY=$(date +%F)
mkdir -p "$DEST"
sqlite3 "$DB" ".backup '$DEST/toto-$DAY.db'"
gzip -f "$DEST/toto-$DAY.db"
find "$DEST" -name 'toto-*.db.gz' -mtime +30 -delete
echo "backup ok: $DEST/toto-$DAY.db.gz"
