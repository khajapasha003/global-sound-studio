#!/usr/bin/env bash
# Toto & Mimi — test every outside service with the real keys (about 3 min, ~$0.27).
#   bash /srv/toto/app/toto/deploy/lightsail/live_check.sh          # text, audio, image, Veo, YouTube
#   bash /srv/toto/app/toto/deploy/lightsail/live_check.sh --song   # also a short Lyria song (+$0.08)
# Same as /check in Telegram, printed here.
set -uo pipefail
APP=${TOTO_APP:-/srv/toto/app/toto}
ENV_FILE=${TOTO_ENV_FILE:-/etc/toto.env}
cd "$APP" || exit 1
set -a
# shellcheck disable=SC1090
. <(sudo cat "$ENV_FILE")
set +a
PYTHONPATH="$APP:${APP%/toto}" exec /srv/toto/venv/bin/python -u -m app.preflight "$@"
