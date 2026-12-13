#!/bin/sh
# Explicit, one-way workspace migration; dry-run unless --write is supplied.
set -eu
HERE=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
exec python3 "$HERE/skills/_shared/scripts/migrate.py" "$@"
