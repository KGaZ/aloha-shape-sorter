#!/bin/bash
cd "$(dirname "$0")"
if [ ! -f sorter_sim/menu.py ]; then
    curl -LsSf https://raw.githubusercontent.com/KGaZ/aloha-shape-sorter/main/install.sh | bash
    exit
fi
export PATH="$HOME/.local/bin:$PATH"
command -v uv >/dev/null 2>&1 || curl -LsSf https://astral.sh/uv/install.sh | sh
uv run python -m sorter_sim.menu
