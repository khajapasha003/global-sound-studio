#!/bin/bash
# identify_issue.sh - Final verification and deep analysis of why totomimi.com is failing

DOMAIN="totomimi.com"
IP="35.154.47.136"

echo "=== TOTO & MIMI: FINAL ISSUE IDENTIFICATION ==="
date

# 1. DNS Resolution (The most likely culprit)
echo -n "[1/6] DNS Check: "
RESOLVED=$(dig +short $DOMAIN | tail -n1)
if [ -z "$RESOLVED" ]; then
    echo "❌ NO RESOLUTION (DNS not configured)"
elif [ "$RESOLVED" = "$IP" ]; then
    echo "✅ CORRECT ($IP)"
else
    echo "❌ MISMATCH ($RESOLVED). Expected $IP. GoDaddy needs update."
fi

# 2. Port 80 / Nginx
echo -n "[2/6] Nginx Status: "
if systemctl is-active --quiet nginx; then
    echo "✅ RUNNING"
else
    echo "❌ FAILED"
    sudo nginx -t 2>&1 | head -n 5
fi

# 3. ACME / SSL Path Permissions
echo -n "[3/6] Permissions: "
if [ -d "/var/www/html/.well-known/acme-challenge" ]; then
    OWNER=$(stat -c '%U:%G' /var/www/html/.well-known/acme-challenge)
    PERMS=$(stat -c '%a' /var/www/html/.well-known/acme-challenge)
    echo "✅ DIR EXISTS ($OWNER, $PERMS)"
else
    echo "❌ DIR MISSING (/var/www/html/.well-known/acme-challenge)"
fi

# 4. Backend (toto.service)
echo -n "[4/6] Backend: "
if systemctl is-active --quiet toto; then
    echo "✅ RUNNING"
else
    echo "❌ FAILED"
    sudo journalctl -u toto -n 5 --no-pager
fi

# 5. Requirements Check
echo -n "[5/6] Python Venv: "
if [ -f "/srv/toto/app/venv/bin/python" ]; then
    echo "✅ EXISTS"
else
    echo "❌ MISSING (/srv/toto/app/venv)"
fi

# 6. Port 8000 (uvicorn)
echo -n "[6/6] Port 8000: "
if lsof -Pi :8000 -sTCP:LISTEN -t >/dev/null; then
    echo "✅ LISTENING"
else
    echo "❌ NOTHING ON 8000"
fi

echo ""
echo "=== NEXT STEP COMMANDS ==="
echo "If [1] is ❌: Update GoDaddy A-record to $IP and WAIT."
echo "If [2] is ❌: Run 'sudo bash toto/deploy/fix_nginx.sh'"
echo "If [4] or [5] is ❌: Run 'sudo bash toto/deploy/super_senior_final_fix.sh'"
echo "If [6] is ❌: Run 'sudo systemctl restart toto'"
echo "=========================="
