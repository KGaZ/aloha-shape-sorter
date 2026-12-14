@echo off
cd /d "%~dp0"
set SEED=%RANDOM%
echo Ikar 2.6 seed %SEED%
uv run python -m sorter_sim.eval outputs/train/act-aloha-sorter-v2/checkpoints/200000/pretrained_model -n 15 --seed %SEED% --scene sorter.xml --show %*
pause
