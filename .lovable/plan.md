# Plan - Toto & Mimi Website Enhancement

Enhance the marketing website to maximize YouTube traffic and repeat visitors for the "Toto & Mimi" brand, focusing on a joyful, mobile-first experience.

## User-facing changes
- **Visual Overhaul**: Apply Pixar-soft rounded styles with a palette of Toto Orange (#E85D2F) and Mimi Pink (#E8548F) against pastel backgrounds.
- **Improved Navigation**: Add a sticky top bar with logo and a bright "Watch on YouTube" button.
- **Content Sections**:
    - **Hero**: New headline "Sing, Dance & Learn with Toto & Mimi!" with Telugu-English focus and trust chips.
    - **Latest Songs**: A grid of 6 YouTube video cards with play overlays.
    - **Value Props**: "Why parents love us" section highlighting educational and bilingual benefits.
    - **Character Intro**: "Meet Toto & Mimi" section with character descriptions.
    - **Alerts Signup**: Email/WhatsApp signup form for new song notifications.
- **Mobile First**: Optimized layout for small screens with high-contrast text and accessible elements.

## Technical details
- **Components**:
    - Update `src/components/Layout.tsx` (or similar) to implement the sticky `Navigation` bar and enhanced `Footer`.
    - Create/Update `src/routes/index.tsx` to include the new sections.
    - Implement a new `NewsletterForm` component in `src/components/NewsletterForm.tsx`.
- **Styling**: Update `src/styles.css` with new brand colors and typography (rounded fonts).
- **SEO & Metadata**: Update route `head()` in `src/routes/index.tsx` with targeted title, description, and Open Graph tags.
- **Data**: Update `src/lib/dns.functions.ts` or create new server functions if needed to store newsletter signups in the backend.
- **Accessibility**: Ensure `alt` text for all images and proper ARIA labels for YouTube links.
