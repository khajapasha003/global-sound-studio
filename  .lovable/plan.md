# Phase 4: Scaling & Direct Monetization Plan

## Core Strategy
Transition from infrastructure building to autonomous revenue generation. We will activate the "Traffic Agent" to drive users to high-intent landing pages and launch the "Parent Premium" checkout flow.

## 1. Traffic Agent Activation
- **Autonomous Metadata Optimization**: Update `toto/app/worker_engine.py` to periodically analyze video performance and update YouTube/Social metadata (tags, titles, descriptions) to capture trending search volume.
- **Cross-Platform Syndication**: Automate the distribution of "hooks" (15-30s clips) to TikTok and Reels with direct links to the Revenue Hub.

## 2. Monetization Hub Launch
- **Parent Premium Layer**: Implement the actual product selection UI in `src/routes/parents.tsx` for ad-free downloads and printable bundles.
- **Stripe Integration**: Integrate Lovable Cloud Stripe connector to enable secure payments for digital assets.
- **Waitlist Conversion**: Automated trigger to email the `newsletter` subscribers once the first premium kit is live.

## 3. Autonomous Production QC
- **AI-Assisted Review**: Integrate basic visual/audio validation into the `render_pipeline.py` to flag errors before manual QC, reducing bottleneck time.
- **MLA Prioritization**: Data-driven logic to auto-queue translation tasks for languages with the highest RPM (Revenue Per Mille) potential.

## Technical Details
- **Stripe Setup**: Use `payments--enable_stripe_payments`.
- **Worker Logic**: Expand `AgentTask` schema to include `roi_impact` for prioritization.
- **Frontend**: New `CheckoutModal` component using shadcn/ui.
