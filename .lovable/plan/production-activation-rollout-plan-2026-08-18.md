# Production Activation & Rollout Plan

## Phase 1: Secrets & Production Run
1. **Pipeline Activation**: Wire environment variables (Anthropic, Leonardo, Kling, Telegram) into the Python pipeline.
2. **End-to-End Walk**:
   - Create a real song in the Control Center.
   - Walk it through stages to `approved`, then `scheduled`.
   - Mocking or using available secrets to confirm flow.
3. **Publishing Verification**: Confirm YouTube and Instagram status updates correctly in the dashboard.

## Phase 2: Analytics & Stats
1. **YouTube Stats**: Run `sync_all()` from `toto/app/youtube_stats.py` to pull real metrics (views, subscribers).
2. **Data Verification**: Confirm `video_stats` and `channel_stats` rows are recorded in Supabase.

## Phase 3: MLA Rollout Tracker
1. **Stage 0 Measurement**: Record a retention score entry for the current test song in the `mla_rollout` table.
2. **Unlock Stage 1**: Ensure the dashboard reflects the transition from Stage 0 to Stage 1 based on retention data.

## Phase 4: Public Site Deployment
1. **GoDaddy Pointing**: Confirm domain configuration (totomimi.com).
2. **Channel Buttons**: Update `src/routes/index.tsx` and `src/components/Layout.tsx` to point to the official YouTube channels.

## Implementation Details
- Use `toto/prod_run.py` (simulated if keys missing) to verify the pipeline logic.
- Execute SQL to insert MLA rollout data.
- Update React components for real channel links.
