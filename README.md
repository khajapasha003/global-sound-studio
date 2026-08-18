# Global Sound Studio

# MULTI-LANGUAGE AND MULTI-PLATFORM STRATEGY — DECISION RECORD




**Paste into Claude Code. This is a DECISION and an architectural note. Build nothing from it today — the Magic Box render stays the only active work.**




---




## 0. THE DECISION




**No separate language channels. One channel, multiple audio tracks.**




The repo currently has a 4-language pipeline (commit 187cbc8) built on the assumption that each language produces its own output for its own channel. That assumption is now wrong, and the architecture note in §3 is what changes.




---




## 1. WHY — THE PLATFORM MOVED




Multi-language audio tracks rolled out to millions of creators in September 2025, and in February 2026 auto-dubbing expanded to all eligible creators across 27 languages. Channels using multi-language audio commonly see 25%+ of watch time arrive from non-primary languages.




The mechanism that matters: once a dubbed track exists for a language, YouTube's algorithm is more likely to surface that video to viewers browsing in that language, even if they have never seen the channel. **Each language becomes its own recommendation pool, from one upload.**




Against that, separate channels mean:




| Separate channels | One channel + MLA |

|---|---|

| Each needs its own 1000 subs + 4000 watch hours for YPP | One threshold |

| Four channels, four times the operational load | Same load |

| Each starts from zero algorithmic signal | Existing signal is shared |

| Near-identical videos across channels you own is the mass-production pattern the inauthentic-content policy targets | An officially supported feature |




The channel has 39 subscribers and one unproven format. Four channels would be four unproven channels.




---




## 2. TWO CAVEATS THAT ARE NOT OPTIONAL TO CHECK




### 2.1 Auto-dubbing probably does not apply to us




Auto-dubbing uses smart filtering that skips unsuitable videos — music-only uploads and content with little spoken dialogue are excluded. Our content is songs. **Assume the free auto-dub path is unavailable and plan for custom tracks.**




This is not a loss. Custom tracks give full control plus localized metadata per language, and we are in an unusual position: we *generate* our songs rather than record them. A Hindi version is not a dub of the Telugu song — it is a native generation from the same SongSpec. That is better than dubbing, not worse.




### 2.2 Eligibility is unverified




Some sources tie multi-language audio availability to monetized creators. This channel is not in YPP. **This must be checked in Studio before any of §3 is built.** Record it as an open question, not an assumption.




---




## 3. ARCHITECTURAL NOTE — WHAT CHANGES (do not build yet)




The existing per-language pipeline produces a full video per language. Under the MLA model it should produce **one video and N audio tracks**.




The consequence is a hard new constraint:




> **Every language's song must share the primary language's timing.**




The storyboard is snapped to the Telugu song's musical events (Phase 4). If a Hindi generation has different chorus onsets, the visuals no longer align with the audio and the alternate track is unusable.




So the per-language generation must be constrained rather than free:




- Identical BPM across all language versions of a video

- Identical structure: same segment count, same chorus count, same ordering

- Same target duration, within a tight tolerance

- A validation step comparing each alternate track's detected chorus onsets against the primary's, failing if drift exceeds a threshold




`audio_analysis` already produces everything needed for that check — it is a comparison of two `SongAnalysis` objects, not new detection work.




Record all of this in `docs/multilanguage_notes.md`. **Write no code.** When this phase arrives it lands after Phase 8, and it will be cheaper than it looks because the analysis exists.




---




## 4. WHAT SEPARATE CHANNELS WOULD REQUIRE




Not never — but the bar is data, not ambition. Separate channels become correct only when:




- Multi-language audio has run for a meaningful period

- Studio's per-audio-language watch time shows one language carrying a substantial share

- That language's audience shows different content preferences, not merely different words




The last point is the real test. A separate channel is justified when the *content* needs to differ, not just the language. Until Studio data says that, it is a guess.




---




## 5. INSTAGRAM — STAGE 3, NOT NOW




Instagram kids content reaches **parents**, not children. Different audience, different hook, different metrics. It is a second product on a second platform, not the same product ported.




Setup also has a multi-week lead time: Business or Creator account, linked Facebook Page, a Meta app with `instagram_content_publish`, and a long-lived token.




The Phases 5b/6b spec already covers the mechanics. It stays parked.




---




## 6. THE SEQUENCE




| Stage | Work | Gate before the next stage |

|---|---|---|

| **0 — now** | Render Magic Box, measure retention | Did 35% move? |

| 1 | 8–10 more Telugu videos on the proven format | Does the format compound, or was one video luck? |

| 2 | Multi-language audio tracks, same channel | Is non-primary watch time material? |

| 3 | Instagram, with parents-first content | Only after stage 2 works |

| 4 | Separate channels | Only if stage 2 data demands it |




Every gate is a number, not a feeling.




---




## 7. WHAT TO DO TODAY




1. Add `docs/multilanguage_notes.md` with §3 (the timing constraint) and §2 (both caveats, marked unverified).

2. Add to `docs/tech_debt.md`: the existing 4-language pipeline was designed for separate outputs and will need re-pointing at MLA tracks. Not a bug — a superseded assumption. Name the commit (187cbc8) so it is findable.

3. Nothing else. Finish the Magic Box render.




The retention number gates everything below stage 0. Until it exists, every expansion decision is a guess dressed as a plan.
each step clear ga analise chesi annitiki claer tet cases undali and login, logout oka appication ki emem kavalo anni develop chey dashboard ina nni tabs create chey chesemundhu emeem cheyaliannadhi cler ga step by step list evvu , totomimi.com domain kuda purchase chesa godaddy lo code andhulo deply cheli akkada login pettukundam VPS server kavali ante lightsail amazon undhi emem kavali em cheyali annadhi e updraded vertion lo ala anni complete cheddanm clear ga pin to pin as a pro master and ni top edge lo develop chey prathidhaniki asalu application ala work avthundhi anedhi client ready document create chey

This project was built with [Lovable](https://lovable.dev).

## Build with Lovable

Continue developing this project in the [Lovable editor](https://lovable.dev/projects/66d7baef-2ebe-4159-9789-9fb4a168d8bf).

- **Ship faster**: describe what you want to build and Lovable handles the code.
- **Stay in sync**: every change made in Lovable is committed straight to this repository.
- **Full ownership**: this code is yours. Push to `main` on GitHub and your changes sync back into Lovable, ready for your next prompt.

## Development

Prefer working locally? You need Node.js and npm — [install with nvm](https://github.com/nvm-sh/nvm#installing-and-updating).

```sh
git clone <this-repository-url>
cd <repository-name>
npm i
npm run dev
```
