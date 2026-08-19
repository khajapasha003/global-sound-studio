# Production Hardening & Admin Suite Implementation

Implement production-ready admin settings, automated smoke testing, and health alerts.

## User Review Required

> [!IMPORTANT]
> This plan modifies production-critical files (`auth.py`, `server.py`). The dashboard will dynamically switch between HTTP (port 8000) and HTTPS based on the environment to prevent mixed-content errors.

- **FastAPI Backend (8000)**: Used for all business logic, auth, and pipeline management.
- **Vite Frontend (8080)**: Used for the React dashboard.
- **Nginx**: Proxies public traffic to the backend/frontend on AWS Lightsail.

## Proposed Changes

### Backend Infrastructure (FastAPI)

#### Authentication Enhancements (`toto/app/auth.py`)
- Update `log_auth` to support JSON `metadata` field, enabling rich historical audit logs.
- Synchronize database schema for `auth_logs` to include the metadata column if missing.

#### Admin Control API (`toto/app/server.py`)
- Add `/api/admin/config` (GET/POST) for dynamic management of:
    - Primary Domain
    - Telegram Alert Tokens
    - SMTP Email Settings
    - Alert Webhook URLs
- Add `/api/admin/smoke-test` (POST) to trigger manual E2E verification from the UI.
- Wire up periodic hourly smoke tests in the backend lifespan.

#### Health Monitoring (`toto/app/health_monitor.py`)
- Implement `run_smoke_test_background` to persist E2E results to the audit log.
- Add robust error alerting via SMTP for failed health checks or smoke tests.

### Dashboard UI (React)

#### Dynamic API Switching (`src/routes/dashboard.tsx`)
- Replace hardcoded `localhost:8000` URLs with a dynamic `API_HOST` variable.
- `API_HOST` will resolve to `https://totomimi.com` in production and `http://localhost:8000` in local dev.

#### Admin Settings Tab
- Build a new "Settings" tab for managing VPS-level configuration without SSH access.
- Include forms for updating alert recipients and system secrets.

#### System Health Tab
- Add a "Run Smoke Test" action with a real-time progress indicator.
- Display a summary of the latest E2E run (API, DB, Frontend status).

### Documentation & Verification
- Update `docs/HANDOVER.md` with instructions for the new admin UI.
- Run a final verification pass using the sandbox Playwright to ensure `/api` routes are HTTPS-compliant.

## Technical Details

- **Integrity**: Audit logs are HMAC-signed; the UI will show a warning if tampering is detected.
- **Persistence**: All dynamic config is stored in a `config` table in the SQLite database.
- **Security**: The `/api/admin/*` endpoints are protected by a strict `require_admin` dependency.
