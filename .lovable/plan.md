# Plan: Toto & Mimi Public Marketing Site (Phase 1)

Implement the public marketing site for "Toto & Mimi" as specified in the Lovable Build Blueprint.

## User Review Required
> [!IMPORTANT]
> The site will be built using TanStack Start at the root `/` route. The existing FastAPI backend in `toto/` will remain untouched.

## Proposed Changes

### Documentation & Memory
- Create `mem://features/blueprint` to store the "Toto & Mimi — Lovable Build Blueprint".
- Update `mem://index.md` to track the current phase (Phase 1).

### Routing Structure
- `src/routes/index.tsx`: Home page (Hero, YouTube links).
- `src/routes/watch.tsx`: Watch page (YouTube embeds/playlists).
- `src/routes/parents.tsx`: For Parents page (Transparency/Trust).
- `src/routes/about.tsx`: About page (Character bios).
- `src/routes/contact.tsx`: Contact page.

### Visual Design
- Implement a "Pixar-style" colorful and warm theme using Tailwind v4.
- Use rounded corners, soft shadows, and playful typography.
- Colors: Warm yellows, oranges, and pinks (matching Toto and Mimi's colors).

### Components
- `Navigation`: Playful header with links.
- `Hero`: Large welcoming section with Toto & Mimi branding.
- `YouTubeCard`: Links to different language channels (Telugu, English, Tamil, Hindi).
- `Footer`: Basic info and social links.

## Technical Details
- Using TanStack Start v1.
- Styling: Tailwind CSS v4 in `src/styles.css`.
- Assets: Use high-quality placeholders or generate initial images via AI gateway if needed (though the blueprint suggests a "Pixar-style illustrated feel").
