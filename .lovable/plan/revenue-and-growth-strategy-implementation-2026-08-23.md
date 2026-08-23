# Revenue and Growth Strategy Implementation

Implement Phase 2 revenue strategy: SEO content hub (Learning Corner), AI Marketing Agents, and Premium DTP monetization foundations.

## User Interface

### 1. Hero Text Verbatim Update
- Update `src/routes/index.tsx` hero section with the requested verbatim text.

### 2. Learning Corner (SEO & Growth)
- Create `src/routes/learning-corner.tsx` to serve as a hub for printable activity sheets.
- Add activity sheets linked to existing songs (e.g., "Coloring Page for Colors Song").
- Update `Navigation` and `Footer` in `src/components/Layout.tsx` to include "Learning Corner".

### 3. Parent Premium (Monetization Foundation)
- Update `src/routes/parents.tsx` to include a "Parent Premium" section highlighting benefits of ad-free downloads.
- Add a "Join Waitlist" or "Get Early Access" button connected to the existing newsletter function.

## Backend (FastAPI / Marketing Agent)

### 1. Marketing Agents
- Expand `toto/app/marketing_agent.py` to include basic logic for segmenting videos into viral clips (metadata generation).
- Add `generate_social_post` function to generate platform-specific captions for Reels, TikTok, and Facebook.

### 2. SEO Engine
- Add automated JSON-LD `VideoObject` and `CreativeWork` schema generation in `marketing_agent.py`.
- Ensure these schemas are injected into the frontend routes.

## Deployment & Database

### 1. Revenue Moto Tracking
- Add a simple `user_preferences` or `revenue_stats` table to SQLite if needed for tracking intent.
- Log specific "intent" events (e.g., "Clicked Learning Corner", "Waitlisted for Premium").

## Technical Details

- **SEO**: Use `schema.org` vocabularies for all song and learning materials.
- **Marketing**: Scaffold the distribution logic to be triggered by the `sync_engine.py` "published" state.
- **Monetization**: Keep the early implementation as lead-capture focused until Supabase Auth is fully unified for parents.
