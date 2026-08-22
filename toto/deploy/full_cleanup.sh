#!/bin/bash
# Toto & Mimi: Full Infrastructure Cleanup & Health Check Reset
# Use this to clear port conflicts, crashed services, and incorrect Nginx states.

set -e

echo "--- STARTING FULL SYSTEM CLEANUP ---"

# 0. Fix Git Dubious Ownership
echo "Fixing Git ownership issues..."
git config --global --add safe.directory /srv/toto/app
sudo chown -R ubuntu:ubuntu /srv/toto/app

# 1. Kill all potential backend/frontend processes
echo "Stopping all application processes..."
sudo pkill -f uvicorn || true
sudo pkill -f node || true
sudo systemctl stop toto || true

# 2. Reset Port 8000 (FastAPI)
echo "Clearing Port 8000..."
LSOF_CMD=$(sudo lsof -t -i:8000)
if [ ! -z "$LSOF_CMD" ]; then
    sudo kill -9 $LSOF_CMD
fi

# 3. Fix Nginx Shared Memory Zone 'login' (The common failure point)
echo "Ensuring Nginx shared memory zones are defined..."
if ! grep -q "limit_req_zone .* zone=login:" /etc/nginx/nginx.conf; then
    sudo sed -i '/http {/a \    limit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;' /etc/nginx/nginx.conf
fi

# 4. Allow ACME Challenge (Fix 403 errors in Certbot)
echo "Configuring Nginx to allow Certbot ACME challenges..."
TOTO_CONF="/etc/nginx/sites-available/toto"
if [ -f "$TOTO_CONF" ]; then
    # Ensure the location block for acme-challenge exists before the redirect
    if ! grep -q "acme-challenge" "$TOTO_CONF"; then
        sudo sed -i 's|return 301 https://$host$request_uri;|location /.well-known/acme-challenge/ { root /var/www/html; } return 301 https://$host$request_uri;|g' "$TOTO_CONF"
    fi
fi

# 5. Restart Nginx
echo "Restarting Nginx..."
sudo nginx -t && sudo systemctl restart nginx

# 6. Initialize Database Tables
echo "Initializing database..."
/srv/toto/venv/bin/python3 -c "from app import db; db.init()"

echo "--- CLEANUP COMPLETE ---"
echo "Next step: Run 'sudo bash toto/deploy/verified_deploy.sh'"
