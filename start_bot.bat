@echo off
chcp 65001 >nul
cd /d "%USERPROFILE%\Desktop\MT5Bot\Super"

echo [System] Activating virtual environment...
call venv\Scripts\activate

:: Tell Python to use UTF-8 for all console output (fixes Unicode arrow/dash errors)
set PYTHONIOENCODING=utf-8

:: ==============================================================================
:: NP-1 PHASE 0 SHADOW  (read-only, places NO orders)
:: DISABLED here as of D10 (2026-11-07): the snapshot now runs inside the V2
:: runner's 300s block (v2_unified_runner.py -> _np1_daily_tick), so the bat is
:: the only thing that runs it. The old detached pythonw daemon was the cause
:: of the V2 terminal auto-starting once per UTC day (it called
:: mt5.initialize(path=V2_TERMINAL) which auto-launches the terminal).
:: ==============================================================================

:: ==============================================================================
:: BOT EXECUTION ? Unified Ecosystem
:: ==============================================================================
echo [System] Starting Unified Runner...
python unified_runner.py

echo.
echo [!] Bot process terminated or stopped by user.
pause
