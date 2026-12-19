@echo off
setlocal EnableExtensions EnableDelayedExpansion
title CAB WATCHER - MODULAR MAIN (MT5 Hybrid Brain)

echo ==================================================
echo   RUNNING: CAB WATCHER - MODULAR MAIN
echo ==================================================

:: 1. Navigate to the bot folder
echo Navigating to bot directory...
cd /d "%USERPROFILE%\Desktop\MT5Bot\super\cab"

:: 2. Activate the Virtual Environment
echo Activating Environment...
call "%USERPROFILE%\Desktop\MT5Bot\super\venv\Scripts\activate"

:: Single-instance guard: NOT practical here (a crashed run leaves no reliable
:: lock), so the operator rule is: ONE console only. Close this window to stop.
set "RESTART_LOG=%CD%\cab_restart.log"
set "FAST_EXITS=0"

:: 3. The Immortal Loop: restart main.py after any exit, log ISO time + code.
:loop
echo [%DATE% %TIME%] Starting main.py (CAB WATCHER MODULAR)...
python main.py 2>> crash.log
set "RC=%ERRORLEVEL%"

for /f "delims=" %%I in ('powershell -NoProfile -Command "Get-Date -Format o"') do set "STAMP=%%I"
>>"%RESTART_LOG%" echo !STAMP! exit=!RC!

echo.
echo ==================================================
echo [EXIT] main.py returned !RC! at %TIME% (logged to cab_restart.log)
echo Restarting in 10 seconds...
echo ==================================================

:: Light backoff: each restart already waits 10 s, so three exits in a row means
:: a crash loop (all three inside ~2 minutes). Sleep 60 s once, then resume.
set /a FAST_EXITS+=1
if !FAST_EXITS! GEQ 3 (
    echo [BACKOFF] 3 rapid exits detected - waiting 60 seconds before next start.
    >>"%RESTART_LOG%" echo !STAMP! backoff=60 rapid_exits=!FAST_EXITS!
    set "FAST_EXITS=0"
    timeout /t 60
) else (
    timeout /t 10
)
goto loop
