---
name: Security Fixes 2026-08-19
description: Hardened Toto & Mimi with global security headers, migration from pickle to json for tokens, and enhanced deployment verification.
type: preference
---
# Security Hardening - August 2026

## Implemented Fixes
1. **Unified Security Headers**: Added global middleware in `src/server.ts` providing:
   - `Content-Security-Policy`: Strict policy allowing only 'self', YouTube embeds, and trusted fonts.
   - `X-Frame-Options: DENY`: Prevents clickjacking.
   - `X-Content-Type-Options: nosniff`: Prevents MIME sniffing.
   - `Referrer-Policy: strict-origin-when-cross-origin`: Protects user privacy.
   - `Strict-Transport-Security`: Enforced on non-localhost origins.

2. **Secrets Handling**: 
   - Migrated YouTube OAuth token storage from `pickle` to `json` in `toto/pipeline/upload.py` to eliminate risk of arbitrary code execution via untrusted pickle files.
   - Enhanced `toto/verify_deployment.py` to detect placeholder API keys and validate the integrity of `client_secret.json`.

3. **Invariants**
   - All new backend endpoints must explicitly require auth via `current_user` or `require_admin` dependencies in FastAPI.
   - TanStack Start server functions must include `.middleware([requireSupabaseAuth])` if they handle sensitive data.
   - Security headers should be managed centrally in `src/server.ts` rather than individual routes to ensure consistency.

## Ignored Findings (Safe for now)
- `dangerouslySetInnerHTML` in `src/routes/index.tsx`: Used for injecting JSON-LD metadata for SEO. This is safe as the data is strictly controlled and not user-provided.
- `dangerouslySetInnerHTML` in `src/components/ui/chart.tsx`: Standard shadcn/ui component usage for chart rendering.
