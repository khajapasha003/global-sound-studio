# Security and Reliability Hardening Plan

Implement stronger JWT validation, CSRF protection, data export features, incident details tracking, and alert escalation rules for the Toto & Mimi Control Center.

## User-facing changes
- **Audit & Alert Export**: Download Audit Logs and Alerts as CSV files directly from the dashboard.
- **Incident Details**: View a dedicated timeline for each alert incident, showing when it was triggered, who acknowledged it, and its resolution.
- **Improved Security**: Enhanced session security with strict CSRF protection and better session handling.
- **Alert Escalation**: System will now automatically escalate unacknowledged failures to on-call (Telegram/Email) after a configurable timeout (default 15 mins).

## Technical details
- **Backend (FastAPI)**:
    - Implement `X-CSRF-Token` header validation for all state-changing requests (POST/PUT/DELETE/PATCH) in `auth.current_user`.
    - Enhance `auth.py` session handling with explicit expiry and session rotation logic.
    - Add `/api/health/checks/{id}/details` to fetch the full lifecycle of an incident.
    - Add `/api/health/export` and `/api/audit/export` for CSV generation with filters.
    - Implement `run_escalation_loop` in `health_monitor.py` to check for unacknowledged 'fail' status rows in `health_checks` older than 15 minutes.
- **Frontend (React)**:
    - Add "Export" buttons to the Alerts and Audit Log tabs.
    - Create `IncidentDetailsModal` or a dedicated view for deep-diving into health failures.
    - Ensure all `fetch` calls include the `X-CSRF-Token` header (available in the `user` object).
- **Database (SQLite)**:
    - Update `health_checks` schema to track `escalated_at` and `resolved_at`.
