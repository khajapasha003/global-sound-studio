# Global Sound Studio

## Toto & Mimi channel strategy

The current operating choice is a **balanced four-language pilot**: Telugu,
English, Hindi, and Tamil. The autopilot selects the least-represented language
for each new render, and the dashboard lets the operator switch to a single
language. Every video still requires human approval before it can be uploaded.

This choice supersedes the earlier MLA-first recommendation in this repository.
It is a pilot, not proof that four channels will grow faster or become eligible
for monetization. Confirm that the matching YouTube channel and OAuth token are
configured for each language before enabling publishing.

See [the original channel growth strategy](docs/ORIGINAL_CHANNEL_GROWTH_STRATEGY.md)
for the show format, publishing plan, approval checklist, measurement gates, and
current YouTube Partner Program requirements. The older
[multi-language notes](docs/multilanguage_notes.md) record why multi-language
audio is not the selected approach for this pilot.

## Development and deployment

The web dashboard is built with Vite and React. The Toto & Mimi automation and
publishing service is in `toto/`. Follow the existing project and Lightsail
runbooks for local setup and deployment. Never commit OAuth tokens, API keys, or
YouTube stream keys.
