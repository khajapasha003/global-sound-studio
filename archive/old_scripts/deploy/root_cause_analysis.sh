#!/bin/bash
# root_cause_analysis.sh - Identify why the deployment is failing on Lightsail

DOMAIN="totomimi.com"
IP="35.154.47.136"

echo "=== TOTO & MIMI: ROOT CAUSE ANALYSIS ==="

# 1. DNS Check
echo "[1/5] Checking DNS Resolution..."
ACTUAL_IP=$(dig +short $DOMAIN | tail -n1)
if [ "$ACTUAL_IP" = "$IP" ]; then
    echo "✅ DNS matches $IP"
else
    echo "❌ DNS MISMATCH: Found $ACTUAL_IP, expected $IP"
fi

# 2. Port 80 Connectivity
echo "[2/5] Checking Port 80 availability..."
if curl -s -I http://localhost | grep -q "200\|301\|302\|403\|404"; then
    echo "✅ Nginx is responding on port 80"
else
    echo "❌ Nothing responding on port 80 (Is Nginx running?)"
fi

# 3. Certbot 403 Analysis
echo "[3/5] Checking .well-known access..."
TEST_FILE="/var/www/html/.well-known/acme-challenge/test.txt"
sudo mkdir -p $(dirname $TEST_FILE)
echo "test" | sudo tee $TEST_FILE > /dev/null
sudo chown -R www-data:www-data /var/www/html/.well-known

RESPONSE=$(curl -s -o /dev/null -w "%{http_code}" http://localhost/.well-known/acme-challenge/test.txt)
if [ "$RESPONSE" = "200" ]; then
    echo "✅ ACME challenge path is accessible (200 OK)"
else
    echo "❌ ACME challenge path blocked: Received $RESPONSE (Check Nginx config 'root' and permissions)"
fi
sudo rm $TEST_FILE

# 4. Backend Service
echo "[4/5] Checking Backend (FastAPI)..."
if systemctl is-active --quiet toto; then
    echo "✅ 'toto' service is active"
else
    echo "❌ 'toto' service is INACTIVE"
    sudo journalctl -u toto -n 20 --no-pager
fi

# 5. Git Status
echo "[5/5] Checking Repository..."
if [ -d "/srv/toto/app/.git" ]; then
    cd /srv/toto/app
    echo "✅ Git repo found at $(pwd)"
    git status
else
    echo "❌ Git repo NOT found in /srv/toto/app"
fi

echo "=== ANALYSIS COMPLETE ==="
