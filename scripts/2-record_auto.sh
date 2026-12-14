#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${1:?give the dataset repo id, for example local/aloha-sorter}"
EPISODES="${2:-50}"
shift $(( $# > 2 ? 2 : $# ))

bash "$ROOT/scripts/0-fetch-model.sh" >/dev/null
cd "$ROOT"

if [ "$(uname)" = "Darwin" ]; then
    export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/ffmpeg@7/lib
fi

exec uv run python -m sorter_sim.record_auto \
    --dataset.repo_id="$REPO" \
    --dataset.root="$ROOT/outputs/datasets/${REPO#*/}" \
    --dataset.no_stamp=true \
    --dataset.push_to_hub=false \
    --dataset.num_episodes="$EPISODES" \
    --dataset.single_task="Put the block into the matching hole of the shape sorter" \
    --dataset.streaming_encoding=true \
    --dataset.rgb_encoder.vcodec=h264 \
    "$@"
