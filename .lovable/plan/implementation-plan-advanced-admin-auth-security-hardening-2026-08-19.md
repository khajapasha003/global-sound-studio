# Implementation Plan - Advanced Admin Auth & Security Hardening

This plan outlines the steps to implement TOTP-based MFA, suspicious event alerts, audit trails for session revocation, and log retention controls in the Toto & Mimi Control Center.

## User Interface Changes

### MFA Enrollment & Management
- **New Tab: Security / MFA Setup** in the dashboard settings area.
- **TOTP Provisioning**: Generate a secret, display a QR code (using `otpauth` URI), and provide manual entry code.
- **Verification Step**: Require a valid code from the authenticator app to enable MFA.
- **Backup Codes**: Generate and display 8-10 high-entropy recovery codes for emergency access.
- **Recovery Instructions**: Clear guidance on what to do if the device is lost.

### Session Management Enhancements
- **Revocation Audit**: When a session is revoked, log the action specifically as `session_revoked`.
- **Auth Logs UI Update**: Add "Revoked By" and "Revocation Timestamp" columns (or include in details) to the Auth Logs table.
- **Retention Controls**:
    - Add a "Retention Management" section in the Auth Logs tab.
    - Display the date range of current logs.
    - Button to "Verify Log Integrity" and "Trigger Manual Purge" (admin-only).

## Backend (Python/FastAPI) Changes

### Authentication & MFA (`toto/app/auth.py`)
- **Schema Update**:
    - Add `backup_codes` column to `users` table (JSON-serialized hashed codes).
    - Add `revoked_by_id` to `sessions` table.
- **Alert System**:
    - Implement `_trigger_security_alert` to support Webhooks (POST to a configured URL) and Email (placeholder/SMTP).
    - Thresholds: 5 failed logins, 3 OTP rate limits, any administrative session revocation.
- **Revocation Logic**: Update `revoke_session` to accept `revoked_by_id`.

### API Layer (`toto/app/server.py`)
- **New Endpoints**:
    - `POST /api/auth/2fa/verify-enable`: Verifies the first TOTP code and finalizes enrollment.
    - `GET /api/auth/backup-codes`: Returns backup codes for the user.
    - `POST /api/auth/logs/purge`: Manually triggers the retention purge.
    - `POST /api/auth/alerts/configure`: Admin endpoint to set webhook URL.
- **Integrity Check**: Enhance the existing `verify_log_integrity` to return more detailed status (date range, total records).

## Database Migrations
- Update `users` table for `backup_codes`.
- Update `sessions` table for `revoked_by_id`.
- Ensure `GRANT`s are maintained if any new tables are added (though using existing ones primarily).

## Verification Plan
- **Automated Tests**:
    - Extend `toto/e2e_security_test.py` to cover:
        - MFA enrollment flow.
        - Successful login with backup codes.
        - Webhook alert firing on lockout.
        - Session revocation audit trail validation.
- **Manual Verification**:
    - Verify QR code scanning works with Google Authenticator / Authy.
    - Test CSV export includes the new audit fields.
