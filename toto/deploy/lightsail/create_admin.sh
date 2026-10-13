#!/usr/bin/env bash
# Create a dashboard admin in the same database used by toto-api.
# Run as ubuntu; the password is entered locally by app.auth and is never echoed.
set -euo pipefail

if [ "$(id -u)" -eq 0 ]; then
  echo "Run this as the ubuntu user, without sudo."
  exit 1
fi

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd -- "$SCRIPT_DIR/../../.." && pwd)"
APP="${TOTO_APP:-$REPO_ROOT/toto}"
PYTHON="${TOTO_PYTHON:-/srv/toto/venv/bin/python}"
ENV_FILE="${TOTO_ENV_FILE:-/etc/toto.env}"

if [ "$#" -ne 1 ]; then
  echo "Usage: bash $0 admin-email"
  exit 2
fi
if [ ! -x "$PYTHON" ]; then
  echo "Python environment not found: $PYTHON"
  exit 1
fi
if [ ! -r "$ENV_FILE" ]; then
  echo "Service environment file is not readable: $ENV_FILE"
  exit 1
fi

DB=$(ENV_FILE="$ENV_FILE" python3 -c '
import os
import shlex
from pathlib import Path

value = ""
for line in Path(os.environ["ENV_FILE"]).read_text().splitlines():
    stripped = line.strip()
    if stripped.startswith("TOTO_DB="):
        parsed = shlex.split(stripped.split("=", 1)[1], comments=True)
        value = parsed[0] if parsed else ""
print(value)
')
DB="${DB:-$APP/totomimi.db}"

if [ ! -f "$DB" ]; then
  echo "The toto-api database does not exist at: $DB"
  echo "Refusing to create an admin in a new/empty database."
  echo "Check TOTO_DB in $ENV_FILE and the database path used by toto-api."
  exit 1
fi
if [ ! -r "$DB" ] || [ ! -w "$DB" ]; then
  echo "Database is not readable and writable by $(id -un): $DB"
  echo "Check the database file and parent-directory ownership for ubuntu."
  exit 1
fi
if [ ! -w "$(dirname -- "$DB")" ]; then
  echo "Database directory is not writable by $(id -un): $(dirname -- "$DB")"
  echo "Check the parent-directory ownership for ubuntu."
  exit 1
fi

echo "Using the toto-api database: $DB"
cd "$APP"
exec env PYTHONPATH="$APP:$REPO_ROOT" TOTO_DB="$DB" \
  "$PYTHON" -m app.auth create-admin "$1"
