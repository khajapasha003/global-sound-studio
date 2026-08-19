#!/bin/bash
# Script to be run on the Lightsail instance to fix repo connectivity
set -e

echo "--- Repairing Git Repository Connectivity ---"

cd /srv/toto/app

# Remove existing origin to avoid "already exists" errors
if git remote | grep -q 'origin'; then
    git remote remove origin
fi

echo "Adding origin https://github.com/khajapasha003/TotoAndMimi.git"
git remote add origin https://github.com/khajapasha003/TotoAndMimi.git

# Fetch latest main explicitly
echo "Fetching from GitHub..."
git fetch origin main

# Force local branch to match origin
git checkout -B main origin/main
git reset --hard origin/main

echo "Repository repaired and synchronized with github.com/khajapasha003/TotoAndMimi main branch."
