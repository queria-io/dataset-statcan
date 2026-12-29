#!/usr/bin/env bash
set -euo pipefail

if [[ ${1:-} == --check-census ]]; then
    cd "$(dirname "$0")/.."
    uv run python -m pipelines.census
    exec uv run dbt build --profiles-dir ci --select path:models/census
fi

exec "$(dirname "$0")/../shared/scripts/build-fdl.sh" "$@"
