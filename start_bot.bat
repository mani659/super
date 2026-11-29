@echo off
chcp 65001 >nul
cd /d "%USERPROFILE%\Desktop\MT5Bot\Super"

echo [System] Activating virtual environment...
call venv\Scripts\activate

:: Tell Python to use UTF-8 for all console output (fixes Unicode arrow/dash errors)
set PYTHONIOENCODING=utf-8

:: ==============================================================================
:: NP-1 PHASE 0 SHADOW  (read-only, places NO orders)
:: Launched detached/non-blocking so it cannot hold up the bot.
:: Logs one snapshot per UTC day to logs\np1_shadow.csv (+ np1_daemon.log).
:: Disable by setting enabled_shadow=false in config\new_plan_np1.json
:: ==============================================================================
echo [System] Starting NP-1 Phase 0 shadow logger (background)...
start "NP-1 Shadow" /B "venv\Scripts\pythonw.exe" np1\np1_daily.py

:: ==============================================================================
:: BOT EXECUTION ? Unified Ecosystem
:: ==============================================================================
echo [System] Starting Unified Runner...
python unified_runner.py

echo.
echo [!] Bot process terminated or stopped by user.
pause
