# Tech Debt Register

Format: item, why it exists, what it blocks, what fixing it means.
Nothing here is a bug. These are superseded assumptions and deferred work.

---

## TD-001 — 4-language pipeline targets separate channels, not MLA tracks

- **Introduced in:** commit `187cbc8` (4-language pipeline).
- **Where:** `config.py::LANGUAGES` (one channel + one OAuth token + one IG user
  id per language), `pipeline/upload.py::token_path_for`, `app/db.py` per-language
  channel rows, `app/youtube_stats.py::sync_all`, `tests/test_10_multilang.py`.
- **Superseded assumption:** each language produces its own full video for its own
  channel.
- **New target:** one video + N audio tracks on one channel
  (see `docs/multilanguage_notes.md`).
- **Re-pointing required when stage 2 arrives:**
  1. `LANGUAGES` becomes track definitions (audio language + localized metadata),
     not channel definitions.
  2. One OAuth token for the single channel; drop per-language token files
     (keep a migration path for existing `token_<lang>.json`).
  3. `upload.py` uploads one video, then attaches alternate audio tracks +
     localized title/description per language.
  4. New validation gate: compare each alternate track's `SongAnalysis` against
     the primary's (BPM, segment count, chorus onsets, duration).
  5. Stats: per-audio-language watch time replaces per-channel subscriber series.
- **Not a bug.** Do not "fix" it before the stage-1 gate is passed.

---

## TD-002 — Dashboard has no authentication and binds to 127.0.0.1

`app/server.py` binds localhost on purpose: the process can read API keys and
trigger paid calls. Any public/VPS deployment must put real auth in front of it
first. Tracked as work item A in `docs/upgrade_plan.md`.

---

## TD-003 — SQLite single-file DB, no migrations

`app/db.py::init()` is idempotent CREATE TABLE only. Schema changes are manual.
Before multi-user/VPS use, add a `schema_version` table and ordered migration
steps.

---

## TD-004 — Secrets live in a `.env` file on disk

Acceptable for a single-operator local run. On a VPS this becomes a file-permission
and backup problem. Move to environment injection via systemd `EnvironmentFile`
with `0600` ownership, and rotate any key that has ever been in a screenshot,
chat log, or archive.

---

## TD-005 — Tests are scripts, not a runner-driven suite

`tests/run_all.py` orchestrates numbered scripts; several hit live paid APIs.
Needs a split into `unit` (no network, always run) and `live` (opt-in, costs
money). See `docs/test_plan.md`.
