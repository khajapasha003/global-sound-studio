#!/bin/bash
# Toto & Mimi: Full Production Deployment Script
# Optimized for AWS Lightsail (Ubuntu 24.04)
set -e

DOMAIN="totomimi.com"
IP="35.154.47.136"

echo "--- Toto & Mimi Production Deployment ---"

# 1. System Dependencies
echo "Installing system dependencies..."
sudo apt update && sudo apt install -y python3-pip python3-venv nginx certbot python3-certbot-nginx sqlite3 nodejs npm

# 2. App Setup
echo "Setting up application directory..."
sudo mkdir -p /srv/toto
sudo chown -R $USER:$USER /srv/toto
cd /srv/toto

# 3. Environment & Python Deps
echo "Setting up Python virtual environment..."
python3 -m venv venv
source venv/bin/activate
pip install --upgrade pip
pip install fastapi uvicorn sentry-sdk requests pydantic pydantic-settings pyotp qrcode

# 4. Nginx Configuration
echo "Configuring Nginx..."
sudo cp /srv/toto/app/toto/deploy/nginx-toto.conf /etc/nginx/sites-available/toto
sudo ln -sf /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/
sudo rm -f /etc/nginx/sites-enabled/default

# 5. SSL (Certbot)
echo "Checking SSL status..."
if [ ! -d "/etc/letsencrypt/live/$DOMAIN" ]; then
    echo "Requesting new SSL certificate..."
    sudo certbot --nginx -d $DOMAIN -d www.$DOMAIN --non-interactive --agree-tos --email admin@$DOMAIN
else
    echo "SSL certificate already exists."
fi

# 6. Database Initialization
echo "Initializing database..."
python3 -m app.db init

# 7. Systemd Service
echo "Setting up systemd service..."
sudo cp /srv/toto/app/toto/deploy/toto.service /etc/systemd/system/toto.service
sudo systemctl daemon-reload
sudo systemctl enable --now toto

# 8. Record Sync Point
echo "Recording deployment sync point..."
REV=$(git rev-parse HEAD)
echo $REV > /srv/toto/deployed_rev.txt
sqlite3 /srv/toto/totomimi.db "INSERT INTO deployments (ts, rev, status) VALUES (datetime('now'), '$REV', 'success');"

echo "Deployment complete! Visit https://$DOMAIN"


