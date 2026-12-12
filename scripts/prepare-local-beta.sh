#!/usr/bin/env bash
# Local default-only setup. No volume removal, public binding or model downloads.
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/.."
for command in uv node npm docker; do
  command -v "$command" >/dev/null || { echo "Missing prerequisite: $command" >&2; exit 1; }
done
node -e 'if (Number(process.versions.node.split(".")[0]) !== 24) process.exit(1)'
docker compose version >/dev/null
if [[ -e .env || -L .env ]]; then
  if [[ -L .env ]] || ! cmp -s .env .env.example; then
    echo "Existing custom .env preserved. Use docs/INSTALLATION.md for manual setup." >&2
    exit 1
  fi
else
  cp .env.example .env
fi
set -a
# Only source the checked-in default, not a custom .env.
. ./.env.example
set +a
uv python install 3.12
uv sync --frozen
npm ci
docker compose up -d --wait
uv run alembic -c services/api/alembic.ini upgrade head
npm run build
echo "Local build prepared. Start the two foreground services in docs/LOCAL_BETA.md."
