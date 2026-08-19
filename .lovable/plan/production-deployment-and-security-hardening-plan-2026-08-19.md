# Production Deployment and Security Hardening Plan

This plan finalizes the production readiness of **totomimi.com**. It addresses security hardening, deployment automation, and verifies the end-to-end admin experience including the Stage 0 retention dashboard.

## User Review Required

> [!IMPORTANT]
> - **Domain Pointing**: Ensure **totomimi.com** is pointing to your AWS Lightsail instance IP in GoDaddy DNS settings.
> - **MFA**: Admin users will be required to set up MFA on their first login to the dashboard.

## Proposed Changes

### Security & Authentication
- **TOTP MFA Enrollment**: Add a dedicated setup page for admins to scan a QR code and save backup codes.
- **Session Management**: Implement a "Active Sessions" tab to view and revoke logins across devices.
- **Audit Hardening**: Ensure all auth logs are cryptographically signed to prevent tampering.

### Production Infrastructure
- **Automatic SSL**: Configure Certbot to handle automatic certificate renewals for `totomimi.com`.
- **Health Monitoring**: Implement background checks that alert via Telegram/Webhook if the sync engine or API fails.
- **One-Command Rollback**: Deploy a script to revert to the previous stable version in case of deployment issues.

### Dashboard & Rollout
- **Stage 0 Dashboard**: Finalize the "Magic Box" view showing the 35% retention progress and next actions.
- **MLA Wizard**: Add a multi-step upload flow for Multi-Language Audio tracks with automatic BPM validation.
- **Admin Onboarding**: A step-by-step guide for first-time admin setup (Security, Channel connection, Health check).

## Technical Details

- **Auth Engine**: Scrypt-based hashing with brute-force rate limiting (5 attempts/15 mins).
- **Rollback Logic**: Uses `git reflog` and automated SQLite backups (`.bak`) before migrations.
- **Health Checks**: Cron-based pings to `/api/health` with results stored in `health_checks` table.
- **MFA**: Standard TOTP (RFC 6238) compatible with Google Authenticator/Authy.
