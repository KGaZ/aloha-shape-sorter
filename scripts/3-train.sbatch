#!/usr/bin/env bash
#SBATCH --job-name=act-sim-pick-cube
#SBATCH --partition=gpu_spot
#SBATCH --gres=gpu:nvidia_geforce_rtx_4090:1
#SBATCH --cpus-per-task=8
#SBATCH --mem=40G
#SBATCH --time=02:00:00
#SBATCH --output=slurm-%j.out
set -euo pipefail

cd "$SLURM_SUBMIT_DIR"

module load uv
module load ffmpeg

CACHE="/work/$USER/.cache"
export UV_CACHE_DIR="$CACHE/uv"
export HF_LEROBOT_HOME="$CACHE/huggingface/lerobot"

uv sync --no-install-package evdev

export UV_NO_SYNC=1

nvidia-smi
uv run lerobot-info
exec bash scripts/3-train.sh "$@"
