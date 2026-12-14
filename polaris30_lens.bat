@echo off
cd /d "%~dp0"
set SEED=%RANDOM%
echo Polaris 3.0 Lens seed %SEED%
uv run python -m sorter_sim.eval outputs/train/act-aloha-sorter-v3/checkpoints/100000/pretrained_model -n 15 --seed %SEED% --scene sorter.xml --show --ensemble 0.01 %*
pause
