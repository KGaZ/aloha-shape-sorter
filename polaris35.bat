@echo off
cd /d "%~dp0"
set SEED=%RANDOM%
echo Polaris 3.5 seed %SEED%
uv run python -m sorter_sim.eval outputs/train/act-aloha-sorter-v3/checkpoints/150000/pretrained_model -n 15 --seed %SEED% --scene sorter.xml --show %*
pause
