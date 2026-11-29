# Step 5a - Ghost/ops token counts per UTC day
tokens from cab_watcher.log rotations (logs are UTC+3, day bucketed UTC)

| UTC day | CRITICAL | ERROR | FILL_NO_SL | FIRE_201_VIRTUAL | GHOST_CACHE_FIRE | GHOST_FIRE_SUMMARY | GHOST_LIQ_GATE_BLOCK | GHOST_LIQ_GATE_EXCEPTION | GHOST_LIQ_GATE_FAILOPEN | GHOST_LIQ_GATE_PASS | IMMEDIATE_EXIT | KR_SYNC_NOTICE | circuit_breaker | dead_thread |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-17 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 1 | 0 |
| 2026-10-18 | 0 | 3 | 0 | 0 | 0 | 16 | 15 | 0 | 0 | 1 | 0 | 0 | 1 | 0 |
| 2026-10-19 | 0 | 0 | 0 | 0 | 0 | 99 | 84 | 0 | 0 | 15 | 10 | 0 | 0 | 0 |
| 2026-10-20 | 0 | 1 | 0 | 0 | 0 | 106 | 96 | 0 | 0 | 10 | 10 | 0 | 0 | 0 |
| 2026-10-21 | 0 | 0 | 0 | 0 | 0 | 115 | 98 | 0 | 0 | 17 | 12 | 0 | 0 | 0 |
| 2026-10-22 | 0 | 0 | 0 | 0 | 0 | 76 | 64 | 0 | 0 | 12 | 6 | 0 | 0 | 0 |
| 2026-10-23 | 0 | 0 | 0 | 0 | 0 | 106 | 95 | 0 | 0 | 11 | 8 | 0 | 0 | 0 |
| TOTAL 10-17..23 | 0 | 4 | 0 | 0 | 0 | 518 | 452 | 0 | 0 | 66 | 46 | 0 | 2 | 0 |
