#!/usr/bin/env bash
# Nightly SQLite backup (cron from full_deploy.sh). Consistent even while the API
# is writing, gzip, 14 days kept. YouTube tokens are copied too: they are the one
# thing that cannot be regenerated without a browser.
set -euo pipefail
DB=/srv/toto/data/totomimi.db
DEST=/srv/toto/backups
DAY=$(date +%F)
mkdir -p "$DEST"
sqlite3 "$DB" ".backup '$DEST/totomimi-$DAY.db'"
gzip -f "$DEST/totomimi-$DAY.db"
if [ -d /srv/toto/app/toto/tokens ]; then
  tar -czf "$DEST/tokens-$DAY.tgz" -C /srv/toto/app/toto tokens
  chmod 600 "$DEST/tokens-$DAY.tgz"
fi
find "$DEST" -name 'totomimi-*.db.gz' -mtime +14 -delete
find "$DEST" -name 'tokens-*.tgz' -mtime +14 -delete
echo "$(date -Is) backup ok: $DEST/totomimi-$DAY.db.gz"
