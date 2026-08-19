# Phase 4 Implementation Plan: Advanced Security & Operational Readiness

This plan completes the "Phase 4: Automation and Scaling" by implementing critical security controls (MFA, session management), operational tools (MLA Wizard, Stage 0 monitoring), and a robust deployment smoke test suite.

## User Review Required

> [!IMPORTANT]
> **Authentication Notice**: MFA will be mandatory for admin dashboard access once configured. Ensure you have an authenticator app (Google Authenticator, Authy) ready for setup.
> **Deployment Notice**: The smoke test suite requires the local FastAPI backend to be reachable.

## Proposed Changes

### 1. Advanced Authentication & Security
- **MFA Enrollment UI**: Finalize the `MFASetupTab` in the dashboard for TOTP provisioning.
- **Session Revocation**: Implement the `SessionsTab` to view and revoke active sessions by IP/User-Agent.
- **Audit Hardening**: Ensure all auth events (logins, revokes, purges) are cryptographically signed in the `auth_logs` table.

### 2. MLA Operations & Stage 0 Monitoring
- **MLA Wizard**: Complete the `MLAWizard` component with real-time job status polling and file validation progress.
- **Stage 0 Dashboard**: Refine the `Stage0Status` component in the `OverviewTab` to show real retention data from `youtube_stats.py`.
- **Validation Reports**: Enable CSV/PDF report downloads for track alignment (BPM, chorus drift).

### 3. Production Readiness & Health
- **Health Dashboard**: Complete the `HealthCheckTab` to monitor DNS (GoDaddy), SSL, DB, and API connectivity.
- **Automated Alerts**: Connect security alerts (lockouts, tampering) to Telegram/Webhooks via `auth.py`.
- **Smoke Tests**: Deploy `toto/smoke_test.py` as an admin-triggered diagnostic tool in the dashboard.

### 4. Code Cleanup & Reliability
- Resolve React component duplication in `src/routes/dashboard.tsx`.
- Standardize `API_HOST` usage across all frontend tabs.
- Fix remaining TypeScript and build errors in `dashboard.tsx`.

## Technical Details

- **Backend (FastAPI)**:
  - `toto/app/auth.py`: Add `verify_totp`, `revoke_session`, and `sign_audit_log` logic.
  - `toto/app/server.py`: Add `/api/auth/mfa/*` and `/api/auth/sessions/*` endpoints.
- **Frontend (React)**:
  - `src/routes/dashboard.tsx`: Consolidate tabs, fix `API_HOST` scope, and implement polling hooks for jobs.
  - `src/router.tsx`: Ensure auth guards correctly handle both Supabase and FastAPI sessions.
- **Operational Tools**:
  - `toto/smoke_test.py`: Lightweight E2E script using `playwright` (or `requests` if binary deps fail) to verify production status.

## Verification Plan

1. **Auth Suite**:
   - Verify login -> MFA setup -> MFA login flow.
   - Verify session revocation kills active browser sessions.
   - Verify tamper-detection flags manual database edits.
2. **MLA Suite**:
   - Trigger a mock MLA run and verify progress bar updates.
   - Download a validation report and verify CSV structure.
3. **Health Suite**:
   - Run the health check from the dashboard and verify all checks (DNS, DB, API) pass.
   - Verify Telegram alerts trigger on failed login attempts.
