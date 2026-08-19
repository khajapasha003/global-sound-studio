# Final Production Deployment Steps

Your application is now fully prepared for the AWS Lightsail environment. I have created templates for your secrets so the deployment script can handle them automatically.

## 1. Prepare Credentials
The deployment script now looks for `toto.env` and `client_secret.json` in `/srv/toto/app/`.

### Environment Variables (`toto.env`)
I've created a `toto.env.template`. When you run the deployment, it will copy this to `toto.env` if it doesn't exist. You should edit it with your real keys:
- `SUPABASE_SERVICE_ROLE_KEY`
- `ANTHROPIC_API_KEY`
- `LEONARDO_API_KEY`
- `KLING_ACCESS_KEY` & `KLING_SECRET_KEY`
- `TELEGRAM_BOT_TOKEN` & `TELEGRAM_CHAT_ID`

### YouTube OAuth (`client_secret.json`)
I've created a `client_secret.json.template`. Replace its contents with your real Google Cloud OAuth client secret JSON.

## 2. Execute Deployment
Run the master deployment script on your server. It will now automatically set up the environment files if they are missing:

```bash
cd /srv/toto/app
sudo ./toto/deploy/full_deploy.sh
```

## 3. Post-Deployment: Create Admin
After the script finishes, create your admin user so you can log in to the dashboard:

```bash
cd /srv/toto/app
source .venv/bin/activate
python3 -m app.auth create-admin
```

## 4. Final Live Check
Visit **https://totomimi.com** and log in.

---
**Verification**:
The script will run `python3 toto/verify_live.py` at the end to confirm:
- DNS points to `35.154.47.136`.
- HTTPS is active.
- The backend health API is responding.
