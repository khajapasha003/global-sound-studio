#!/bin/bash
# next_todos.sh - Final checklist and automated validation
# Use this to verify the environment is ready for the live site.

set -e

DOMAIN="totomimi.com"
EXPECTED_IP="35.154.47.136"

echo "--- 📋 Toto & Mimi: Next TODOs Checklist ---"

# 1. Environment Status
echo "[1/4] Checking System Status..."
if systemctl is-active --quiet nginx; then
    echo "✅ Nginx is running"
else
    echo "❌ Nginx is NOT running"
fi

if systemctl is-active --quiet toto; then
    echo "✅ FastAPI Backend (toto service) is running"
else
    echo "❌ FastAPI Backend (toto service) is NOT running"
fi

# 2. DNS Status
echo "[2/4] Verifying Public DNS..."
ACTUAL_IP=$(dig +short $DOMAIN | tail -n1)
if [ "$ACTUAL_IP" = "$EXPECTED_IP" ]; then
    echo "✅ DNS is correctly pointing to $EXPECTED_IP"
else
    echo "❌ DNS MISMATCH: Found $ACTUAL_IP, expected $EXPECTED_IP"
    echo "   (GoDaddy DNS propagation can take 1-24 hours)"
fi

# 3. SSL Check
echo "[3/4] Checking SSL/HTTPS Connectivity..."
if curl -sIk https://$DOMAIN | grep -q "HTTP/1.1 200\|HTTP/2 200"; then
    echo "✅ HTTPS is live and healthy"
else
    echo "⚠️ HTTPS not reachable (SSL might not be issued yet)"
fi

# 4. Git Integrity
echo "[4/4] Checking Code Sync..."
sudo chown -R ubuntu:ubuntu /srv/toto/app
git config --global --add safe.directory /srv/toto/app
LOCAL_HEAD=$(git rev-parse HEAD)
REMOTE_HEAD=$(git rev-parse origin/main)

if [ "$LOCAL_HEAD" = "$REMOTE_HEAD" ]; then
    echo "✅ Server is in sync with main"
else
    echo "❌ Server is BEHIND main. Run: git fetch origin main && git reset --hard origin/main"
fi

echo "-------------------------------------------"
echo "🚀 FINAL ACTIONS TO GO LIVE:"
echo "1. If DNS is ❌: Wait. Check GoDaddy A Record for '@' points to $EXPECTED_IP."
echo "2. If DNS is ✅ but SSL is ⚠️: Run 'sudo bash toto/deploy/verified_deploy.sh'."
echo "3. If everything is ✅: Visit https://$DOMAIN and test the login."
