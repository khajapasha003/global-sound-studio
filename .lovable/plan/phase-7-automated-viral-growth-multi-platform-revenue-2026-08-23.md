# Phase 7: Automated Viral Growth & Multi-Platform Revenue

This phase hardens the "Pro Level" system by focusing on viral short-form content generation and direct multi-platform revenue synchronization.

## User Objectives
- Harden Phase 6 expansion.
- Automate "Shorts/Reels" extraction from long-form videos.
- Implement real-time revenue syncing between Stripe and the Dashboard.
- Enhance AI "Mental Models" for agents (Self-correction logs).

## Proposed Changes

### 1. Viral Shorts Engine (Automation)
- **Auto-Clipper Agent**: A new worker task that uses FFmpeg to extract viral segments (chorus, dance breaks) identified by the Marketing Agent.
- **Cross-Platform Scheduler**: Automate the "ig_status" and "tt_status" transitions in the database.

### 2. Revenue Hardening
- **Stripe Live Sync**: Move from simulated checkout to live event handling (webhook scaffolding).
- **Revenue Forecasting**: AI-driven prediction of monthly revenue based on current lead conversion trends.

### 3. Agent Intelligence (Command Center)
- **Decision Logs**: Agents will now log *why* they chose specific keywords or segments (e.g., "SEO Agent: Selecting 'bal geet' due to 15% upward trend in Hindi market").
- **Auto-Recovery v2**: Enhanced self-healing that clears VPS temp files if a render fails due to disk space.

### 4. UI/UX Refinement
- **Command Center Terminal**: Enhanced with "Agent Thoughts" stream.
- **Mobile Admin**: Optimized dashboard view for managing the "Revenue Moto" on the go.

## Technical Details
- **Worker Engine**: Add `clip_viral_segments` task to `WorkerEngine`.
- **Database**: Add `agent_reasoning` column to `agent_tasks`.
- **Server Functions**: Implement real Stripe webhook handlers under `src/routes/api/public/stripe-webhook.ts`.

## User Interface
- "Viral Growth" metrics in the Revenue tab.
- Live "Agent Reasoning" toggle in the Command Center.
