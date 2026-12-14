#!/bin/bash
set -e
REPO="KGaZ/aloha-shape-sorter"
DIR="${1:-$HOME/aloha-shape-sorter}"
if ! command -v uv >/dev/null 2>&1; then
    curl -LsSf https://astral.sh/uv/install.sh | sh
    export PATH="$HOME/.local/bin:$PATH"
fi
if [ ! -f "$DIR/pyproject.toml" ]; then
    mkdir -p "$DIR"
    curl -L "https://github.com/$REPO/archive/refs/heads/main.tar.gz" | tar xz -C "$DIR" --strip-components 1
fi
cd "$DIR"
uv sync
uv run python -m sorter_sim.menu < /dev/tty
