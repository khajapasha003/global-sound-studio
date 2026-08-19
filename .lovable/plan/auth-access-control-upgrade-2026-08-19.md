# Auth & Access Control Upgrade

Implement robust authentication error tracking, OTP-based login, and Role-Based Access Control (RBAC) to professionalize the Control Center.

## User Improvements
- Clearer login error messages (e.g., "Invalid password", "Account locked").
- OTP (email code) fallback when 2FA is not enabled.
- "Forgot Password" flow via secure reset tokens.
- Role-based visibility: regular users see a limited dashboard, admins see system health and audit logs.

## Technical Details

### 1. Database & Backend (Python/FastAPI)
- **`app/auth.py`**:
  - Add `auth_logs` table: `id, user_id, email, ip, event (login_fail, login_ok, logout, otp_sent), reason, ts`.
  - Implement `send_otp(email)` and `verify_otp(email, code)` using a new `otp_codes` table.
  - Add `generate_reset_token(email)` for the forgot password flow.
  - Update `LoginError` to carry detailed reasons for logging.
- **`app/server.py`**:
  - New endpoints: `/api/auth/otp/send`, `/api/auth/otp/verify`, `/api/auth/forgot-password`, `/api/auth/reset-token`.
  - Add `/api/auth/logs` endpoint for the dashboard admin panel.

### 2. Frontend (React/TanStack)
- **`src/routes/auth.tsx`**:
  - Add states for OTP input and Forgot Password modes.
  - Enhance error handling to show detailed backend messages.
- **`src/routes/dashboard.tsx`**:
  - **RBAC**: Filter the `tabs` array based on `user.role`. Hide "Audit Log", "System Health", and "Users" from non-admins.
  - **Security Tab**: Add a "Login History" panel showing the new auth logs.
- **`src/routes/reset-password.tsx`**:
  - Support resetting via token if not using Supabase's built-in mailer.

### 3. Verification
- Playwright test suite to verify:
  - Wrong password shows "Invalid password" and logs it.
  - Locked account shows "Try again in X minutes".
  - Regular user cannot see or access Admin tabs (403 from backend, hidden in UI).
