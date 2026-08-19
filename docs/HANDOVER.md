# 🏁 Toto & Mimi: Official Handover Document

Congratulations! The Toto & Mimi Control Center is now fully provisioned and hardened. This document contains everything you need to manage your new production environment.

## 🌍 Production Access
- **Primary Domain:** [https://nextorainsight.com](https://nextorainsight.com)
- **Secondary Domain:** [https://totomimi.com](https://totomimi.com)
- **Admin Dashboard:** `/dashboard`

## 🔐 Credentials & Security
- **Admin Account:** Use the email you registered during `create-admin`.
- **MFA:** It is **highly recommended** to enable TOTP MFA in the dashboard (Settings/Auth tab).
- **Session Control:** You can view and revoke all active login sessions from the "Active Sessions" tab.
- **Log Integrity:** The audit logs are cryptographically signed. Any tampering will be flagged in the dashboard.

## 🚀 Deployment & GitHub Sync
If you need to update the code on your Lightsail instance:
1. **GitHub Token:** Ensure you have a Classic PAT Token with `repo` scope.
2. **Verify Token:** Run `python3 toto/deploy/verify_github_token.py <TOKEN>` to test access.
3. **Deploy:** Run `sudo ./toto/deploy/full_deploy.sh`.
4. **CI/CD:** Use `./toto/deploy/ci_cd.sh` for automated, non-disruptive updates.

## 📈 Rollout Stages
The system is currently in **Stage 0 (Magic Box)**.
- **Target:** 35% average 30s retention.
- **Automation:** The `sync_engine` automatically checks YouTube stats daily.
- **Transition:** Once the target is hit, the system will automatically unlock **Stage 1 (Multi-Language Audio)**.
- **Alerts:** You will receive a Telegram/Webhook notification immediately upon stage upgrade.

## 🛠 Troubleshooting & Maintenance
- **Logs:** `tail -f /var/log/toto.log` (or check the Audit Log tab in the dashboard).
- **Backups:** Daily snapshots are stored in `/srv/toto/backups/`. Use `backup.sh` to trigger a manual run.
- **Health Check:** Visit `/api/health/live` to verify the backend status.

## 📅 Next Todo List for You
1. [ ] **Upload "Magic Box"**: Publish your first video to YouTube and link its ID in the dashboard.
2. [ ] **Wait for Data**: The sync engine will collect retention data over the next 48-72 hours.
3. [ ] **Review Validation**: Once Stage 1 is active, use the "Pipeline" tab to run the `MLAValidator` on your Telugu/Hindi audio tracks.

**Support:** Your system is self-healing and monitored. If a critical failure occurs, the Telegram bot will alert you.

---
*Signed, Lovable AI Agent (2026)*
