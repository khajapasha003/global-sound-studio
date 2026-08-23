# Phase 8: Intelligence & Sustained Revenue

Implementation of the intelligence layer and revenue hardening for the Toto & Mimi platform.

## 1. Real Analytics Loop
- **Action:** Scaffold `toto/app/youtube_agent.py` to fetch real metrics (views, RPM, retention) via YouTube Data API.
- **Action:** Update `WorkerEngine` to ingest these metrics into the `video_performance` table.
- **Action:** Tune `SEOAgent` to prioritize languages based on actual RPM/Revenue instead of simulated growth.

## 2. Content Intelligence (Idea Agent)
- **Action:** Implement `IdeaAgent` in `toto/app/worker_engine.py`.
- **Action:** Create logic to mine top-performing themes (e.g., "Colors" vs "Numbers") and auto-generate new song topics in the `songs` table.

## 3. Operations Hardening
- **Action:** Create `src/routes/api/public/health-check.ts` for zero-downtime deployment monitoring.
- **Action:** Add disk/CPU monitoring logic to `WorkerEngine` with Telegram alerts for the VPS.
- **Action:** Automate a daily audit export (CSV) of all revenue and task logs.

## 4. Growth Distribution
- **Action:** Expand social distribution to auto-post viral clips to Instagram and Facebook.
- **Action:** Wire attribution tracking so "Parent Premium" conversions show the referring social post.

## Technical Details
- **Backend:** Python/FastAPI updates for `WorkerEngine` and new `youtube_agent`.
- **Database:** Additional indices for performance querying on `video_performance`.
- **UI:** New "Idea Lab" and "Attribution" cards in the Dashboard's Command Center.
