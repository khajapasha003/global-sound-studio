# Toto & Mimi Control Center: Reliability & Audit Upgrade

Implement a professional manual sync system, integration status tracking, admin audit logs, and a real-time health dashboard.

## User Review Required

> [!IMPORTANT]
> The audit logs and role changes will be stored in Supabase for persistence. Manual sync triggers will call the Python backend to perform the actual YouTube/Instagram API operations.

## Proposed Changes

### 1. Manual Sync & Integration Status
- Add `/api/sync/status` to Python backend to report last sync times and platform states.
- Add `/api/sync/trigger` with retry/backoff logic to force a fresh sync of YT/IG data.
- New **Integrations** tab in React Dashboard:
  - Cards for YouTube and Instagram.
  - "Sync now" button with loading states and detailed error reporting.
  - Per-platform health indicators (Connected/Error/Unauthorized).

### 2. Admin Audit Log
- Create `audit_logs` table in Supabase:
  - `actor_id` (UUID), `action` (text), `resource` (text), `metadata` (jsonb), `created_at` (timestamptz).
- Record logs for:
  - Role changes (from Phase 4).
  - Integration sync triggers.
  - Video stage transitions and scheduling.
- New **Audit Log** tab in Dashboard to view these records.

### 3. Health & Latency Dashboard
- Add `/api/health/stats` to report:
  - API Latency (from middleware).
  - Uptime (since process start).
  - Queue depth for sync tasks.
- New **System Health** tab in Dashboard:
  - Real-time charts for latency.
  - Status list for all critical routes.
  - Alert badges for queued failures.

### 4. End-to-End Verification
- Update `toto/verify_live.py` to check authenticated `/api` routes and the health stats endpoint.
- Add a "System Check" button to the Dashboard to run this verification on demand.

## Technical Details

### Supabase Schema Updates
```sql
CREATE TABLE public.audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    actor_id UUID REFERENCES auth.users(id),
    action TEXT NOT NULL,
    resource TEXT,
    payload JSONB,
    created_at TIMESTAMPTZ DEFAULT now()
);

GRANT SELECT ON public.audit_logs TO authenticated;
GRANT INSERT ON public.audit_logs TO authenticated;
GRANT ALL ON public.audit_logs TO service_role;

ALTER TABLE public.audit_logs ENABLE ROW LEVEL SECURITY;
CREATE POLICY "Admins can view all logs" ON public.audit_logs FOR SELECT TO authenticated USING (public.has_role(auth.uid(), 'admin'));
CREATE POLICY "Anyone can insert logs" ON public.audit_logs FOR INSERT TO authenticated WITH CHECK (true);
```

### Python Backend Changes
- **app/server.py**: New endpoints for `/api/sync/status`, `/api/sync/trigger`, and `/api/health/stats`.
- **app/auth.py**: Update `require_admin` to log actions to Supabase `audit_logs`.
- **pipeline/upload.py**: Enhance error reporting for YT integration to surface to the UI.
