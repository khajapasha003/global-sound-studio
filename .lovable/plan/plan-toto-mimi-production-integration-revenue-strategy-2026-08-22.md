# Plan: Toto & Mimi Production Integration & Revenue Strategy

Integrate the local FastAPI backend with the public `totomimi.com` dashboard, resolve service configuration issues, and establish a revenue-focused growth strategy.

## User Review Required

> [!IMPORTANT]
> The revenue strategy requires your approval on the specific monetization mix (Ads vs. Merchandise vs. Licensing).

## Proposed Changes

### 1. Integration & Infrastructure
- **Unified Auth**: Merge the FastAPI session system with the Supabase dashboard to allow a single login across both environments.
- **Port 8000 Mapping**: Update Nginx to correctly proxy `/api` requests to the local `uvicorn` process (8000) while serving the frontend via SSL.
- **Command Tunneling**: Provide a unified `toto/deploy/tunnel.sh` for easy local development port forwarding.

### 2. Service Configuration ("1 service not configured")
- **Sync Engine Repair**: Fix the `jobs` table dependency in the health monitor to ensure the background sync service is recognized as "Configured".
- **Auto-Provisioning**: Update `full_deploy.sh` to automatically create necessary SQLite tables and demo data if they are missing.

### 3. Revenue Strategy (Moto)
- **Phase A: YouTube Maximization**: Multi-language audio (MLA) tracks on a single channel to aggregate views and trigger YouTube Partner Program revenue faster.
- **Phase B: Direct Engagement**: Capture parent emails/WhatsApp via the new marketing site for direct-to-consumer sales (e.g., printable learning kits).
- **Phase C: Licensing/Merch**: Prepare assets (Toto & Mimi character art) for future physical merchandise or digital stickers.

## Technical Details

- **Nginx**: Add `proxy_pass http://127.0.0.1:8000` for all `/api/internal` routes.
- **Auth**: Implement `AuthMiddleware` in FastAPI that validates Supabase JWTs.
- **Health**: Update `toto/app/health_monitor.py` to correctly probe the `sync_engine` status.

## Revenue Steps (Clear & One-by-One)
1. **MLA Launch**: Upload first Telugu+English video with high-retention "Tenglish" lyrics.
2. **Alert Setup**: Enable WhatsApp alerts for new songs to drive instant view spikes.
3. **AdSense Optimization**: Target high-CPM kids' categories through specific tags and descriptions.
4. **Lead Capture**: Integrate the `NewsletterForm` with a lead-magnet (e.g., "Free Toto Coloring Page") to build the email list.
