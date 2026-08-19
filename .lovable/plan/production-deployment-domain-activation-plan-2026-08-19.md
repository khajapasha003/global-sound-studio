# Production Deployment & Domain Activation Plan

Finalize the transition from development to live production on `totomimi.com`. This involves fixing repo connectivity, securing AWS services, activating HTTPS via Nginx/Certbot, and deploying the latest code.

## User Review Required

> [!IMPORTANT]
> - **GoDaddy Access**: I will need you to confirm the A record points to your Lightsail Static IP (`13.127.230.172`) in the GoDaddy panel.
> - **Lightsail Access**: I am assuming the sandbox has connectivity to the Lightsail instance. If not, I will provide the exact commands for you to run in your terminal.
> - **Secrets**: Ensure all API keys (Anthropic, Leonardo, Kling, Telegram) are set in the backend environment.

## Proposed Changes

### 1. Repository & Connectivity
- Verify and repair Git configuration to ensure `git pull origin main` works reliably.
- Configure SSH keys if needed for private repo access.

### 2. AWS Lightsail & HTTPS Activation
- **Nginx Configuration**: Deploy `toto/deploy/nginx-toto.conf` to `/etc/nginx/sites-available/toto`.
- **SSL/TLS**: Run Certbot to activate HTTPS on `totomimi.com` and `www.totomimi.com`.
- **Systemd**: Enable and start the `toto.service` to manage the FastAPI backend.

### 3. Application Deployment
- Deploy the latest code to `/srv/toto/app`.
- Initialize/Migrate the SQLite database with WAL mode enabled.
- Setup the production environment file (`/etc/toto.env`).

### 4. Verification
- Run `toto/verify_live.py` to confirm all services (API, Dashboard, Public Site) are responsive over HTTPS.
- Verify RBAC (Role-Based Access Control) is active.

## Technical Details

- **Backend**: FastAPI (Python 3.12+) running via Uvicorn on port 8000.
- **Frontend**: TanStack Start (React) served through the FastAPI static mount or Nginx.
- **Database**: SQLite with WAL (Write-Ahead Logging) for concurrent access.
- **Security**: Nginx as a reverse proxy, Certbot for Let's Encrypt SSL, and Fail2ban for basic protection.
