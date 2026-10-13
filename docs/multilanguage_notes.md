# Multi-language strategy decision

Last updated: 2026-10-14

## Current decision

The selected publishing setup is one YouTube channel with separate localized
video uploads in Telugu, English, Hindi, and Tamil. One shared OAuth token
authorizes those uploads. This does not require four channels and is not a
multi-language audio (MLA) implementation.

The autopilot selects the least-represented language next; ties rotate
deterministically. The Dashboard's Autopilot tab exposes the choice between
balanced language rotation and an individual language. Existing approvals
remain required before any video is uploaded. Channel-level subscribers and
views are counted once; video-level statistics stay associated with each
localized upload.

Before enabling uploads, verify the single destination channel, shared OAuth
token, channel ownership, and made-for-kids audience setting in YouTube Studio.
The app records the language on each localized video; it does not create extra
YouTube channels or audio tracks.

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
