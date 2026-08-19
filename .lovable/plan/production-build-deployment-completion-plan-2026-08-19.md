# Production Build & Deployment Completion Plan

Complete the final bridge between the development environment and the user's AWS Lightsail production environment (`35.154.47.136`). This plan focuses on repository connectivity, final security configuration, and the "one-command" deployment readiness requested by the user.

## User Review Required

> [!IMPORTANT]
> The user must run the final `full_deploy.sh` script on the server to activate HTTPS and start the services. This plan prepares all the necessary code and configuration to make that process seamless.

## Proposed Changes

### 1. Repository & Deployment Automation
- **`toto/deploy/full_deploy.sh` Refinement**:
    - Ensure it correctly handles the `STORAGE_BACKEND` environment variable for Supabase vs SQLite switching.
    - Add a check for the `client_secret.json` required for YouTube OAuth.
- **`toto/deploy/repair_repo.sh`**:
    - Ensure it sets up the `origin` remote to the user's GitHub repo: `https://github.com/khajapasha003/TotoAndMimi`.

### 2. Dashboard Production Hardening
- **Dynamic API Base URL**:
    - Update `src/routes/dashboard.tsx` to use a dynamic API base URL instead of hardcoded `localhost:8000`. It will detect if it's running in production and point to `https://totomimi.com`.
- **Media Serving**:
    - Ensure the FastAPI backend (`toto/app/server.py`) correctly handles CORS and headers when serving rendered videos/thumbnails to the React dashboard in a production environment.

### 3. Production Readiness & Verification
- **`verify_live.py` Enhancement**:
    - Add checks for DNS propagation (`totomimi.com` -> `35.154.47.136`).
    - Verify SSL certificate validity via Nginx status.
- **`docs/FINAL_STEPS.md`**:
    - Create a concise, copy-pasteable guide for the user to execute the final deployment.

## Technical Details

### Environment Variable Requirements
The following keys must be present in `/etc/toto.env` (or the project `.env`) on the server:
- `STORAGE_BACKEND=supabase`
- `VITE_SUPABASE_URL`
- `SUPABASE_SERVICE_ROLE_KEY`
- `TELEGRAM_BOT_TOKEN`
- `TELEGRAM_CHAT_ID`
- `ANTHROPIC_API_KEY`
- `LEONARDO_API_KEY`
- `KLING_ACCESS_KEY`
- `KLING_SECRET_KEY`

### Nginx Configuration
Update `toto/deploy/nginx-toto.conf` to include strict CSP and HSTS headers tailored for `totomimi.com`.
