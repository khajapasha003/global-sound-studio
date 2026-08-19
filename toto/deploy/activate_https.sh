#!/bin/bash
# Script to be run on the Lightsail instance to activate HTTPS

set -e

echo "--- Toto & Mimi HTTPS Activation ---"

# 1. Install Certbot
sudo apt update
sudo apt install -y certbot python3-certbot-nginx

# 2. Deploy Nginx Config
sudo cp /srv/toto/app/toto/deploy/nginx-toto.conf /etc/nginx/sites-available/toto
sudo ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/toto
sudo rm -f /etc/nginx/sites-enabled/default

# 3. Test and Reload Nginx
sudo nginx -t
sudo systemctl reload nginx

# 4. Run Certbot
# This will handle the initial cert generation if it doesn't exist
sudo certbot --nginx -d totomimi.com -d www.totomimi.com -d nextorainsight.com -d www.nextorainsight.com --non-interactive --agree-tos --email webmaster@nextorainsight.com --redirect

echo "HTTPS activation complete!"
