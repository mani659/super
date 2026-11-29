# Bot log extract — trailing 8 days
Generated: 2026-10-24 21:59:07
Cutoff: 2026-10-16 21:55:52
Logs dir: C:\Users\ABRAR\Desktop\MT5Bot\Super\logs

## Log freshness (pre-W13 guard)
- brain: 1 file(s), 132 ts-lines, first 2026-10-11 01:11, last 2026-10-16 06:51, span 125.7h, age 207.1h
- session: 1 file(s), 557,861 ts-lines, first 2026-10-11 10:00, last 2026-10-24 10:14, span 312.2h, age 11.7h
- ghost_audit: 1 file(s), 5,088 ts-lines, first 2026-08-17 01:08, last 2026-10-23 23:53, span 1630.7h, age 22.1h
- ghost_conviction: NO timestamped lines (0 file(s))
- cab: 9 file(s), 1,098,542 ts-lines, first 2026-10-09 03:29, last 2026-10-24 10:14, span 366.7h, age 11.7h
- supertrend: 12 file(s), 2,810,724 ts-lines, first 2026-08-16 02:14, last 2026-10-24 10:14, span 1664.0h, age 11.7h
- runner: 10 file(s), 1,049,099 ts-lines, first 2026-10-09 07:19, last 2026-10-24 10:14, span 362.9h, age 11.7h

```
!!! STALE/INCOMPLETE LOGS — do not treat as a full window !!!
- brain: last data 207.1h old (>24h)
- brain: span 125.7h < requested 8d
- ghost_conviction: no data
```

## Files not found
- sniper_conviction_log.csv not found

## Ghost Grid — brain log (grid-level events)
- Lines in window: 0 / 132 total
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
- Fills by magic: {}
- No-SL fill rate: 0.0% (0 / 0 fills)
- Gate blocks by magic: {}
- Session distribution: {'NY_CLOSE': 127, 'ASIAN': 283, 'LONDON': 122}
- Conviction@fill by magic: {}

## Ghost Watcher management actions

## CAB Watcher
- Lines in window: 440,236 / 1,098,542
- PROTECTOR fired: 3 | R stats: {'n': 3, 'avg': 2.22, 'min': 0.82, 'max': 4.83, 'win_pct': 100.0}
- HARVESTER (partial+full): 1 | R stats: {'n': 1, 'avg': 4.83, 'min': 4.83, 'max': 4.83, 'win_pct': 100.0}
- REAPER fired: 0 | blocked: 0 | R stats: {'n': 0}
- ORDER_FAILED: 3 | retry gave up: 1
- Close deferred: 0 | Close failed: 1
- Regime by symbol: {}

## SuperTrend (per symbol)
- **AUDNZDm**: lines=25,092 | entries=5 | R_stats={'n': 2, 'avg': 0.055, 'min': -0.08, 'max': 0.19, 'win_pct': 50.0} | events={'ENTRY': 5, 'R1_BE_LOCK': 1, 'CLOSE_DEAD': 2}
- **BTCUSDm**: lines=31,870 | entries=5 | R_stats={'n': 2, 'avg': 1.125, 'min': 0.54, 'max': 1.71, 'win_pct': 100.0} | events={'ENTRY': 5, 'R1_BE_LOCK': 2, 'CLOSE_DEAD': 2, 'R2_LOCK_1R': 1}
- **ETHUSDm**: lines=26,262 | entries=13 | R_stats={'n': 2, 'avg': 0.135, 'min': 0.1, 'max': 0.17, 'win_pct': 100.0} | events={'ENTRY': 13, 'R1_BE_LOCK': 1, 'CLOSE_DEAD': 2}
- **EURGBPm**: lines=21,332 | entries=2 | R_stats={'n': 1, 'avg': -0.64, 'min': -0.64, 'max': -0.64, 'win_pct': 0.0} | events={'ENTRY': 2, 'CLOSE_DEAD': 1}
- **EURUSDm**: lines=25,498 | entries=2 | R_stats={'n': 1, 'avg': -0.3, 'min': -0.3, 'max': -0.3, 'win_pct': 0.0} | events={'ENTRY': 2, 'CLOSE_DEAD': 1, 'SESSION_BLOCK': 38}
- **GBPUSDm**: lines=26,023 | entries=3 | R_stats={'n': 1, 'avg': 0.46, 'min': 0.46, 'max': 0.46, 'win_pct': 100.0} | events={'SESSION_BLOCK': 94, 'ENTRY': 3, 'R1_BE_LOCK': 1, 'R2_LOCK_1R': 1, 'CLOSE_DEAD': 1}
- **USDJPYm**: lines=21,444 | entries=2 | R_stats={'n': 1, 'avg': 0.21, 'min': 0.21, 'max': 0.21, 'win_pct': 100.0} | events={'ENTRY': 2, 'CLOSE_DEAD': 1}
- **USOILm**: lines=28,379 | entries=13 | R_stats={'n': 9, 'avg': 0.1233, 'min': -0.41, 'max': 0.86, 'win_pct': 55.6} | events={'CLOSE_DEAD': 9, 'ENTRY': 13, 'R1_BE_LOCK': 4, 'R2_LOCK_1R': 1}
- **USTECm**: lines=0 | entries=0 | R_stats={'n': 0} | events={}
- **XAGUSDm**: lines=25,978 | entries=6 | R_stats={'n': 3, 'avg': -0.01, 'min': -0.48, 'max': 0.46, 'win_pct': 33.3} | events={'ENTRY': 6, 'R1_BE_LOCK': 2, 'CLOSE_DEAD': 3, 'R2_LOCK_1R': 1}
- **XAUUSDm**: lines=22,385 | entries=3 | R_stats={'n': 0} | events={'ENTRY': 3}

## Unified session log
- Rows in window: 296,420 / 557,861
- Circuit breaker trips: 0 | times: []
- Magic isolation breaches: 0
- Regime distribution: {'RANGING': 190894, 'TRENDING_DOWN': 50590, 'EXHAUSTION': 24213, 'TRENDING_UP': 17099, 'TRENDING': 5563}

## Runner health
- HEARTBEAT_OK: 8059
- THREAD_STARTED: 10

