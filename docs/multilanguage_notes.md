# Multi-Language Strategy — Notes (DECISION RECORD)
Last Updated: 2026-08-19

Status: **Phase 4 (Automation & Scaling) Active.**
Magic Box render complete; Stage 0 Retention measurement active (Target: 35%).


---

## 1. The decision

**No separate language channels. One channel, multiple audio tracks (MLA).**

The 4-language pipeline in commit `187cbc8` assumed one full output per language,
each going to its own channel. That assumption is superseded. Under MLA the
pipeline must produce **one video + N audio tracks**.

Why:

| Separate channels | One channel + MLA |
|---|---|
| Each needs its own 1000 subs + 4000 watch hours for YPP | One threshold |
| 4 channels = 4x operational load | Same load |
| Each starts from zero algorithmic signal | Existing signal is shared |
| Near-identical videos across owned channels = the mass-production pattern the inauthentic-content policy targets | Officially supported feature |

Channel today: 39 subscribers, one unproven format. Four channels would be four
unproven channels.

---

## 2. Caveats — both UNVERIFIED, must be checked before building

### 2.1 Auto-dubbing probably does not apply to us — UNVERIFIED
Auto-dubbing skips music-only uploads and content with little spoken dialogue.
Our content is songs. **Assume the free auto-dub path is unavailable; plan for
custom tracks.**

Not a loss: we *generate* songs, we do not record them. A Hindi version is not a
dub of the Telugu song — it is a native generation from the same `SongSpec`, plus
localized metadata per language. Better than dubbing.

### 2.2 Eligibility is unverified — VERIFICATION IN PROGRESS
Some sources tie multi-language audio to monetized creators. This channel is not
in YPP. **Status:** Verification pending upload of first MLA-ready video.


---

## 3. Architectural Status — MLA Validator Implemented

One video, N audio tracks. This creates a hard new constraint:

> **Every language's song must share the primary language's timing.**

The storyboard is snapped to the Telugu song's musical events (Phase 4). If a
Hindi generation has different chorus onsets, the visuals stop aligning and the
alternate track is unusable.

Per-language generation therefore becomes **constrained, not free**:

- Identical BPM across all language versions of a video.
- Identical structure: same segment count, same chorus count, same ordering.
- Same target duration, within a tight tolerance (proposal: ±0.75 s).
- A validation step comparing each alternate track's detected chorus onsets
  against the primary's, failing if drift exceeds a threshold
  (proposal: ±250 ms per onset).

`audio_analysis` already produces everything required. This is a comparison of
two `SongAnalysis` objects — **no new detection work**.

Status: `MLAValidator` class implemented in `toto/app/mla/validator.py`.

---

## 4. When separate channels would become correct

The bar is data, not ambition. All three must hold:

- MLA has run for a meaningful period.
- Studio per-audio-language watch time shows one language carrying a substantial share.
- That language's audience shows different **content** preferences, not merely different words.

The last point is the real test. Until Studio data says it, it is a guess.

---

## 5. Instagram — stage 3, not now

Instagram kids content reaches **parents**, not children: different audience,
different hook, different metrics. A second product on a second platform, not the
same product ported. Setup lead time is multi-week (Business/Creator account,
linked Facebook Page, Meta app with `instagram_content_publish`, long-lived
token). Phases 5b/6b spec covers the mechanics and stays parked.

---

## 6. The sequence — every gate is a number, not a feeling

| Stage | Work | Gate before next stage |
|---|---|---|
| **0 — now** | Render Magic Box, measure retention | Did 35% move? |
| 1 | 8–10 more Telugu videos on the proven format | Does the format compound, or was one video luck? |
| 2 | Multi-language audio tracks, same channel | Is non-primary watch time material? |
| 3 | Instagram, parents-first content | Only after stage 2 works |
| 4 | Separate channels | Only if stage 2 data demands it |
