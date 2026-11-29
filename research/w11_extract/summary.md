# Bot log extract — trailing 7 days
Generated: 2026-10-03 10:02:29
Cutoff: 2026-09-26 10:01:19

## Files not found
- sniper_conviction_log.csv not found

## Ghost Grid — brain log (grid-level events)
- Lines in window: 638 / 7,880 total
- **LEG_TP_SET: 20** (should track ~1:1 with fills)
- **GRID TP fired: 0** | GRID STOP: 0
- GridState reset: 77 | Stale timeout: 0
- GRID_PROTECTOR: 0 | Depth cap refused: 17
- BE_LOCK fires: 8 by magic: {'202': 8}
- GHOST_CACHE_FIRE (204): 0 | layer depths: []
- ARMED UP: 0 | ARMED DN: 0
- Grid TP R stats: {'n': 0}
- Grid Stop R stats: {'n': 0}

## Ghost Hunter fills
- Fills by magic: {'202': 20}
- No-SL fill rate: 0.0% (0 / 20 fills)
- Gate blocks by magic: {}
- Session distribution: {'ASIAN': 157, 'LONDON': 83, 'NY_CLOSE': 55}
- Conviction@fill by magic: {'202': {'n': 20, 'avg': 36.15, 'min': 17.4015, 'max': 58.5313, 'win_pct': 100.0}}

## Ghost Watcher management actions

## CAB Watcher
- Lines in window: 339,373 / 339,373
- PROTECTOR fired: 1 | R stats: {'n': 1, 'avg': 1.0, 'min': 1.0, 'max': 1.0, 'win_pct': 100.0}
- HARVESTER (partial+full): 0 | R stats: {'n': 0}
- REAPER fired: 0 | blocked: 0 | R stats: {'n': 0}
- ORDER_FAILED: 0 | retry gave up: 0
- Close deferred: 0 | Close failed: 0
- Regime by symbol: {}

## SuperTrend (per symbol)
- **AUDNZDm**: lines=23,825 | entries=5 | R_stats={'n': 3, 'avg': -0.28, 'min': -0.82, 'max': 0.39, 'win_pct': 33.3} | events={'ENTRY': 5, 'CLOSE_DECAYING': 2, 'R1_BE_LOCK': 1, 'CLOSE_DEAD': 1}
- **BTCUSDm**: lines=29,730 | entries=4 | R_stats={'n': 2, 'avg': 0.015, 'min': -0.26, 'max': 0.29, 'win_pct': 50.0} | events={'ENTRY': 4, 'CLOSE_DEAD': 1, 'CLOSE_DECAYING': 1}
- **ETHUSDm**: lines=26,450 | entries=10 | R_stats={'n': 4, 'avg': 0.0175, 'min': -0.3, 'max': 0.38, 'win_pct': 50.0} | events={'ENTRY': 10, 'CLOSE_DECAYING': 2, 'CLOSE_DEAD': 2, 'R1_BE_LOCK': 1, 'R2_LOCK_1R': 1, 'R3_LOCK_2R': 1}
- **EURGBPm**: lines=21,852 | entries=2 | R_stats={'n': 0} | events={'ENTRY': 2}
- **EURUSDm**: lines=25,299 | entries=3 | R_stats={'n': 2, 'avg': -0.355, 'min': -0.68, 'max': -0.03, 'win_pct': 0.0} | events={'SESSION_BLOCK': 105, 'ENTRY': 3, 'CLOSE_DECAYING': 2}
- **GBPUSDm**: lines=25,762 | entries=6 | R_stats={'n': 5, 'avg': -0.248, 'min': -0.73, 'max': 0.34, 'win_pct': 40.0} | events={'SESSION_BLOCK': 141, 'ENTRY': 6, 'CLOSE_DEAD': 1, 'CLOSE_DECAYING': 4}
- **USDJPYm**: lines=23,397 | entries=5 | R_stats={'n': 4, 'avg': 0.6225, 'min': -0.23, 'max': 2.48, 'win_pct': 50.0} | events={'ENTRY': 5, 'CLOSE_DECAYING': 2, 'R1_BE_LOCK': 1, 'R2_LOCK_1R': 1, 'R3_LOCK_2R': 1, 'CLOSE_DEAD': 2}
- **USOILm**: lines=23,755 | entries=7 | R_stats={'n': 6, 'avg': 0.325, 'min': -0.19, 'max': 1.94, 'win_pct': 66.7} | events={'ENTRY': 7, 'CLOSE_DEAD': 2, 'CLOSE_DECAYING': 4, 'R2_LOCK_1R': 1}
- **USTECm**: lines=0 | entries=0 | R_stats={'n': 0} | events={}
- **XAGUSDm**: lines=24,514 | entries=2 | R_stats={'n': 2, 'avg': 0.46, 'min': 0.03, 'max': 0.89, 'win_pct': 100.0} | events={'ENTRY': 2, 'CLOSE_DECAYING': 2}
- **XAUUSDm**: lines=21,475 | entries=6 | R_stats={'n': 4, 'avg': 0.2525, 'min': -0.05, 'max': 0.67, 'win_pct': 75.0} | events={'ENTRY': 6, 'CLOSE_DECAYING': 3, 'CLOSE_DEAD': 1}

## Unified session log
- Rows in window: 287,930 / 2,011,108
- Circuit breaker trips: 0 | times: []
- Magic isolation breaches: 0
- Regime distribution: {'RANGING': 177564, 'TRENDING_DOWN': 40597, 'TRENDING': 16849, 'EXHAUSTION': 19829, 'TRENDING_UP': 25229}

## Runner health
- HEARTBEAT_OK: 1380

