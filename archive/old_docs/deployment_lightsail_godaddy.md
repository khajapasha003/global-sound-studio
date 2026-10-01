# Deployment — AWS Lightsail + GoDaddy (`totomimi.com`)

> **Use the one-command deploy:** `toto/deploy/lightsail/deploy.sh`.
> On the server (as `ubuntu`):
>
> ```bash
> git clone https://github.com/khajapasha003/global-sound-studio.git /srv/toto/app
> bash /srv/toto/app/toto/deploy/lightsail/deploy.sh
> ```
>
> It installs everything, builds the website, starts `toto-api` (FastAPI on
> 127.0.0.1:8000) and `toto-web` (website on 127.0.0.1:3000), configures nginx
> and gets the HTTPS certificate. Re-run it to deploy updates. The manual steps
> below are kept for reference; where they differ, the script is correct.

Target: `https://totomimi.com` serves the dashboard behind a login. The app keeps
binding to `127.0.0.1:8000`; nginx terminates TLS and proxies to it.

**Prerequisite: work item A (authentication) is merged and its tests are green.
Do not expose this app to the internet before that.**

---

## 1. Instance

1. Lightsail → Create instance → Region closest to you (Mumbai `ap-south-1` for IST).
2. Blueprint: **OS Only → Ubuntu 24.04 LTS**.
3. Plan: Use the **$20/month plan** (4 GB RAM / 2 vCPU / 80 GB SSD). 
   *FFmpeg rendering and concurrent Python tasks require at least 4GB to prevent OOM errors.*
4. Create an SSH key pair, download the `.pem`, `chmod 400` it.
5. Attach a **static IP** (Networking → Create static IP → attach). Without this
   the IP changes on stop/start and DNS breaks.
6. Firewall (Lightsail → Networking → IPv4 firewall): allow **22 (your IP only)**,
   **80**, **443**. Nothing else. Never open 8000.
7. Enable automatic snapshots (daily).

## 2. Server base setup

```bash
ssh -i toto.pem ubuntu@<STATIC_IP>
sudo apt update && sudo apt -y upgrade
sudo apt -y install python3-venv python3-pip nginx ffmpeg git ufw fail2ban
sudo ufw allow OpenSSH && sudo ufw allow 'Nginx Full' && sudo ufw --force enable
sudo timedatectl set-timezone Asia/Kolkata
```

Create a dedicated non-login service user:

```bash
sudo adduser --system --group --home /srv/toto toto
sudo -u toto git clone <YOUR_REPO_URL> /srv/toto/app
cd /srv/toto/app
sudo -u toto python3 -m venv .venv
sudo -u toto .venv/bin/pip install -r requirements.txt
```

## 3. Secrets

```bash
sudo install -o toto -g toto -m 600 /dev/null /etc/toto.env
sudo nano /etc/toto.env     # APP_ENV=prod, SESSION_SECRET=..., all API keys
```

Rules: `.env` never in git; `client_secret.json` and per-channel `token_*.json`
uploaded with `scp` to `/srv/toto/app`, `chmod 600`, owner `toto`. Rotate any key
that has appeared in an archive or chat.

Create the operator account once:

```bash
sudo -u toto .venv/bin/python -m app.auth create-admin
```

## 4. systemd service

`/etc/systemd/system/toto.service`:

```ini
[Unit]
Description=Toto & Mimi control dashboard
After=network.target

[Service]
User=toto
Group=toto
WorkingDirectory=/srv/toto/app
EnvironmentFile=/etc/toto.env
ExecStart=/srv/toto/app/.venv/bin/uvicorn app.server:app --host 127.0.0.1 --port 8000 --workers 2
Restart=always
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=full

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now toto
systemctl status toto
```

Long renders/uploads run in a second unit (`toto-worker.service`) or a queue —
never inside a web request.

## 5. GoDaddy DNS

GoDaddy → My Products → `totomimi.com` → DNS → Manage zones:

| Type | Name | Value | TTL |
|---|---|---|---|
| A | `@` | `<STATIC_IP>` | 600 |
| CNAME | `www` | `totomimi.com` | 600 |

Delete GoDaddy's default parking `A @` record and any conflicting `CNAME @`.
Leave MX/TXT alone if you use email on the domain.

Verify before requesting a certificate:

```bash
dig +short totomimi.com
dig +short www.totomimi.com
```

Both must resolve to the static IP. Propagation is usually minutes, allow up to an hour.

## 6. nginx + TLS

`/etc/nginx/sites-available/toto`:

```nginx
server {
    listen 80;
    server_name totomimi.com www.totomimi.com;
    location / { return 301 https://totomimi.com$request_uri; }
}

server {
    listen 443 ssl http2;
    server_name totomimi.com www.totomimi.com;

    # certbot fills in ssl_certificate lines

    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Content-Type-Options nosniff always;
    add_header Referrer-Policy strict-origin-when-cross-origin always;
    add_header X-Frame-Options DENY always;

    client_max_body_size 512M;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 300s;
    }
}
```

```bash
sudo ln -s /etc/nginx/sites-available/toto /etc/nginx/sites-enabled/toto
sudo rm -f /etc/nginx/sites-enabled/default
sudo nginx -t && sudo systemctl reload nginx
sudo apt -y install certbot python3-certbot-nginx
sudo certbot --nginx -d totomimi.com -d www.totomimi.com --redirect
sudo certbot renew --dry-run
```

## 7. Backups

```bash
# /etc/cron.daily/toto-backup  (chmod +x)
#!/bin/sh
D=$(date +%F)
sqlite3 /srv/toto/app/toto.db ".backup /srv/toto/backups/toto-$D.db"
find /srv/toto/backups -name 'toto-*.db' -mtime +30 -delete
```

Plus Lightsail daily snapshots, plus one **restore drill** before you call this done.

## 8. Deploy / rollback

```bash
cd /srv/toto/app
sudo -u toto git pull
sudo -u toto .venv/bin/pip install -r requirements.txt
sudo -u toto .venv/bin/python -m tests.run_all --unit   # must be green
sudo systemctl restart toto
```

Rollback: `git checkout <previous-tag> && systemctl restart toto`, restore the DB
backup if a migration ran.

## 9. Post-deploy smoke checklist

Run suite 6 (S1–S12) in `docs/test_plan.md`. Any FAIL → roll back.

## 10. Cost note

Lightsail 2 GB ≈ $12/mo, 4 GB ≈ $24/mo, block storage ≈ $0.10/GB/mo, snapshots
≈ $0.05/GB/mo. Set an AWS budget alarm before launch. API spend (Claude, Leonardo,
Kling) is separate and larger — the dashboard must show it.
