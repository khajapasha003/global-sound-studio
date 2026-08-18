# Build Phase 2: Control Center & Supabase Integration

This plan implements the architectural shift from a local SQLite-backed pipeline to a hosted Supabase-backed "Control Center." It includes the database schema, authentication, storage integration, and dashboard functionality.

## User-Facing Changes
- **Control Center Dashboard**: A new admin dashboard at `/dashboard` (replacing/evolving the old static one) for managing songs, videos, and pipeline status.
- **Hosted Data**: Pipeline data now lives in the cloud, accessible from anywhere.
- **Admin Authentication**: Secure login for the single administrator.
- **Storage**: Thumbnails and videos are stored in the cloud.

## Technical Details

### 1. Database Schema (Supabase)
Create the core tables in the `public` schema, matching the existing `app/db.py` logic:
- `songs`: Production metadata.
- `videos`: Language-specific versions and their pipeline stages.
- `shorts` & `ig_posts`: Distribution tracking.
- `video_stats` & `channel_stats`: Analytics.
- `events`: Audit trail for the pipeline.
- `mla_rollout`: Tracking the multi-language audio transition gates.

### 2. Authentication
- Enable email/password and Google auth in Lovable Cloud.
- Set RLS policies to restrict read/write access to the single authenticated admin.

### 3. Storage Integration
- Create a `media` bucket in Supabase Storage.
- Define folders for `thumbnails` and `videos`.

### 4. Python Pipeline Update
- Update `toto/app/db.py` to support a `STORAGE_BACKEND=supabase` mode.
- Use the Supabase REST API (via `httpx`) to perform CRUD operations from the Python engine.
- Update `toto/app/youtube_stats.py` to write results to Supabase.

### 5. Control Center Dashboard (TanStack Start)
- **Overview**: Stats tiles and pipeline funnel chart.
- **Pipeline Board**: Kanban-style view of videos across stages.
- **Calendar**: Upcoming publication schedule.
- **New Song**: Form to initiate productions.

## Implementation Steps

### Phase 2A: Database & Storage (Supabase)
1. Create and run migrations for all tables.
2. Grant permissions and enable RLS.
3. Create the `media` storage bucket.

### Phase 2B: Auth & Site Deployment
1. Configure social login (Google).
2. Set up the `/dashboard` route with an auth gate.

### Phase 2C: Python Backend Wiring
1. Modify `toto/app/db.py` to interface with Supabase.
2. Update the local configuration to point to the hosted backend.

### Phase 2D: Dashboard UI
1. Implement the Overview and Pipeline tabs in React.
2. Connect the "New Song" form to the Supabase backend.
