# Tech Debt Register

Format: item, why it exists, what it blocks, what fixing it means.
Nothing here is a bug. These are superseded assumptions and deferred work.

---

## TD-001 — MLA is an optional future architecture, not the active strategy

The active choice is a balanced four-language publishing pilot (Telugu,
English, Hindi, Tamil), using the existing localized-video pipeline. The
Autopilot dashboard exposes the strategy; its selection does not provision
channels or OAuth tokens. Verify each destination before publishing.

The repository's MLA validator is experimental and is not the current target.
Changing to one video with alternate audio tracks is a separate product
decision; verify account eligibility, API support, and analytics before
implementing it. See `docs/multilanguage_notes.md` and
`docs/ORIGINAL_CHANNEL_GROWTH_STRATEGY.md`.

---

## TD-002 — Dashboard has no authentication — RESOLVED (2026-10-01)

Every `/api` route now requires a session (`app/auth.py`: scrypt passwords,
server-side sessions, CSRF, lockout, optional TOTP). `tests/test_12_authz.py`
walks the route table so a new unprotected route fails the suite. The API still
binds 127.0.0.1; nginx is the only public entry.

---

## TD-003 — SQLite single-file DB, no migrations

`app/db.py::init()` is idempotent CREATE TABLE only. Schema changes are manual.
Before multi-user/VPS use, add a `schema_version` table and ordered migration
steps.

---

## TD-004 — Secrets live in a `.env` file on disk — RESOLVED for the server (2026-10-01)

Server: `/srv/toto/toto.env`, chmod 600, loaded by systemd `EnvironmentFile`.
Still open: the Supabase service-role key that was committed in
`toto/deploy/toto.env.example` (git history) must be rotated.

Original note:

Acceptable for a single-operator local run. On a VPS this becomes a file-permission
and backup problem. Move to environment injection via systemd `EnvironmentFile`
with `0600` ownership, and rotate any key that has ever been in a screenshot,
chat log, or archive.

---

## TD-005 — Tests are scripts, not a runner-driven suite

`tests/run_all.py` orchestrates numbered scripts; several hit live paid APIs.
Needs a split into `unit` (no network, always run) and `live` (opt-in, costs
money). See `docs/test_plan.md`.
