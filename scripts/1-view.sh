#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT"
uv run python sorter_sim/gen_scene.py >/dev/null
bash "$ROOT/scripts/0-fetch-model.sh" >/dev/null
exec uv run python -m sorter_sim.view "$@"
