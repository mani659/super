@echo off
chcp 65001 >nul
cd /d "%USERPROFILE%\Desktop\MT5Bot\Super"

:: ==============================================================================
:: CONSOLE READABILITY (2026-11-07)
:: The window was grey (colour 7) on black at 16 px, on a 1280x720 screen, with a
:: buffer only 120 columns wide. Two consequences: dim text on a cheap panel, and
:: long runner lines (the boot snapshot lines run past 500 characters) wrapping
:: into a wall that cannot be read while the bot is trading.
::   color 0F      bright white on black instead of dim grey
::   mode con     118x32 window (what fits 1280x720 at the larger font)
::   title        a real name, so the taskbar entry is identifiable
::   reg (once)   Consolas @ 18 px for this console, so the em-dashes and arrows
::                in the log render as glyphs instead of mojibake under chcp 65001
:: Revert: delete the HKCU\Console\V2 Shadow Runner key and drop this block.
:: ==============================================================================
title V2 Shadow Runner - acct 474228887

:: 118x32 at 18 px is what actually fits 1280x720 with the title bar; 140 columns
:: looked fine at the old 16 px font and then clipped once the font grew.
:: Redirected because `mode con` prints an error on a console with no screen
:: buffer (e.g. when the bat is driven from a pipe) and that error is noise.
mode con: cols=118 lines=32 >nul 2>&1
color 0F

:: Windows reads console settings from HKCU\Console\<title at process start>, which
:: for a double-clicked bat is the full path with \ and : replaced by underscores,
:: not the friendly title set above. Write both so it applies however it is launched.
:: NOTE: this file must stay pure ASCII. One em-dash in a comment desynchronised
:: cmd's batch reader under chcp 65001 and it executed the comment text as commands.
:: Written out explicitly rather than with a for-block: this file is a .bat parser
:: surface and a multi-line parenthesised block here desynchronised cmd badly
:: enough to execute the comment text as commands (2026-11-07).
reg add "HKCU\Console\C:_Users_ABRAR_Desktop_MT5Bot_Super_run_v2_shadow.bat" /v FaceName /t REG_SZ /d "Consolas" /f >nul 2>&1
reg add "HKCU\Console\C:_Users_ABRAR_Desktop_MT5Bot_Super_run_v2_shadow.bat" /v FontSize /t REG_DWORD /d 0x00120000 /f >nul 2>&1
reg add "HKCU\Console\C:_Users_ABRAR_Desktop_MT5Bot_Super_run_v2_shadow.bat" /v ScreenColors /t REG_DWORD /d 0x0000000f /f >nul 2>&1
reg add "HKCU\Console\C:_Users_ABRAR_Desktop_MT5Bot_Super_run_v2_shadow.bat" /v QuickEdit /t REG_DWORD /d 0x00000001 /f >nul 2>&1
reg add "HKCU\Console\V2 Shadow Runner - acct 474228887" /v FaceName /t REG_SZ /d "Consolas" /f >nul 2>&1
reg add "HKCU\Console\V2 Shadow Runner - acct 474228887" /v FontSize /t REG_DWORD /d 0x00120000 /f >nul 2>&1
reg add "HKCU\Console\V2 Shadow Runner - acct 474228887" /v ScreenColors /t REG_DWORD /d 0x0000000f /f >nul 2>&1
reg add "HKCU\Console\V2 Shadow Runner - acct 474228887" /v QuickEdit /t REG_DWORD /d 0x00000001 /f >nul 2>&1

echo [System] Activating virtual environment...
call venv\Scripts\activate

:: fix-venv-python (2026-11-07): `call activate` does not reliably win the PATH
:: race on Windows, and the runner was observed running under
:: C:\Users\...\Programs\Python\Python311\python.exe instead of the venv.
:: That is silent when the system Python happens to have the deps, and an
:: instant close with no readable error when it does not. Pin the interpreter.
set "V2_PY=%~dp0venv\Scripts\python.exe"
if exist "%V2_PY%" goto :v2_py_ready
set "V2_PY=python"
:v2_py_ready

:: Tell Python to use UTF-8 for all console output (fixes Unicode arrow/dash errors)
set PYTHONIOENCODING=utf-8

:: ==============================================================================
:: BOT EXECUTION - V2 Shadow Mode
:: ==============================================================================
echo [System] Starting V2 Shadow Runner...

:: ---------- single-instance guard ----------
:: Aborts this launch if another v2_unified_runner Python process is already alive.
:: Single-line check on purpose: the previous multi-line powershell block broke
:: under cmd caret-continuation parsing and crashed the whole bat at startup.
powershell -NoProfile -ExecutionPolicy Bypass -Command "if (Get-CimInstance Win32_Process -Filter \"Name='python.exe'\" | Where-Object { $_.CommandLine -match 'v2_unified_runner' }) { Write-Host '[!] V2 runner already running. Aborting this launch.'; exit 1 }" >nul 2>&1
if errorlevel 1 (
    echo [!] Aborted: a V2 runner appears to be already running.
    pause
    exit /b 1
)

"%V2_PY%" v2_unified_runner.py --mt5-path "C:\Program Files\MetaTrader 5 EXNESS - Copy (3)\terminal64.exe"
if errorlevel 1 (
    echo.
    echo [!] V2 shadow runner exited with errorlevel %errorlevel%.
) else (
    echo.
    echo [i] V2 shadow runner process ended normally, errorlevel 0.
)
:: The message above used to read "(errorlevel 0)." inside a parenthesised block.
:: An unescaped ) there closes the block early, and cmd then fails on the leftover
:: text with ". was unexpected at this time." - a corrupted line in the window at
:: exactly the moment the owner stops the bot. Plain text, no brackets.

echo.
echo [!] Bot process terminated or stopped by user.
pause
