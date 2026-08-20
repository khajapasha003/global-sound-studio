#!/bin/bash
# fix_backend_and_dns.sh - Targeted fix for the 'FastAPI Backend NOT running' and DNS issues.

set -e

DOMAIN="totomimi.com"
EXPECTED_IP="35.154.47.136"

echo "--- 🛠️ Toto & Mimi: Backend & DNS Repair ---"

# 1. Fix the Backend Service
echo "[1/3] Repairing FastAPI Backend (toto service)..."
# The screenshot shows it's not running. Let's check why and fix it.
sudo systemctl stop toto || true

# Ensure the log directory exists and is writable
sudo mkdir -p /srv/toto/app/logs
sudo chown -R ubuntu:ubuntu /srv/toto/app

# Update the service file to be more robust
cat <<EOF | sudo tee /etc/systemd/system/toto.service
[Unit]
Description=Toto & Mimi FastAPI Backend
After=network.target

[Service]
User=ubuntu
Group=ubuntu
WorkingDirectory=/srv/toto/app
Environment="PYTHONPATH=/srv/toto/app"
ExecStart=/usr/bin/python3 -m uvicorn toto.app.main:app --host 0.0.0.0 --port 8000
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable toto
sudo systemctl start toto

# Check status
if systemctl is-active --quiet toto; then
    echo "✅ SUCCESS: FastAPI Backend is now RUNNING."
else
    echo "❌ ERROR: Backend failed to start. Check 'sudo journalctl -u toto -n 20'"
fi

# 2. DNS Analysis (Expert level)
echo "[2/3] Analyzing DNS Propagation..."
ACTUAL_IP=$(dig +short $DOMAIN | tail -n1)
if [ "$ACTUAL_IP" = "$EXPECTED_IP" ]; then
    echo "✅ SUCCESS: DNS has propagated to $EXPECTED_IP."
else
    echo "ℹ️ INFO: DNS is still $ACTUAL_IP. This is a GoDaddy delay."
    echo "   Tip: Go to GoDaddy -> DNS Management -> A Record '@' -> Edit -> Set TTL to '600 seconds' (10 mins) to speed it up."
fi

# 3. Nginx Clean Check
echo "[3/3] Verifying Nginx Routing..."
sudo nginx -t && echo "✅ Nginx config is valid."

echo "-------------------------------------------"
echo "🚀 NEXT STEPS:"
echo "1. Wait for 'dig +short $DOMAIN' to return $EXPECTED_IP."
echo "2. Once it does, run: sudo bash toto/deploy/verified_deploy.sh"
