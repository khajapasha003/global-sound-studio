#!/bin/bash
# Toto & Mimi: Full System Cleanup & Recovery
set -e

echo "--- 1. Killing conflicting processes ---"
sudo pkill -f uvicorn || true
sudo systemctl stop toto || true
sudo systemctl stop nginx || true

echo "--- 2. Fixing DNS/SSL Nginx Block ---"
# Create a minimal Nginx config that only serves the ACME challenge and redirects
sudo tee /etc/nginx/sites-available/toto << 'INNER'
server {
    listen 80;
    server_name totomimi.com www.totomimi.com;

    location /.well-known/acme-challenge/ {
        root /var/www/html;
    }

    location / {
        return 301 https://\$host\$request_uri;
    }
}
INNER

echo "--- 3. Defining Shared Memory Zones ---"
# Ensure 'login' zone exists in nginx.conf
if ! grep -q "limit_req_zone .* zone=login:" /etc/nginx/nginx.conf; then
    sudo sed -i '/http {/a \    limit_req_zone $binary_remote_addr zone=login:10m rate=1r/s;' /etc/nginx/nginx.conf
fi

echo "--- 4. Restarting Nginx ---"
sudo systemctl start nginx

echo "--- 5. Resetting Systemd Service ---"
sudo systemctl daemon-reload
sudo systemctl enable toto
