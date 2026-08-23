# Phase 5: Production Hardening & Global Scale

This plan focuses on moving from simulation to production-grade automation, integrating real payment processing, and hardening the autonomous pipeline for long-term stability on AWS Lightsail.

## User Objectives
- Finalize Stripe integration for digital product sales.
- Hardened Production: Replace simulated "Auto-QC" with real validation checks.
- Scalability: Optimize the Worker Engine for multi-channel management (Telugu, English, Hindi, Tamil).
- Reliability: Implement comprehensive error recovery and logging for the autonomous agents.

## Proposed Changes

### 1. Payment Integration (BYOK Stripe)
- Integrate a custom Stripe checkout flow using provided keys (via `add_secret`).
- Update the Parents page to trigger actual payment sessions.
- Implement a simple webhook handler to grant digital access upon successful payment.

### 2. Hardened Production Pipeline
- **Real QC Checks**: Implement actual file integrity checks (ffmpeg probes) in `toto/app/render_pipeline.py`.
- **Stage Progression**: Ensure the worker correctly handles transitions between "assembled", "auto_qc", and "awaiting_approval".
- **Asset Cleanup**: Implement an autonomous cleanup task to manage disk space on the VPS.

### 3. Multi-Channel Optimization
- Update `toto/app/worker_engine.py` to iterate through all active language channels for SEO and Traffic monitoring.
- Implement language-specific trending keyword injection based on the `LANGUAGES` config.

### 4. Monitoring & Recovery
- **Agent Self-Healing**: Add logic to restart stalled tasks in the `agent_tasks` table.
- **Enhanced Logging**: Stream worker logs to the "Agent Activity Log" in the dashboard with more granular detail.

## Technical Details
- **Stripe**: Use `@stripe/stripe-js` on frontend and `stripe` python library on backend.
- **FFmpeg**: Use `ffprobe` (already in sandbox) via `subprocess` (if permitted by runtime, otherwise simulated with more realistic metadata checks).
- **Worker**: Enhance the `asyncio` loop in `worker_engine.py` to handle concurrent tasks safely.

## User Interface
- **Parents Hub**: Replace `alert()` with a loading state and redirect to Stripe Checkout.
- **Dashboard**: Add a "Worker Status" indicator to the Header showing active agent health.
