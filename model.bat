@echo off
cd /d "%~dp0"
set SEED=%RANDOM%
echo seed %SEED%
uv run python -m sorter_sim.eval -n 15 --seed %SEED% --scene sorter.xml --show %*
pause
