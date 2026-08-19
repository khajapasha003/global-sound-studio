# Reliability & Audit Upgrade Plan

This plan implements automated testing, real-time sync progress, automated integration status, and audit log exporting.

## User Review Required

> [!IMPORTANT]
> The automated E2E tests will run in the sandbox against the local dev server. For production verification of `totomimi.com`, we'll need a test user account created in the production environment.

## Proposed Changes

### 1. Automated E2E Test Suite
- Create `/tmp/browser/toto_e2e/test_suite.py` using Playwright.
- Test cases: Login flow, Dashboard tab switching, API response validation for all tabs, and logout.
- Integration: Add a "Run E2E Tests" button in the System Health tab.

### 2. Sync Queue & Progress Tracking
- **Backend**: 
    - Add `SYNC_QUEUE` list to `toto/app/server.py` to handle concurrent sync requests.
    - Implement a background worker thread/task in `server.py` to process the queue.
    - Update `/api/sync/status` to return queue position and progress percentage.
- **Frontend**:
    - Update `IntegrationsTab` in `src/routes/dashboard.tsx` to show a progress bar and status labels (Queued/Running/Failed).

### 3. Automated Integration Status
- **Backend**:
    - Add a background polling loop in `toto/app/server.py` that checks YouTube/Instagram status every 15 minutes.
    - Implement `/api/public/webhooks/youtube` and `/api/public/webhooks/instagram` (bypassing auth) for future push updates.
- **Frontend**:
    - Use a 30-second polling interval in the `IntegrationsTab` to keep the UI fresh without manual clicks.

### 4. Audit Log Export
- **Backend**:
    - Add `/api/audit/export` endpoint in `toto/app/server.py`.
    - Generate CSV content from `audit_logs` (Supabase) or `events` (SQLite) with proper headers.
- **Frontend**:
    - Add an "Export CSV" button to the `AuditLogTab` in `src/routes/dashboard.tsx`.

## Technical Details

### Backend (Python/FastAPI)
- `toto/app/server.py`:
    - New global `SYNC_QUEUE = []`.
    - `sync_worker()` background task.
    - New endpoints: `GET /api/sync/queue`, `POST /api/sync/trigger`, `GET /api/audit/export`.
- `toto/app/auth.py`: Ensure `require_admin` is enforced on trigger/export.

### Frontend (React/TanStack)
- `src/routes/dashboard.tsx`:
    - State management for sync progress.
    - CSV download logic using `Blob` and `URL.createObjectURL`.

### Verification Plan
- Run the new E2E test suite locally: `python3 /tmp/browser/toto_e2e/test_suite.py`.
- Manually trigger a sync and verify the progress bar.
- Export audit log and verify CSV structure.
