@echo off
cd /d "%~dp0"
set SEED=%RANDOM%
echo Vega 2.0 seed %SEED%
uv run python -m sorter_sim.eval outputs/train/act-aloha-sorter-v2/checkpoints/100000/pretrained_model -n 15 --seed %SEED% --scene sorter.xml --show %*
pause
