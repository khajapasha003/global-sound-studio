# DNS Status Alerts & Configuration

Implement configurable alerts for DNS and SSL status changes on the dashboard, allowing administrators to receive notifications via email or webhooks when A-records, resolved IPs, or SSL validity changes.

## User-Facing Changes
- **Alert Configuration Section**: A new "Alert Settings" area within the DNS Status tab.
- **Configurable Targets**: Inputs for email addresses and webhook URLs (e.g., Slack/Discord).
- **Notification Types**: Toggleable alerts for:
  - DNS A-record changes (IP mismatch).
  - SSL certificate expiration or invalidation.
- **Visual Status**: Indicator showing which alert channels are active.

## Technical Details
- **Persistence**: Store alert configurations in a new `dns_alert_configs` table in the database.
- **Backend Notification Logic**:
  - Extend `getDnsStatus` or create a background job to compare current status with previous known status.
  - Trigger SMTP emails using existing FastAPI alert infrastructure.
  - POST JSON payloads to configured webhook URLs.
- **Frontend State**:
  - New sub-component `DNSAlertSettings` in `src/routes/dashboard.tsx`.
  - Use `useQuery` and `useMutation` for CRUD on alert settings.
- **Security**: Validate all inputs (emails, URLs) and ensure only admins can modify these settings.

## Roadmap
1. Create `dns_alert_configs` table via Supabase migration.
2. Implement backend API endpoints for saving/fetching alert configurations.
3. Update `getDnsStatus` (or a dedicated server function) to handle status change detection and notification triggering.
4. Build the "Alert Settings" UI in the DNS Status tab.
5. Verify end-to-end alerting by simulating a DNS/SSL failure.
