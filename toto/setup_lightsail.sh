#!/bin/bash
# Toto & Mimi Lightsail Setup Helper
# This script automates the repetitive parts of the deployment runbook.

set -e

echo "--- Toto & Mimi Deployment Setup ---"

# 1. Check for required files
if [ ! -f "toto/client_secret.json" ]; then
    echo "WARNING: toto/client_secret.json not found. YouTube integration will be limited."
fi

# 2. Check for environment variables (these should be set by the user in the sandbox)
# For the sake of this script, we'll just report what's missing.
MISSING_VARS=0
for var in ANTHROPIC_API_KEY LEONARDO_API_KEY KLING_ACCESS_KEY KLING_SECRET_KEY TELEGRAM_BOT_TOKEN TELEGRAM_CHAT_ID; do
    if [ -z "${!var}" ]; then
        echo "MISSING: $var"
        MISSING_VARS=1
    fi
done

if [ $MISSING_VARS -eq 1 ]; then
    echo "Please set the missing environment variables before final deployment."
fi

# 3. Create the production env file for Lightsail
cat > toto/deploy/toto.env.example <<INNEREOF
APP_ENV=prod
VITE_SUPABASE_URL=$VITE_SUPABASE_URL
SUPABASE_SERVICE_ROLE_KEY=$SUPABASE_SERVICE_ROLE_KEY
ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY
LEONARDO_API_KEY=$LEONARDO_API_KEY
KLING_ACCESS_KEY=$KLING_ACCESS_KEY
KLING_SECRET_KEY=$KLING_SECRET_KEY
TELEGRAM_BOT_TOKEN=$TELEGRAM_BOT_TOKEN
TELEGRAM_CHAT_ID=$TELEGRAM_CHAT_ID
STORAGE_BACKEND=supabase
INNEREOF

echo "Created toto/deploy/toto.env.example with current sandbox variables."
echo "DEPLOYMENT STEPS:"
echo "1. Create Lightsail instance (Ubuntu 24.04, 4GB RAM recommended for renders)."
echo "2. Point totomimi.com A record to the Static IP in GoDaddy (see Screenshot 1)."
echo "3. Run the setup commands in docs/deployment_lightsail_godaddy.md."
echo "4. SCP the contents of toto/ to /srv/toto/app on the server."
echo "5. Copy toto/deploy/toto.env.example to /etc/toto.env on the server and edit values."
echo "6. Run 'sudo systemctl enable --now toto' to start the service."
