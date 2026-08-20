#!/bin/bash
# toto/deploy/verify_and_fix.sh
# Final check and repair script for production launch

set -e

echo "🔍 Starting Final Verification & Fix..."

# 1. Unlock Git if needed
echo "--- Checking Git Ownership ---"
sudo chown -R ubuntu:ubuntu /srv/toto/app
git config --global --add safe.directory /srv/toto/app

# 2. Check Port 8000 (FastAPI)
echo "--- Checking Port 8000 ---"
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null ; then
    echo "⚠️ Port 8000 is occupied. Clearing it..."
    sudo lsof -t -i:8000 | xargs -r sudo kill -9
fi

# 3. Verify Nginx Config Syntax
echo "--- Checking Nginx Syntax ---"
sudo nginx -t

# 4. Check DNS Propagation
echo "--- Checking DNS for totomimi.com ---"
CURRENT_IP=$(dig +short totomimi.com | tail -n1)
LIGHTSAIL_IP="35.154.47.136"

if [ "$CURRENT_IP" != "$LIGHTSAIL_IP" ]; then
    echo "❌ DNS ERROR: totomimi.com points to $CURRENT_IP instead of $LIGHTSAIL_IP"
    echo "Wait for GoDaddy DNS propagation before running verified_deploy.sh"
else
    echo "✅ DNS is correctly pointing to $LIGHTSAIL_IP"
fi

# 5. Check Systemd Service
echo "--- Checking Backend Service Status ---"
sudo systemctl status toto --no-pager || echo "⚠️ Toto service not running yet."

echo "--- Summary ---"
echo "1. Run 'sudo bash toto/deploy/full_cleanup.sh' to reset all processes."
echo "2. Once DNS is verified, run 'sudo bash toto/deploy/verified_deploy.sh'."
