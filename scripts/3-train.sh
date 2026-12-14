#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REPO="${1:?give the dataset repo id, for example local/aloha-sorter}"
JOB="${2:-act-aloha-sorter}"
shift $(( $# > 2 ? 2 : $# ))

cd "$ROOT"
exec uv run python -m sorter_sim.train \
    --dataset.repo_id="$REPO" \
    --dataset.root="$ROOT/outputs/datasets/${REPO#*/}" \
    --policy.type=act \
    --policy.device=cuda \
    --policy.private=true \
    --policy.push_to_hub=false \
    --output_dir="outputs/train/$JOB" \
    --job_name="$JOB" \
    --batch_size=16 \
    --steps=40000 \
    --save_freq=5000 \
    "$@"
