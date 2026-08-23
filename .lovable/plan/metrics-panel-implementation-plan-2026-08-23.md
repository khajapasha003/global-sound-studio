# Metrics Panel Implementation Plan

Implement a metrics panel in the dashboard showing uptime, last deploy time, deploy status history, and health-check latency.

## User Review Required

> [!IMPORTANT]
> This plan implements a new metrics panel in the `Overview` tab of the dashboard. It requires backend updates to track deployment history and uptime.

- **UI Location**: The metrics panel will be placed in the `Overview` tab of `src/routes/dashboard.tsx`, below the stats cards.
- **Verbatim Text**: The requested command will be written into the `h1` of `src/routes/index.tsx`.

## Proposed Changes

### Backend (FastAPI)

#### [Feature] Track Deployments
- Update `toto/app/db.py` to add a `deployments` table if it doesn't exist.
- Modify `toto/deploy/full_deploy.sh` to log a successful deployment to the database at the end of the script.
- Update `toto/app/health_monitor.py` to calculate system uptime (FastAPI process start time).

#### [API] New Metrics Endpoints
- Add `GET /api/system/metrics` to `toto/app/server.py` returning:
  - `uptime`: Seconds since FastAPI started.
  - `last_deploy`: Timestamp of the latest successful deployment.
  - `deploy_history`: List of last 5 deployments.
  - `latency_stats`: Average and max latency from recent health checks.

### Frontend (TanStack Start)

#### [UI] Dashboard Metrics Panel
- Create a `MetricsPanel` component in `src/routes/dashboard.tsx`.
- Use `useQuery` to fetch data from `/api/system/metrics`.
- Display Uptime (formatted as days/hours/mins).
- Display Last Deploy Time and a mini-timeline of the last few deploys.
- Display a sparkline or simple bar chart for health-check latency.

#### [UI] Verbatim Text Update
- Update `src/routes/index.tsx` hero `h1` with the user's requested string.

## Technical Details

- **Uptime Calculation**: Use `psutil` if available or simply store `START_TIME = time.time()` in `server.py`.
- **Database Schema**:
  ```sql
  CREATE TABLE IF NOT EXISTS deployments (
      id INTEGER PRIMARY KEY AUTOINCREMENT,
      ts TEXT NOT NULL,
      rev TEXT,
      status TEXT NOT NULL
  );
  ```
- **Deployment Logging**: The `full_deploy.sh` script will run a one-liner `sqlite3` command to insert into the `deployments` table.

## Verification Plan

### Automated Tests
- Run a python script to verify the new `/api/system/metrics` endpoint returns valid JSON.
- Run Playwright to confirm the Metrics Panel is visible and populated in the dashboard.

### Manual Verification
- Check the dashboard `Overview` tab to see the new metrics widgets.
- Confirm the `src/routes/index.tsx` hero text is updated.
