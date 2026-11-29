# COMMANDS.md — exact commands run (w14-close-analysis, refresh 2026-11-01)

All commands run from `C:\Users\ABRAR\Desktop\MT5Bot\Super`. Read-only; only the
`research/w14_close/` folder was written. Times UTC unless marked wall (UTC+3).

```
# Step 0a/b/d — runner + terminal uptime, banners, switches, IPC, aliveness
venv\Scripts\python.exe research\w14_close\analysis.py step0

# Step 0c — bot-log extract / STALE flags
venv\Scripts\python.exe extract_bot_logs.py --days 8
#   (output was copied to research/w14_close/raw/log_extract/ ; log_extract.zip made by the tool itself)

# Step 1 — W14 ledger + Oct17-18 weekend closes + reconciliation
venv\Scripts\python.exe research\w14_close\analysis.py step1

# Step 1b — CAB exit-type tags from cab_watcher.log
venv\Scripts\python.exe research\w14_close\analysis.py step1b

# Step 2 — R3 bootstrap (seed 20261023, 10k resamples; W12-W13 variant + diff)
venv\Scripts\python.exe research\w14_close\analysis.py step2

# Step 3 — R4 min-equity + ledger gaps
venv\Scripts\python.exe research\w14_close\analysis.py step3

# Step 4 — H-ST-2 forward test (hash verified first)
python -c "import hashlib; print(hashlib.sha256(open(r'research\prereg\st_minute_in_bar_v2.py','rb').read()).hexdigest())"
python research\prereg\st_minute_in_bar_v2.py --cutoff 2026-10-19
#   (also run once with venv\Scripts\python.exe — same verdict, "alignment UNVERIFIED" note, see §4)

# Step 5a — watcher token counts per UTC day
venv\Scripts\python.exe research\w14_close\analysis.py step5a

# Step 5b — ST hold profile + DECAYING_TIMEOUT lines
venv\Scripts\python.exe research\w14_close\analysis.py step5b

# Step 5c — ghost_shadow_fills rows/day
venv\Scripts\python.exe research\w14_close\analysis.py step5c

# Step 5d — Track B zone/fill counts
venv\Scripts\python.exe research\w14_close\analysis.py step5d
# (the standing hypothetical P&L readout is from research\cab_ob_shadow_analysis.py, see §5d)

# Step 5e — IMMEDIATE_EXIT stats + R2 artifact search
venv\Scripts\python.exe research\w14_close\analysis.py step5e

# Step 5f — ERROR/CRITICAL counts + top messages
venv\Scripts\python.exe research\w14_close\analysis.py step5f

# Deliverables — zip + hashes (PowerShell)
Compress-Archive -Path research\w14_close\* -DestinationPath research\w14_close\w14_close.zip -Force
python -c "..."   # sha256 of every produced file -> W14_SHA256.txt
```

No `order_send`, no config writes, no process control, no restart. `terminal64` was not
running at analysis time; the uploaded `ReportHistory-474167713.html` was parsed directly.
