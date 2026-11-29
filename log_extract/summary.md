# Bot log extract — trailing 8 days
Generated: 2026-11-01 11:38:19
Cutoff: 2026-10-24 11:34:11
Logs dir: C:\Users\ABRAR\Desktop\MT5Bot\Super\logs

## Log freshness (pre-W13 guard)
- brain: 1 file(s), 157 ts-lines, first 2026-10-11 01:11, last 2026-10-28 11:26, span 418.3h, age 96.2h
- session: 1 file(s), 871,047 ts-lines, first 2026-10-11 10:00, last 2026-10-31 20:07, span 490.1h, age 15.5h
- ghost_audit: 1 file(s), 5,601 ts-lines, first 2026-08-17 01:08, last 2026-10-30 23:48, span 1798.7h, age 35.8h
- ghost_conviction: NO timestamped lines (0 file(s))
- cab: 10 file(s), 1,518,630 ts-lines, first 2026-10-09 07:37, last 2026-10-31 20:07, span 540.5h, age 15.5h
- supertrend: 12 file(s), 3,097,182 ts-lines, first 2026-08-16 02:14, last 2026-10-31 20:07, span 1841.9h, age 15.5h
- runner: 10 file(s), 1,432,410 ts-lines, first 2026-10-09 14:27, last 2026-10-31 20:07, span 533.7h, age 15.5h

```
!!! STALE/INCOMPLETE LOGS — do not treat as a full window !!!
- brain: last data 96.2h old (>24h)
- ghost_audit: last data 35.8h old (>24h)
- ghost_conviction: no data
```

## Files not found
- sniper_conviction_log.csv not found

## Ghost Grid — brain log (grid-level events)
- Lines in window: 25 / 157 total
- **LEG_TP_SET: 0** (should track ~1:1 with fills)
- **GRID TP fired: 0** | GRID STOP: 0
- GridState reset: 0 | Stale timeout: 0
- GRID_PROTECTOR: 0 | Depth cap refused: 0
- BE_LOCK fires: 0 by magic: {}
- GHOST_CACHE_FIRE (204): 0 | layer depths: []
- ARMED UP: 0 | ARMED DN: 0
- Grid TP R stats: {'n': 0}
- Grid Stop R stats: {'n': 0}

## Ghost Hunter fills
- Fills by magic: {'204': 1}
- No-SL fill rate: 0.0% (0 / 1 fills)
- Gate blocks by magic: {}
- Session distribution: {'ASIAN': 277, 'LONDON': 102, 'NY_CLOSE': 134}
- Conviction@fill by magic: {'204': {'n': 1, 'avg': 39.8975, 'min': 39.8975, 'max': 39.8975, 'win_pct': 100.0}}

## Ghost Watcher management actions

## CAB Watcher
- Lines in window: 473,581 / 1,518,630
- PROTECTOR fired: 7 | R stats: {'n': 7, 'avg': 0.9314, 'min': 0.8, 'max': 1.16, 'win_pct': 100.0}
- HARVESTER (partial+full): 0 | R stats: {'n': 0}
- REAPER fired: 0 | blocked: 0 | R stats: {'n': 0}
- ORDER_FAILED: 0 | retry gave up: 0
- Close deferred: 0 | Close failed: 3
- Regime by symbol: {}

## SuperTrend (per symbol)
- **AUDNZDm**: lines=28,925 | entries=9 | R_stats={'n': 4, 'avg': -0.115, 'min': -0.47, 'max': 0.45, 'win_pct': 50.0} | events={'ENTRY': 9, 'R1_BE_LOCK': 1, 'R2_LOCK_1R': 1, 'CLOSE_DEAD': 4}
- **BTCUSDm**: lines=31,382 | entries=3 | R_stats={'n': 2, 'avg': -0.175, 'min': -0.5, 'max': 0.15, 'win_pct': 50.0} | events={'ENTRY': 3, 'CLOSE_DEAD': 2}
- **ETHUSDm**: lines=25,111 | entries=6 | R_stats={'n': 5, 'avg': -0.118, 'min': -0.5, 'max': 0.66, 'win_pct': 40.0} | events={'ENTRY': 6, 'CLOSE_DEAD': 5}
- **EURGBPm**: lines=27,833 | entries=9 | R_stats={'n': 1, 'avg': -0.12, 'min': -0.12, 'max': -0.12, 'win_pct': 0.0} | events={'ENTRY': 9, 'R1_BE_LOCK': 1, 'R2_LOCK_1R': 1, 'CLOSE_DEAD': 1}
- **EURUSDm**: lines=23,197 | entries=6 | R_stats={'n': 4, 'avg': -0.05, 'min': -0.23, 'max': 0.14, 'win_pct': 50.0} | events={'SESSION_BLOCK': 51, 'ENTRY': 6, 'CLOSE_DEAD': 4}
- **GBPUSDm**: lines=24,554 | entries=5 | R_stats={'n': 3, 'avg': 0.3633, 'min': -0.07, 'max': 0.93, 'win_pct': 66.7} | events={'ENTRY': 5, 'CLOSE_DEAD': 3, 'SESSION_BLOCK': 55, 'R1_BE_LOCK': 2}
- **USDJPYm**: lines=27,209 | entries=5 | R_stats={'n': 3, 'avg': -0.1133, 'min': -0.28, 'max': -0.01, 'win_pct': 0.0} | events={'ENTRY': 5, 'CLOSE_DEAD': 3}
- **USOILm**: lines=29,542 | entries=8 | R_stats={'n': 4, 'avg': 0.11, 'min': -0.14, 'max': 0.51, 'win_pct': 50.0} | events={'ENTRY': 8, 'CLOSE_DEAD': 4, 'R1_BE_LOCK': 1}
- **USTECm**: lines=0 | entries=0 | R_stats={'n': 0} | events={}
- **XAGUSDm**: lines=26,265 | entries=1 | R_stats={'n': 1, 'avg': 0.19, 'min': 0.19, 'max': 0.19, 'win_pct': 100.0} | events={'ENTRY': 1, 'CLOSE_DEAD': 1}
- **XAUUSDm**: lines=25,513 | entries=4 | R_stats={'n': 2, 'avg': 0.36, 'min': 0.28, 'max': 0.44, 'win_pct': 100.0} | events={'ENTRY': 4, 'CLOSE_DEAD': 2}

## Unified session log
- Rows in window: 313,186 / 871,047
- Circuit breaker trips: 0 | times: []
- Magic isolation breaches: 0
- Regime distribution: {'RANGING': 173915, 'TRENDING': 19987, 'EXHAUSTION': 20980, 'TRENDING_DOWN': 71690, 'TRENDING_UP': 18100}

## Runner health
- HEARTBEAT_OK: 8513
- THREAD_STARTED: 5

