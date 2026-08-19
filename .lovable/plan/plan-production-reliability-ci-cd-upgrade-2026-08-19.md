# Plan: Production Reliability & CI/CD Upgrade

Enhance the production environment with monitoring, automated backups, CI/CD automation, and advanced admin auditing tools.

## Proposed Improvements

### 1. Monitoring & Alerting
- Implement a health-check monitor that pings the app and sends Telegram alerts on failure.
- Configure log rotation and centralized log viewing via the dashboard.
- Add Prometheus-style metrics for latency and error rates.

### 2. Backups & Disaster Recovery
- Create a `toto/deploy/backup_db.sh` script for automated SQLite and Supabase schema backups.
- Implement a `restore_test.py` to verify backup integrity.
- Schedule daily backups via `cron`.

### 3. CI/CD & Deployment Automation
- Create a GitHub Actions workflow (or a local automation script `toto/deploy/ci_cd.sh`) that syncs the repo, runs tests, and deploys.
- Implement `toto/deploy/rollback.sh` to revert to the previous working version in one command.

### 4. Admin Audit Log Dashboard
- Add a new "Audit Logs" tab to the React dashboard with advanced filters (User, Route, Time, Severity).
- Ensure RBAC strictly limits this to users with the `admin` role.

### 5. E2E Smoke Test Suite
- Develop a Playwright-based smoke test suite that runs against the production URL post-deployment.
- Verify core flows: Login -> Dashboard Access -> Data Fetching -> Logout.

## Technical Details
- **Alerting:** Telegram Bot API (using existing `TELEGRAM_BOT_TOKEN`).
- **Backup Storage:** Local `/srv/toto/backups` + Supabase Storage bucket.
- **CI/CD:** SSH/Rsync for deployment; symbolic links for quick rollbacks.
- **Tests:** `vitest` for backend unit tests and `playwright` for frontend E2E.
