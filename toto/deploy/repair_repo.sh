#!/bin/bash
# Script to be run on the Lightsail instance to fix repo connectivity
set -e

echo "--- Repairing Git Repository Connectivity ---"

cd /srv/toto/app

# Check if .git exists, if not re-clone or initialize
if [ ! -d ".git" ]; then
    echo "Repository not found at /srv/toto/app. Initializing..."
    git init
    git remote add origin https://github.com/khajapasha003/TotoAndMimi.git
else
    echo "Updating existing origin to github.com/khajapasha003/TotoAndMimi"
    git remote set-url origin https://github.com/khajapasha003/TotoAndMimi.git
fi

# Fetch latest
git fetch origin main

# Reset to origin main
git reset --hard origin/main

echo "Repository repaired and synchronized with github.com/khajapasha003/TotoAndMimi main branch."
