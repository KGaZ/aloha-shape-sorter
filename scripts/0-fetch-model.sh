#!/usr/bin/env bash

set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
MODEL_DIR="$ROOT/assets/menagerie/aloha"

if [ ! -d "$MODEL_DIR" ]; then
    git clone --depth 1 --filter=blob:none --sparse \
        https://github.com/google-deepmind/mujoco_menagerie.git "$ROOT/assets/menagerie"
    git -C "$ROOT/assets/menagerie" sparse-checkout set aloha
fi

cp "$ROOT/sorter_sim/scene.xml" "$MODEL_DIR/sorter.xml"
