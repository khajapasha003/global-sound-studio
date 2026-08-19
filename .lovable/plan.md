# Production Hardening and Verification Plan

## Problem
The dashboard and auth routes are failing to render during SSR due to syntax errors and component name mismatches. Additionally, background health checks and deployment verification need to be finalized for the `totomimi.com` launch.

## Proposed Changes

### 1. Frontend Fixes (Critical)
- **Fix Syntax Errors**: Resolve syntax issues in `src/routes/auth.tsx` and `src/routes/dashboard.tsx` that are crashing the Vite dev server.
- **Component Alignment**: Fix `OnboardingFlow` component name mismatch in `src/routes/dashboard.tsx`.
- **Duplicate Removal**: Remove duplicate component definitions identified in `src/routes/dashboard.tsx`.

### 2. Production Health & Alerts (Backend)
- **Health Checks**: Update `toto/app/server.py` to include background health checks for sync jobs, API errors, and queue delays.
- **Alerting**: Connect health check failures to the Telegram/Webhook alert system.
- **Rollback Mechanism**: Implement a one-command rollback script `toto/deploy/rollback.sh` that reverts the last deployment and database migrations if needed.

### 3. Verification & Onboarding
- **E2E Verification**: Run a full verification on the production environment (HTTPS, redirects, login, dashboard load, and Stage 0-to-1 sync) using `toto/verify_prod_e2e.py`.
- **Onboarding Flow**: Finalize the admin onboarding steps (first login, MFA enrollment, channel connection) with persistence.

## Technical Details
- **Rollback**: Uses a timestamped symlink approach or git-based revert with `supabase migration` safety checks.
- **Health Checks**: A separate thread in `server.py` will poll key metrics every 5 minutes and store results in a `health_stats` table.
- **SSR**: Fixing the syntax will allow `normalizeCatastrophicSsrResponse` to stop triggering, restoring the full dashboard UI.

## User Review Required
> [!IMPORTANT]
> The health check alerts will use the existing Telegram/Webhook configuration. Ensure these secrets are correctly set in the backend environment.
