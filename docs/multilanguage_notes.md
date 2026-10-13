# Multi-language strategy decision

Last updated: 2026-10-14

## Current decision

The selected operating test is balanced publishing in Telugu, English, Hindi,
and Tamil. It supersedes the earlier recommendation in this file to prioritize
one channel with multi-language audio (MLA). This is a user-selected pilot, not
a finding that four channels are better or a guarantee of growth.

The autopilot selects the least-represented language next; ties rotate
deterministically. The Dashboard's Autopilot tab exposes the choice between
balanced rotation and an individual language. Existing approvals remain
required before any video is uploaded.

Before enabling uploads, verify each language's destination channel, OAuth
token, channel ownership, and made-for-kids audience setting in YouTube Studio.
Do not assume that configuring a language in the dashboard provisions or
authorizes a YouTube channel.

## MLA is not the active architecture

The repository contains experimental MLA validation code, but the current
publishing pipeline creates a localized video per language. Do not change to
one-video/multiple-audio-track publishing unless a later decision is supported
by channel analytics and YouTube Studio confirms the feature is available to
the account. If that decision changes, validate timing, rights, metadata, and
the upload API separately.

## See also

The content pillars, episode workflow, SEO/AEO review checklist, pilot
measurement plan, and official YPP references are in
[ORIGINAL_CHANNEL_GROWTH_STRATEGY.md](./ORIGINAL_CHANNEL_GROWTH_STRATEGY.md).
