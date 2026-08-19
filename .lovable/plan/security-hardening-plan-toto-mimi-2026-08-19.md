# Security Hardening Plan - Toto & Mimi

Identify and fix security findings based on a professional application standard (Phase 3 readiness).

## Core Fixes

### 1. Unified Security Headers
Implement a centralized security middleware in the TanStack Start entry point to ensure all routes (Public Site and Control Center) are protected.
- **CSP**: Restrict to 'self', YouTube embeds, and trusted fonts/styles.
- **HSTS**: Enforce HTTPS for production.
- **X-Frame-Options**: Prevent clickjacking (DENY).
- **X-Content-Type-Options**: Prevent MIME sniffing (nosniff).
- **Referrer-Policy**: Protect user privacy.

### 2. Secrets Handling & Validation
- **Pickle to JSON**: Migrate YouTube token storage from `pickle` to `json` to prevent arbitrary code execution vulnerabilities.
- **Environment Validation**: Enhance `verify_deployment.py` to check for specific weak configurations (e.g., placeholder keys).

### 3. API Hardening
- **Rate Limiting (Mock)**: Ensure the backend `auth.py` continues to enforce account lockouts (already partially implemented, will verify).
- **CSRF Verification**: Ensure CSRF tokens are strictly enforced on all write operations in both React and FastAPI layers.

### 4. Database Security
- **RLS Verification**: Double-check that all Supabase tables have RLS enabled with appropriate policies (Admin-only where necessary).

## Technical Details
- Modify `src/server.ts` to add security headers to the global fetch handler.
- Update `toto/pipeline/upload.py` to use `json` instead of `pickle` for `token.json`.
- Add a new migration to ensure RLS is enabled on all tables if not already present.
- Create a `@security-memory` update with the fixes.

## User Review Required
> [!IMPORTANT]
> The change from `pickle` to `json` for YouTube tokens will invalidate existing `token.json` files. You will need to re-authenticate your YouTube channels (one-time browser flow) after this change.
