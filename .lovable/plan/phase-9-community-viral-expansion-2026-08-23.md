# Phase 9: Community & Viral Expansion

Phase 8 is successfully integrated, providing real analytics and content intelligence. Phase 9 focuses on scaling community engagement and automating viral distribution.

### 1. Automated Viral Distribution
- **Social Agent**: New `toto/app/social_agent.py` to interface with Meta Graph API for Instagram/Facebook auto-posting.
- **Autonomous Publishing**: Trigger real posts for viral segments clipped in Phase 7.
- **Comment Interaction**: Auto-reply bot for social engagement.

### 2. Referral & Rewards System
- **Ambassador Program**: "Invite a Friend" logic on the Parents Hub.
- **Rewards**: Free "Digital Packs" for successful referrals.
- **Tracking**: Enhanced attribution in `monetization_metrics`.

### 3. Community Feedback Loop
- **Song Polls**: Interactive "What's Next?" voting for parents/kids.
- **Survey Agent**: Feeds poll data back into the `IdeaAgent` to prioritize the production queue.
- **Sticker Rewards**: Digital rewards for participation.

### 4. Operations & Alerting
- **Real-time Notifications**: Telegram/Discord alerts for system health (High Disk/CPU).
- **Daily Agent Digests**: Automated summaries of autonomous reasoning and performance.

Technical Details:
- Integrates Meta Graph API.
- Extends `analytics_events` for referral tracking.
- Updates `WorkerEngine` to include `run_social_distribution`.
