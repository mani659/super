@echo off
chcp 65001 >nul
cd /d "%USERPROFILE%\Desktop\MT5Bot\Super"

echo [System] Activating virtual environment...
call venv\Scripts\activate

:: Tell Python to use UTF-8 for all console output (fixes Unicode arrow/dash errors)
set PYTHONIOENCODING=utf-8

:: ==============================================================================
:: BOT EXECUTION ? V2 Shadow Mode
:: ==============================================================================
echo [System] Starting V2 Shadow Runner...

:: ---------- single-instance guard ----------
:: Prevent the common mistake of clicking the bat while a runner is already alive.
:: Uses a lock file + PID revalidation: a stale PID file alone is not trusted.
:: If the recorded PID is not alive OR its command line is not this runner, the
:: lock is treated as expired and a new runner is allowed to start.
set "V2_RUN_LOCK=%TEMP%2_runner.lock"
powershell -NoProfile -ExecutionPolicy Bypass -Command "^
    $lock = '%V2_RUN_LOCK%'; ^
    $me = $PID; ^
    $now = [int][double]::Parse((Get-Date -UFormat %%s)); ^
    $stale_after_secs = 120; ^
    $ok = $false; ^
    if (Test-Path $lock) { ^
        try { ^
            $lines = Get-Content $lock -Encoding utf8; ^
            $row = $lines | Where-Object { $_ -match '^\d+\s+\d+$' } | Select-Object -Last 1; ^
            if ($row) { ^
                $parts = $row -split '\s+'; ^
                $old_pid = [int]$parts[0]; ^
                $stored_gen = [int]$parts[1]; ^
                if ($stored_gen -eq $me) { ^
                    $ok = $true; ^
                } else { ^
                    $live = Get-CimInstance Win32_Process -Filter 'ProcessId=$old_pid' -ErrorAction SilentlyContinue | Where-Object { $_.CommandLine -match 'v2_unified_runner' }; ^
                    $age = $now - [int][double]::Parse((Get-Item $lock).LastWriteTimeUtc.ToString('%%s')); ^
                    if ($live -and ($age -le $stale_after_secs)) { ^
                        Write-Host 'V2 runner already running (pid' $old_pid '). Aborting this launch.'; ^
                        exit 1; ^
                    } ^
                } ^
            } ^
        } catch { $ok = $false } ^
    } ^
    if (-not $ok) { ^
        $line = '$me $me'; ^
        Set-Content -Path $lock -Value $line -Encoding utf8 -NoNewline; ^
        Start-Sleep -Milliseconds 300; ^
        if ((Get-Content $lock -Encoding utf8) -ne $line) { exit 1 }; ^
    }; ^
    $host.SetShouldExit(0)" >/dev/null 2>&1
if errorlevel 1 (
    echo [!] Aborted: a V2 runner appears to be already running.
    pause
    exit /b 1
)

python v2_unified_runner.py --mt5-path "C:\Program Files\MetaTrader 5 EXNESS - Copy (3)	erminal64.exe"
if errorlevel 1 (
    echo.
    echo [!] V2 shadow runner exited with errorlevel %errorlevel%.
) else (
    echo.
    echo [i] V2 shadow runner process ended normally (errorlevel 0).
)

:: ---------- release the lock file ----------
powershell -NoProfile -ExecutionPolicy Bypass -Command "^
    $lock = '%V2_RUN_LOCK%'; ^
    if (Test-Path $lock) { ^
        $me = $PID; ^
        $line = Get-Content $lock -Encoding utf8; ^
        if ($line -match '^\d+\s+\d+$') { ^
            $parts = $line -split '\s+'; ^
            if ([int]$parts[1] -eq $me) { ^
                Remove-Item $lock -Force -ErrorAction SilentlyContinue; ^
            } ^
        } ^
    }; ^
    $host.SetShouldExit(0)" >/dev/null 2>&1

echo.
echo [!] Bot process terminated or stopped by user.
pause
