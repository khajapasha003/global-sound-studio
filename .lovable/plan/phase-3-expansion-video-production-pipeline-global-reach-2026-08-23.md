# Phase 3 Expansion: Video Production Pipeline & Global Reach

Next steps for growth focusing on automating the content lifecycle and expanding into new markets with Multi-Language Audio (MLA).

## User Interface

### 1. Hero Text Verbatim Update
- Update `src/routes/index.tsx` hero section with the requested verbatim text.

### 2. Global Video Explorer
- Create `src/routes/video-hub.tsx` as a searchable, multi-language video repository.
- Add language toggles to let parents preview how songs sound in different languages (English, Telugu, Hindi, Tamil).

### 3. Production Status Dashboard
- Add a "Production Pipeline" tab to the admin dashboard.
- Display status of upcoming videos (Rendering, Translating, Published).

## Backend (FastAPI / Sync Engine)

### 1. Multi-Language Audio (MLA) Automation
- Enhance `toto/app/sync_engine.py` to support automatic audio track synchronization for YouTube MLA.
- Create a mock metadata mapping for translated titles and descriptions.

### 2. Video Rendering Pipeline
- Scaffold `toto/app/render_pipeline.py` to simulate the "Magic Box" rendering process.
- Track render times and resource usage.

### 3. Advanced Marketing Agents
- Implement the "Distribution Agent" in `toto/app/marketing_agent.py` to auto-schedule posts on Instagram and Facebook via meta graph API stubs.

## Database & Analytics

### 1. Performance Heatmaps
- Add `video_performance` table to track views/engagement across different platforms from the sync engine.
- Surface "Top Performing Region" in the dashboard.

## Technical Details

- **Video API**: Use a unified schema for video metadata across all platforms.
- **MLA**: Leverage YouTube's latest API capabilities for multi-language audio tracks.
- **Architecture**: Move toward a micro-service approach for the heavy rendering tasks to ensure VPS stability.
