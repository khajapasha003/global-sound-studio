# Reliability Upgrade: Monitoring, Backups, and CI/CD

This document summarizes the new production reliability tools and automated workflows.

## 1. Monitoring & Alerting ()
- **Health Check**: Pings `/api/health` every 60 seconds.
- **Alerting**: Sends Telegram notifications after 3 consecutive failures.
- **Recovery**: Alerts when the system is back online.

## 2. Automated Backups (--- Starting Backup 20260819_125214 ---
⚠️ Database not found at /srv/toto/app/toto.db
✅ Old backups cleaned up.
--- Backup Complete ---)
- **Schedule**: Daily at 2 AM (recommended crontab).
- **Scope**: Full SQLite database snapshot and `/etc/toto.env` config.
- **Retention**: Automatically keeps the last 7 days of backups.
- **Restore Test**: Use `python3 toto/deploy/restore_test.py <backup_file>` to verify integrity.

## 3. CI/CD & Rollback
- **Deploy**: `sudo ./toto/deploy/ci_cd.sh`
  1. Backs up current state.
  2. Pulls latest code from GitHub.
  3. Updates dependencies.
  4. Restarts the service.
  5. Runs post-deploy health verification.
- **Rollback**: `sudo ./toto/deploy/rollback.sh`
  1. Reverts to the previous Git commit.
  2. Restores the last known good database and env config.
  3. Restarts the service.

## 4. Advanced Auditing
- The dashboard now features an **Audit Log** tab with:
  - Actor ID filtering (User search).
  - Time Range filtering (24h, 7d, All Time).
  - CSV Export for compliance and tracking.

## 5. Smoke Tests (`toto/deploy/smoke_test.py`)
- Automated Playwright suite verifying:
  - Landing page availability.
  - Auth route responsiveness.
  - Secure route redirection (RBAC check).
  - Backend API health.
