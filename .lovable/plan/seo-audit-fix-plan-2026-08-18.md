# SEO Audit & Fix Plan

## Findings
1. **Missing Head Metadata**: Routes `/`, `/about`, `/watch`, `/parents`, and `/contact` are missing `head()` functions, which provide essential SEO tags (Title, Description, OpenGraph, Twitter).
2. **Missing Alt Text**: Images and decorative elements lack descriptive `alt` tags.
3. **Semantic HTML Issues**: Some sections use generic `div` instead of semantic tags like `article` or `section` with clear headings.
4. **Missing JSON-LD**: No structured data for the educational brand or video content.
5. **Canonical Tags**: Missing canonical URLs to prevent duplicate content issues.
6. **Social Sharing**: Missing `og:image` and `twitter:image` for key routes.

## Implementation Details

### 1. Route-Level SEO Metadata
Add `head()` functions to each content route with unique titles and descriptions.

- **index.tsx**: "Toto & Mimi — Fun Animated Learning for Kids"
- **about.tsx**: "Meet Toto & Mimi — Our Animated Friends"
- **watch.tsx**: "Watch Toto & Mimi — Learning Songs & Adventures"
- **parents.tsx**: "Parent Resources — Safety & Learning with Toto & Mimi"
- **contact.tsx**: "Contact Toto & Mimi — Let's Learn Together"

### 2. Global SEO Setup
- Add canonical tags in `src/routes/__root.tsx`.
- Add global meta tags in `src/routes/__root.tsx`.

### 3. Structured Data (JSON-LD)
Add a `JsonLd` component to `src/routes/index.tsx` for the Organization/Brand.

### 4. Accessibility & Alt Text
- Update Lucide icons with `aria-hidden="true"`.
- Ensure buttons have descriptive labels.

## Technical Tasks
- Edit `src/routes/index.tsx`, `src/routes/about.tsx`, `src/routes/watch.tsx`, `src/routes/parents.tsx`, and `src/routes/contact.tsx`.
- Update `src/routes/__root.tsx` for global metadata and links.
- Use `head()` return values for TanStack Router SEO.
