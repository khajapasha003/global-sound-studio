# Final Production Deployment Steps

Your application is now fully prepared for the AWS Lightsail environment. Follow these steps to complete the deployment and go live.

## 1. Environment Configuration
Ensure your environment file exists at `/etc/toto.env` (or a `.env` in the project root) with the following minimum keys:

```bash
APP_ENV=prod
STORAGE_BACKEND=supabase
VITE_SUPABASE_URL=https://lcezrprvprkaxyelhwrp.supabase.co
SUPABASE_SERVICE_ROLE_KEY=YOUR_SECRET_KEY
TELEGRAM_BOT_TOKEN=YOUR_BOT_TOKEN
TELEGRAM_CHAT_ID=YOUR_CHAT_ID
ANTHROPIC_API_KEY=YOUR_KEY
LEONARDO_API_KEY=YOUR_KEY
KLING_ACCESS_KEY=YOUR_KEY
KLING_SECRET_KEY=YOUR_KEY
```

## 2. YouTube OAuth
Upload your `client_secret.json` to `/srv/toto/app/client_secret.json`. This is required to link your YouTube channel.

## 3. Execute Deployment
Run the master deployment script on your server:

```bash
cd /srv/toto/app
sudo ./toto/deploy/full_deploy.sh
```

This script will:
- Repair the repository link to your GitHub.
- Sync the latest code.
- Install all Python dependencies.
- Configure and restart the `toto` systemd service.
- **Activate HTTPS** via Certbot for `totomimi.com`.
- Run health checks.

## 4. Final Live Check
Visit **https://totomimi.com** and log in with your admin account.

---
**Troubleshooting**:
- If the service fails to start, check logs: `journalctl -u toto -f`
- If Nginx fails, check: `sudo nginx -t`
