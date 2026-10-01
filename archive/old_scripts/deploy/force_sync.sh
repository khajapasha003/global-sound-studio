#!/bin/bash
# Toto & Mimi: Force Reset & Live Sync
# This script forces Git to discard local changes and sync with the latest fixes.

set -e

echo "--- Toto & Mimi: Senior Emergency Sync ---"

# 1. Take control of the directory
sudo chown -R ubuntu:ubuntu /srv/toto/app
cd /srv/toto/app

# 2. Tell Git this directory is safe
git config --global --add safe.directory /srv/toto/app

# 3. FORCE reset the local changes (The user's screenshot showed 'verified_deploy.sh' was modified)
echo "Discarding local conflicts..."
git fetch origin main
git reset --hard origin/main

# 4. Apply all fixes and launch
echo "Launching live deployment..."
chmod +x toto/deploy/*.sh
sudo bash toto/deploy/full_cleanup.sh
sudo bash toto/deploy/verified_deploy.sh

echo "--- SYSTEM RESET COMPLETE ---"
