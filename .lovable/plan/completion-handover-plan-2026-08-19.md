# Completion & Handover Plan

Finalizing the Toto & Mimi production suite for full operational autonomy.

## Infrastructure & Branding Update
- Update Nginx configuration and deployment scripts to support `nextorainsight.com` as the primary domain.
- Configure `activate_https.sh` to handle SSL for the new domain.
- Ensure all absolute links (if any) in the dashboard point to the correct production origin.

## Repository & Pipeline Hardening
- Create `toto/deploy/verify_github_token.py` to help the user test their PAT token before deployment.
- Refactor `repair_repo.sh` to provide clearer feedback on connectivity issues.
- Set up the GitHub Webhook listener in `toto/app/server.py` to allow for automated "Push to Deploy" triggers.

## Automation & Scaling Finalization
- Implement the "Stage 0 -> Stage 1" transition logic in `sync_engine.py`.
- Add automated email/alert notification when the Magic Box retention target (35%) is hit.
- Finalize the `MLAValidator` integration in the `PipelineTab` UI so users can see validation errors before publishing.

## Final Handover
- Create `docs/HANDOVER.md` as the ultimate guide for the administrator.
- Conduct a final "Production Readiness" check using `toto/verify_live.py`.
- Secure the backend by ensuring the `service_role` and admin passwords are non-obvious.

## Technical Details
- **Domain Cutover**: Updating `server_name` in `/etc/nginx/sites-available/toto`.
- **Sync Engine**: `sync_engine.py` will now check `retention_scores` in the DB and update `rollout_status`.
- **Alerts**: Using the existing Telegram/Webhook system for "Target Met" notifications.
