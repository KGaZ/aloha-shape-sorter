#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
CKPT="${1:-$ROOT/outputs/train/act-aloha-sorter/checkpoints/last/pretrained_model}"
shift $(( $# > 1 ? 1 : $# ))

bash "$ROOT/scripts/0-fetch-model.sh" >/dev/null
cd "$ROOT"

if [ "$(uname)" = "Darwin" ]; then
    export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/ffmpeg@7/lib
fi

exec uv run lerobot-rollout \
    --strategy.type=base \
    --policy.path="$CKPT" \
    --robot.type=aloha_sorter \
    --robot.discover_packages_path=sorter_sim \
    --task="Put the block into the matching hole of the shape sorter" \
    --fps=30 \
    --robot.fps=30 \
    --duration=20 \
    --display_data=true \
    "$@"
