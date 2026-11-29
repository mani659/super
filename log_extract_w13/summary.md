# Bot log extract — trailing 7 days
Generated: 2026-10-17 11:03:36
Cutoff: 2026-10-10 11:01:25
Logs dir: C:\Users\ABRAR\Desktop\MT5Bot\Super\logs

## Log freshness (pre-W13 guard)
- brain: 1 file(s), 132 ts-lines, first 2026-10-11 01:11, last 2026-10-16 06:51, span 125.7h, age 28.2h
- session: 1 file(s), 269,216 ts-lines, first 2026-10-11 10:00, last 2026-10-17 01:27, span 135.4h, age 9.6h
- ghost_audit: 1 file(s), 4,570 ts-lines, first 2026-08-17 01:08, last 2026-10-16 23:43, span 1462.6h, age 11.3h
- ghost_conviction: NO timestamped lines (0 file(s))
- cab: 7 file(s), 673,610 ts-lines, first 2026-10-09 03:29, last 2026-10-17 01:27, span 190.0h, age 9.6h
- supertrend: 12 file(s), 2,548,679 ts-lines, first 2026-08-16 02:14, last 2026-10-17 01:27, span 1487.2h, age 9.6h
- runner: 7 file(s), 624,081 ts-lines, first 2026-10-09 07:19, last 2026-10-17 01:27, span 186.1h, age 9.6h

```
!!! STALE/INCOMPLETE LOGS — do not treat as a full window !!!
- brain: last data 28.2h old (>24h)
- brain: span 125.7h < requested 7d
- session: span 135.4h < requested 7d
- ghost_conviction: no data
```

## Files not found
- sniper_conviction_log.csv not found

## Ghost Grid — brain log (grid-level events)
- Lines in window: 132 / 132 total
- **LEG_TP_SET: 0** (should track ~1:1 with fills)
- **GRID TP fired: 0** | GRID STOP: 0
- GridState reset: 11 | Stale timeout: 0
- GRID_PROTECTOR: 0 | Depth cap refused: 0
- BE_LOCK fires: 0 by magic: {}
- GHOST_CACHE_FIRE (204): 0 | layer depths: []
- ARMED UP: 0 | ARMED DN: 0
- Grid TP R stats: {'n': 0}
- Grid Stop R stats: {'n': 0}

## Ghost Hunter fills
- Fills by magic: {'204': 2}
- No-SL fill rate: 0.0% (0 / 2 fills)
- Gate blocks by magic: {}
- Session distribution: {'ASIAN': 252, 'LONDON': 107, 'NY_CLOSE': 135}
- Conviction@fill by magic: {'204': {'n': 2, 'avg': 90.3723, 'min': 80.7447, 'max': 100.0, 'win_pct': 100.0}}

## Ghost Watcher management actions

## CAB Watcher
- Lines in window: 386,841 / 673,610
- PROTECTOR fired: 10 | R stats: {'n': 10, 'avg': 0.851, 'min': 0.8, 'max': 1.02, 'win_pct': 100.0}
- HARVESTER (partial+full): 0 | R stats: {'n': 0}
- REAPER fired: 0 | blocked: 0 | R stats: {'n': 0}
- ORDER_FAILED: 4 | retry gave up: 1
- Close deferred: 0 | Close failed: 5
- Regime by symbol: {}

## SuperTrend (per symbol)
- **AUDNZDm**: lines=23,969 | entries=6 | R_stats={'n': 3, 'avg': 0.24, 'min': -0.05, 'max': 0.81, 'win_pct': 33.3} | events={'ENTRY': 6, 'CLOSE_DEAD': 3}
- **BTCUSDm**: lines=28,282 | entries=7 | R_stats={'n': 2, 'avg': 0.035, 'min': -0.34, 'max': 0.41, 'win_pct': 50.0} | events={'ENTRY': 7, 'R1_BE_LOCK': 1, 'CLOSE_DEAD': 2}
- **ETHUSDm**: lines=24,483 | entries=7 | R_stats={'n': 5, 'avg': 0.018, 'min': -0.4, 'max': 0.76, 'win_pct': 60.0} | events={'ENTRY': 7, 'CLOSE_DEAD': 5, 'R1_BE_LOCK': 1}
- **EURGBPm**: lines=19,640 | entries=3 | R_stats={'n': 2, 'avg': 0.545, 'min': -0.69, 'max': 1.78, 'win_pct': 50.0} | events={'ENTRY': 3, 'CLOSE_DEAD': 2, 'R1_BE_LOCK': 2, 'R2_LOCK_1R': 1}
- **EURUSDm**: lines=22,063 | entries=7 | R_stats={'n': 3, 'avg': 0.54, 'min': -0.22, 'max': 1.39, 'win_pct': 66.7} | events={'ENTRY': 7, 'SESSION_BLOCK': 158, 'CLOSE_DEAD': 3, 'R1_BE_LOCK': 1}
- **GBPUSDm**: lines=21,963 | entries=3 | R_stats={'n': 0} | events={'SESSION_BLOCK': 175, 'ENTRY': 3}
- **USDJPYm**: lines=24,707 | entries=5 | R_stats={'n': 3, 'avg': -0.3033, 'min': -0.5, 'max': -0.07, 'win_pct': 0.0} | events={'ENTRY': 5, 'CLOSE_DEAD': 3}
- **USOILm**: lines=23,866 | entries=6 | R_stats={'n': 5, 'avg': 1.014, 'min': -0.08, 'max': 2.31, 'win_pct': 80.0} | events={'ENTRY': 6, 'R1_BE_LOCK': 3, 'R2_LOCK_1R': 2, 'CLOSE_DEAD': 5, 'R3_LOCK_2R': 1}
- **USTECm**: lines=0 | entries=0 | R_stats={'n': 0} | events={}
- **XAGUSDm**: lines=18,089 | entries=5 | R_stats={'n': 3, 'avg': 0.36, 'min': 0.2, 'max': 0.65, 'win_pct': 100.0} | events={'ENTRY': 5, 'CLOSE_DEAD': 3, 'R1_BE_LOCK': 1}
- **XAUUSDm**: lines=24,139 | entries=7 | R_stats={'n': 6, 'avg': -0.045, 'min': -0.36, 'max': 0.73, 'win_pct': 33.3} | events={'ENTRY': 7, 'CLOSE_DEAD': 6}

## Unified session log
- Rows in window: 269,216 / 269,216
- Circuit breaker trips: 0 | times: []
- Magic isolation breaches: 0
- Regime distribution: {'RANGING': 184332, 'EXHAUSTION': 23626, 'TRENDING_DOWN': 28907, 'TRENDING_UP': 22334, 'TRENDING': 2694}

## Runner health
- HEARTBEAT_OK: 7320
- THREAD_STARTED: 15

