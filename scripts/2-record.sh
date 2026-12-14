#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${1:?give the dataset repo id, for example my-hf-user/sim-sorter}"
EPISODES="${2:-10}"
shift $(( $# > 2 ? 2 : $# ))

bash "$ROOT/scripts/0-fetch-model.sh" >/dev/null
cd "$ROOT"

if [ "$(uname)" = "Darwin" ]; then
    export DYLD_FALLBACK_LIBRARY_PATH=/opt/homebrew/opt/ffmpeg@7/lib
fi

exec uv run lerobot-record \
    --robot.type=aloha_sorter \
    --robot.discover_packages_path=sorter_sim \
    --teleop.type=keyboard_joints \
    --dataset.repo_id="$REPO" \
    --dataset.root="$ROOT/outputs/datasets/${REPO#*/}" \
    --dataset.no_stamp=true \
    --dataset.push_to_hub=true \
    --dataset.private=true \
    --dataset.num_episodes="$EPISODES" \
    --dataset.episode_time_s=200 \
    --dataset.reset_time_s=10 \
    --dataset.single_task="Put the block into the matching hole of the shape sorter" \
    --dataset.streaming_encoding=true \
    --dataset.rgb_encoder.vcodec=auto \
    --display_data=true \
    "$@"
