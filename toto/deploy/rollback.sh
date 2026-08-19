#!/bin/bash
# Revert deployment to the previous state
set -e

echo "--- Toto & Mimi Rollback Starting ---"

cd /srv/toto/app

# 1. Check for git ref to rollback
if [ -z "$1" ]; then
    # Default to HEAD@{1} (the state before the last update)
    TARGET="HEAD@{1}"
else
    TARGET="$1"
fi

echo "Rolling back to $TARGET..."

# 2. Backup current DB just in case
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
cp toto.db "backups/toto_pre_rollback_$TIMESTAMP.db"

# 3. Reset git
git reset --hard "$TARGET"

# 4. Re-install dependencies
source .venv/bin/activate
pip install -r toto/requirements.txt

# 5. Restart services
sudo systemctl restart toto
sudo systemctl reload nginx

echo "Rollback to $TARGET complete."
