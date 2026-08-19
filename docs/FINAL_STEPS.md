# 🚀 Toto & Mimi: Final Deployment Guide

Based on your Lightsail terminal (Ubuntu 24.04), here are the exact, step-by-step commands to get the application running at `/srv/toto/app`.

## 1. Prepare the Directory
Since the directory does not exist yet, run:
```bash
sudo mkdir -p /srv/toto/app
sudo chown ubuntu:ubuntu /srv/toto/app
cd /srv/toto/app
```

## 2. Initialize the Repository
Connect your server to your GitHub code:
```bash
git init
git remote add origin https://github.com/khajapasha003/TotoAndMimi.git
git fetch origin
git checkout -B main origin/main
```

## 3. Configure Secrets
Create your environment file. Open the editor:
```bash
nano /srv/toto/app/toto.env
```
Paste your keys into the file, then press `Ctrl+O` (Enter) to save and `Ctrl+X` to exit:
```bash
APP_ENV=prod
STORAGE_BACKEND=supabase
VITE_SUPABASE_URL=https://lcezrprvprkaxyelhwrp.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_KEY
ANTHROPIC_API_KEY=YOUR_KEY
LEONARDO_API_KEY=YOUR_KEY
KLING_ACCESS_KEY=YOUR_KEY
KLING_SECRET_KEY=YOUR_KEY
TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN
TELEGRAM_CHAT_ID=YOUR_CHAT_ID
```

## 4. Run the Master Deployment
This script automates Nginx, Python dependencies, Systemd, and HTTPS:
```bash
chmod +x toto/deploy/full_deploy.sh
sudo ./toto/deploy/full_deploy.sh
```

## 5. Create Admin Account & Security
Create your credentials to log in to the dashboard:
```bash
source .venv/bin/activate
python3 -m app.auth create-admin
```

### 🔒 Two-Factor Authentication (2FA)
For professional-grade security, you can enable 2FA:
1. Log in to the dashboard at **https://totomimi.com/dashboard**.
2. Go to **Settings > Security**.
3. Scan the QR code with an app like **Google Authenticator** or **Authy**.
4. Once enabled, the Control Center will require your 2FA code at every login.

## 6. Finish & Verify
1. Your site will be live at **https://totomimi.com**.
2. Log in at **https://totomimi.com/dashboard**.
3. If anything fails, check logs: `journalctl -u toto -f`

