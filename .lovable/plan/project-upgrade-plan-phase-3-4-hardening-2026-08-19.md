# Project Upgrade Plan - Phase 3 & 4 Hardening

This plan covers verification of the live deployment, implementation of Sentry error tracking, an onboarding flow for the Control Center, and role-based access control (RBAC) in both the Python backend and Supabase.

## User Review Required

> [!IMPORTANT]
> To implement Sentry, please provide a **Sentry DSN** for the React frontend and a **Sentry DSN** (or the same one) for the Python backend. You can get these by creating a project at [sentry.io](https://sentry.io/).

- Do you want separate Sentry projects for the Website and the Control Center?
- For the onboarding flow, should it be a step-by-step modal or a persistent "Get Started" checklist in the dashboard?

## Proposed Changes

### 1. Deployment Verification & API Health
- Create a `verify_live.py` script to check `totomimi.com/api/health/live` and basic connectivity.
- Update the Dashboard's "Settings" tab to actually fetch and display real connectivity status from the `/api/health` endpoint instead of hardcoded data.

### 2. Error Tracking (Sentry)
- **Frontend (React):**
  - Install `@sentry/react`.
  - Initialize Sentry in `src/main.tsx` (or `src/router.tsx`).
  - Add Sentry Error Boundary to `src/routes/__root.tsx`.
- **Backend (Python):**
  - Install `sentry-sdk`.
  - Initialize Sentry in `toto/app/server.py` and `toto/pipeline/worker.py`.
  - Capture exceptions in critical sync loops (YouTube/Instagram).

### 3. Dashboard Onboarding Flow
- Create `src/components/onboarding/OnboardingWizard.tsx`.
- Implement a 3-step guide:
  1. **Connect YouTube:** Link to the settings page/instructions.
  2. **API Keys:** Check for Anthropic/Leonardo/Kling keys.
  3. **First Video:** Guide the user to "New Song" tab.
- Use `localStorage` to track if the onboarding has been completed.

### 4. Admin and User Roles
- **Supabase (RBAC):**
  - Create `public.user_roles` table (User Roles security pattern).
  - Add `has_role` security definer function.
  - Update RLS policies to check for `admin` role for write operations.
- **Python Backend:**
  - Update `toto/app/auth.py` to support `role` field in the `users` table.
  - Enhance `require_admin` dependency to strictly check the user's role.
  - Add a "User Management" tab in Settings (admin only) to manage other accounts.

## Technical Details

### RBAC Implementation
```sql
CREATE TYPE public.app_role AS ENUM ('admin', 'viewer');
CREATE TABLE public.user_roles (
    user_id UUID REFERENCES auth.users(id) ON DELETE CASCADE PRIMARY KEY,
    role app_role NOT NULL DEFAULT 'viewer'
);
-- RLS and Grant statements follow...
```

### Python Role Check
```python
def require_admin(user: dict = Depends(require_user)):
    if user.get("role") != "admin":
        raise HTTPException(403, "Admin privileges required")
    return user
```

### Sentry Initialization (Python)
```python
import sentry_sdk
sentry_sdk.init(
    dsn=os.getenv("SENTRY_DSN"),
    traces_sample_rate=1.0,
    profiles_sample_rate=1.0,
)
```
