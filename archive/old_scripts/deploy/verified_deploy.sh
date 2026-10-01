#!/bin/bash
# Toto & Mimi: Recovery & Verified Production Deployment
# This script fixes SSL folder issues and ensures correct file placement.

set -e

DOMAIN="totomimi.com"

echo "--- Toto & Mimi: Deep Analysis & Verified Deployment ---"

# 0. Fix Git Dubious Ownership
echo "Fixing Git ownership issues..."
git config --global --add safe.directory /srv/toto/app
sudo chown -R ubuntu:ubuntu /srv/toto/app
cd /srv/toto/app

# 1. Clean up and establish the correct directory structure
echo "Initializing clean deployment directory..."
sudo mkdir -p /srv/toto/app
sudo chown -R ubuntu:ubuntu /srv/toto/app

# 2. Check if git is initialized, if not, do it correctly
if [ ! -d ".git" ]; then
    echo "Cloning repository into current directory..."
    # We use . to ensure it doesn't create a subfolder like 'global-sound-studio'
    git clone https://github.com/khajapasha003/global-sound-studio.git .
else
    echo "Pulling latest changes..."
    git pull origin main
fi

# 3. Create missing SSL directories and dummy certs IF they don't exist
# This prevents Nginx from failing before Certbot runs
echo "Preparing SSL paths..."
sudo mkdir -p /etc/letsencrypt/live/$DOMAIN
if [ ! -f "/etc/letsencrypt/live/$DOMAIN/fullchain.pem" ]; then
    echo "Creating temporary self-signed certificate for Nginx startup..."
    sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 \
      -keyout /etc/letsencrypt/live/$DOMAIN/privkey.pem \
      -out /etc/letsencrypt/live/$DOMAIN/fullchain.pem \
      -subj "/CN=$DOMAIN"
fi

# 4. Run the Nginx fixer to ensure all .conf files exist
chmod +x toto/deploy/fix_nginx.sh
sudo bash toto/deploy/fix_nginx.sh

# 5. Run the standard deployment script
echo "Starting main deployment sequence..."
chmod +x toto/deploy/full_deploy.sh
sudo bash toto/deploy/full_deploy.sh

# 6. Final SSL Attempt (Force Certbot to overwrite the temporary certs)
echo "Finalizing production SSL..."
sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN --force-renewal

echo "--- SUCCESS! Deployment complete at https://$DOMAIN ---"
