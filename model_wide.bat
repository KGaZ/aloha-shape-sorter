@echo off
cd /d "%~dp0"
set LUZ=0.0065
uv run python sorter_sim/gen_scene.py assets/menagerie/aloha/sorter_wide.xml
set SEED=%RANDOM%
echo seed %SEED%
uv run python -m sorter_sim.eval -n 15 --seed %SEED% --scene sorter_wide.xml --show %*
pause
