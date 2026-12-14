@echo off
cd /d "%~dp0"
uv run python -m sorter_sim.pad %*
pause
