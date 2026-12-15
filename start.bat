@echo off
cd /d "%~dp0"
if not exist "sorter_sim\menu.py" (
    powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://raw.githubusercontent.com/KGaZ/aloha-shape-sorter/main/install.ps1 | iex"
    pause
    exit /b
)
where uv >nul 2>nul || powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
uv run python -m sorter_sim.menu
pause
