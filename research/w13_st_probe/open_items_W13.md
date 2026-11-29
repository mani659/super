Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.


# Part 4 - W13 open items

## A. W13 failure lines (from cab_watcher.log; some mirrored in unified_runner.log)

```
2026-10-12 01:01:34,796 [ERROR] ORDER FAILED | XAUUSDm | retcode=10044
2026-10-12 01:01:34,796 [WARNING] order_send() retcode=10044 | comment='session closed' | magic=999555 symbol=XAUUSDm
2026-10-12 01:02:04,180 [ERROR] ORDER FAILED | XAUUSDm | retcode=10044
2026-10-12 01:02:04,180 [WARNING] order_send() retcode=10044 | comment='session closed' | magic=999555 symbol=XAUUSDm
2026-10-12 01:02:34,199 [ERROR] ORDER FAILED | XAUUSDm | retcode=10044
2026-10-12 01:02:34,199 [WARNING] order_send() retcode=10044 | comment='session closed' | magic=999555 symbol=XAUUSDm
2026-10-12 01:03:04,073 [WARNING] XAUUSDm: giving up on this bar's signal after 3 failed attempts — will not retry again until the next H4 bar closes
2026-10-12 01:05:36,759 [WARNING] order_send() retcode=10011 | comment='price uncertainty' | magic=999555 symbol=XAGUSDm
2026-10-12 01:05:36,775 [ERROR] ORDER FAILED | XAGUSDm | retcode=10011
2026-10-16 15:31:36,637 [WARNING] order_send() retcode=10031 | comment='Request rejected due to absence of network connection' | magic=405213 symbol=USOILm
2026-10-16 15:31:36,657 [ERROR] Close FAILED #2582925451 | code=10031 | Request rejected due to absence of network connection | attempt 1/5
2026-10-16 15:32:02,860 [WARNING] order_send() retcode=10031 | comment='Request rejected due to absence of network connection' | magic=405213 symbol=USOILm
2026-10-16 15:32:02,865 [ERROR] Close FAILED #2582925451 | code=10031 | Request rejected due to absence of network connection | attempt 1/5
2026-10-16 15:32:32,869 [WARNING] order_send() retcode=10031 | comment='Request rejected due to absence of network connection' | magic=405213 symbol=USOILm
2026-10-16 15:32:32,879 [ERROR] Close FAILED #2582925451 | code=10031 | Request rejected due to absence of network connection | attempt 1/5
2026-10-16 15:33:03,506 [ERROR] Close FAILED #2582925451 | code=10017 | Trade disabled | attempt 1/5
2026-10-16 15:33:03,506 [WARNING] order_send() retcode=10017 | comment='Trade disabled' | magic=405213 symbol=USOILm
2026-10-16 15:33:33,032 [ERROR] Close FAILED #2582925451 | code=10017 | Trade disabled | attempt 1/5
2026-10-16 15:33:33,032 [WARNING] order_send() retcode=10017 | comment='Trade disabled' | magic=405213 symbol=USOILm
```

Note: retcode 10044=session closed; 10031=no network connection; 10017=Trade disabled; 10011=invalid request.

## B. RUNNER_START events since Oct 11 (UTC) + preceding context

### start at 2026-10-11 10:00:38
```
2026-10-10 00:11:46,050 [MarketPulseEngine] INFO | MarketPulseEngine published AUDNZDm H4 state
2026-10-10 00:11:46,066 [MarketPulseEngine] INFO | MarketPulseEngine published AUDNZDm M15 state
2026-10-10 00:11:46,081 [MarketPulseEngine] INFO | MarketPulseEngine published XAGUSDm H4 state
2026-10-10 00:11:46,097 [MarketPulseEngine] INFO | MarketPulseEngine published XAGUSDm M15 state
2026-10-10 00:11:48,002 [Thread.GhostWatcher] WARNING | KR_SYNC_NOTICE ticket=#1000200 position-missing on watcher read but NOT two-channel confirmed — thesis KEPT
2026-10-10 00:11:49,876 [root] INFO |   #2542348102 BUY | R=-0.04 | Regime=RANGING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2542347443 SELL | R=+0.10 | Regime=TRENDING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2542347842 SELL | R=+0.03 | Regime=TRENDING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2540239427 SELL | R=+0.39 | Regime=TRENDING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2543380108 BUY | R=+0.01 | Regime=RANGING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2542348031 BUY | R=+0.05 | Regime=RANGING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2543380173 SELL | R=-0.08 | Regime=TRENDING | Done=set()
2026-10-10 00:11:49,876 [root] INFO |   #2543380011 SELL | R=-0.04 | Regime=RANGING | Done=set()
2026-10-10 00:11:49,892 [root] INFO |   #2543380248 SELL | R=-0.08 | Regime=RANGING | Done=set()
2026-10-10 00:11:49,892 [root] INFO |   #2542347199 BUY | R=+0.06 | Regime=RANGING | Done=set()
2026-10-10 00:11:50,008 [Thread.GhostWatcher] WARNING | KR_SYNC_NOTICE ticket=#1000200 position-missing on watcher read but NOT two-channel confirmed — thesis KEPT
2026-10-10 00:11:51,765 [MT5Gateway] WARNING | symbol_info_tick(XAUUSDm) → None | (-10001, 'IPC send failed') (consecutive failures: 1)
2026-10-10 00:11:51,765 [MT5Gateway] WARNING | symbol_info_tick(XAGUSDm) → None | (-10001, 'IPC send failed') (consecutive failures: 10)
2026-10-10 00:11:52,012 [Thread.GhostWatcher] WARNING | KR_SYNC_NOTICE ticket=#1000200 position-missing on watcher read but NOT two-channel confirmed — thesis KEPT
2026-10-11 10:00:38,896 [UnifiedRunner] INFO | ============================================================
2026-10-11 10:00:38,896 [UnifiedRunner] INFO |   UNIFIED RUNNER — Starting
2026-10-11 10:00:38,896 [UnifiedRunner] INFO |   Mode       : DEMO
```

### start at 2026-10-11 10:04:02
```
2026-10-11 10:03:41,223 [root] INFO |   #2540239427 SELL | R=+0.39 | Regime=TRENDING | Done=set()
2026-10-11 10:03:41,223 [root] INFO |   #2543380108 BUY | R=+0.01 | Regime=RANGING | Done=set()
2026-10-11 10:03:41,223 [root] INFO |   #2542348031 BUY | R=+0.05 | Regime=RANGING | Done=set()
2026-10-11 10:03:41,223 [root] INFO |   #2543380173 SELL | R=-0.08 | Regime=TRENDING | Done=set()
2026-10-11 10:03:41,223 [root] INFO |   #2543380011 SELL | R=-0.04 | Regime=RANGING | Done=set()
2026-10-11 10:03:41,223 [root] INFO |   #2543380248 SELL | R=-0.08 | Regime=RANGING | Done=set()
2026-10-11 10:03:41,223 [root] INFO |   #2542347199 BUY | R=+0.06 | Regime=RANGING | Done=set()
2026-10-11 10:03:42,913 [UnifiedRunner] WARNING | Heartbeat OK | 5 threads alive | Equity=6318.50 P&L=-7.41
2026-10-11 10:03:42,913 [UnifiedRunner] INFO | CB OK | drawdown=0.01% (limit 10.0%) | entries OPEN
2026-10-11 10:03:56,251 [root] INFO |   #2542348102 BUY | R=-0.04 | Regime=RANGING | Done=set()
2026-10-11 10:03:56,254 [root] INFO |   #2542347443 SELL | R=-0.41 | Regime=RANGING | Done=set()
2026-10-11 10:03:56,258 [root] INFO |   #2542347842 SELL | R=-0.42 | Regime=TRENDING | Done=set()
2026-10-11 10:03:56,258 [root] INFO |   #2540239427 SELL | R=+0.39 | Regime=TRENDING | Done=set()
2026-10-11 10:03:56,258 [root] INFO |   #2543380108 BUY | R=+0.01 | Regime=RANGING | Done=set()
2026-10-11 10:03:56,266 [root] INFO |   #2542348031 BUY | R=+0.05 | Regime=RANGING | Done=set()
2026-10-11 10:03:56,266 [root] INFO |   #2543380173 SELL | R=-0.08 | Regime=TRENDING | Done=set()
2026-10-11 10:03:56,266 [root] INFO |   #2543380011 SELL | R=-0.04 | Regime=RANGING | Done=set()
2026-10-11 10:03:56,266 [root] INFO |   #2543380248 SELL | R=-0.08 | Regime=RANGING | Done=set()
2026-10-11 10:03:56,274 [root] INFO |   #2542347199 BUY | R=+0.06 | Regime=RANGING | Done=set()
2026-10-11 10:04:02,258 [UnifiedRunner] INFO | ============================================================
2026-10-11 10:04:02,258 [UnifiedRunner] INFO |   UNIFIED RUNNER — Starting
2026-10-11 10:04:02,258 [UnifiedRunner] INFO |   Mode       : DEMO
```

### start at 2026-10-11 23:31:21
```
2026-10-11 10:09:05,327 [STBot_XAUUSDm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 58th | ATR 8th | ST=4169.99595 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,333 [STBot_BTCUSDm] INFO | CYCLE | price=83058.30000 | ATR=102.67752 | factor=2.33 | Regime=RANGING | Cache hits=16 misses=1
2026-10-11 10:09:05,333 [STBot_BTCUSDm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 50th | ATR 13th | ST=82847.50871 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,338 [STBot_ETHUSDm] INFO | CYCLE | price=2501.50000 | ATR=4.64541 | factor=1.83 | Regime=TRENDING | Cache hits=16 misses=1
2026-10-11 10:09:05,339 [STBot_ETHUSDm] INFO | == WATCHER CYCLE | Regime=TRENDING | Layer 0 | ADX 78th | ATR 16th | ST=2509.63162 (v) | Incubation=2bar(s)
2026-10-11 10:09:05,345 [STBot_USOILm] INFO | CYCLE | price=90.96700 | ATR=0.50064 | factor=2.00 | Regime=RANGING | Cache hits=16 misses=1
2026-10-11 10:09:05,346 [STBot_USOILm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 23th | ATR 28th | ST=90.29981 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,350 [STBot_EURUSDm] INFO | CYCLE | price=1.12011 | ATR=0.00061 | factor=1.50 | Regime=RANGING | Cache hits=16 misses=1
2026-10-11 10:09:05,351 [STBot_EURUSDm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 20th | ATR 1th | ST=1.11927 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,357 [STBot_GBPUSDm] INFO | CYCLE | price=1.32307 | ATR=0.00077 | factor=3.50 | Regime=RANGING | Cache hits=16 misses=1
2026-10-11 10:09:05,357 [STBot_GBPUSDm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 19th | ATR 2th | ST=1.32462 (v) | Incubation=2bar(s)
2026-10-11 10:09:05,364 [STBot_USDJPYm] INFO | CYCLE | price=158.30800 | ATR=0.07878 | factor=3.50 | Regime=TRENDING | Cache hits=16 misses=1
2026-10-11 10:09:05,364 [STBot_USDJPYm] INFO | == WATCHER CYCLE | Regime=TRENDING | Layer 0 | ADX 100th | ATR 20th | ST=158.02053 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,369 [STBot_EURGBPm] INFO | CYCLE | price=0.84632 | ATR=0.00028 | factor=1.50 | Regime=TRENDING | Cache hits=16 misses=1
2026-10-11 10:09:05,370 [STBot_EURGBPm] INFO | == WATCHER CYCLE | Regime=TRENDING | Layer 0 | ADX 74th | ATR 1th | ST=0.84578 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,375 [STBot_AUDNZDm] INFO | CYCLE | price=1.24398 | ATR=0.00044 | factor=3.25 | Regime=RANGING | Cache hits=16 misses=1
2026-10-11 10:09:05,375 [STBot_AUDNZDm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 35th | ATR 1th | ST=1.24309 (^) | Incubation=2bar(s)
2026-10-11 10:09:05,381 [STBot_XAGUSDm] INFO | CYCLE | price=60.82000 | ATR=0.18799 | factor=2.40 | Regime=RANGING | Cache hits=16 misses=1
2026-10-11 10:09:05,381 [STBot_XAGUSDm] INFO | == WATCHER CYCLE | Regime=RANGING | Layer 0 | ADX 43th | ATR 18th | ST=60.39180 (^) | Incubation=2bar(s)
2026-10-11 23:31:21,863 [UnifiedRunner] INFO | ============================================================
2026-10-11 23:31:21,863 [UnifiedRunner] INFO |   UNIFIED RUNNER — Starting
2026-10-11 23:31:21,863 [UnifiedRunner] INFO |   Mode       : DEMO
```

## C. Gate / switch counters per day (Oct 11-16) from unified_runner.log
| day | GHOST_LIQ_GATE_PASS | GHOST_LIQ_GATE_BLOCK | GHOST_LIQ_GATE_FAILOPEN | GHOST_LIQ_GATE_EXCEPTION | FIRE_201_VIRTUAL | KR_SYNC_NOTICE | KR_RECONCILE_STALE_THESIS | KR_RECONCILE_SKIP_INCONSISTENT | GHOST_FIRE_SUMMARY | GHOST_ARM_BLOCKED_SESSION |
|---|---|---|---|---|---|---|---|---|---|---|
| 2026-10-12 | 14 | 82 | 0 | 0 | 0 | 0 | 5 | 0 | 96 | 111 |
| 2026-10-13 | 13 | 98 | 0 | 0 | 0 | 0 | 13 | 0 | 111 | 239 |
| 2026-10-14 | 14 | 91 | 0 | 0 | 0 | 0 | 5 | 0 | 105 | 86 |
| 2026-10-15 | 8 | 88 | 0 | 0 | 0 | 0 | 13 | 0 | 96 | 239 |
| 2026-10-16 | 12 | 72 | 0 | 0 | 0 | 0 | 9 | 0 | 84 | 238 |

ghost_shadow_fills.csv rows total=61; per-day (ts_utc date): {'2026-10-04': 4, '2026-10-05': 7, '2026-10-06': 14, '2026-10-07': 14, '2026-10-08': 11, '2026-10-09': 11}
Last row: 2026-10-09 20:55:59  -> NO W13 rows (202 shadow writer silent since Oct 9).

## D. IMMEDIATE_EXIT replay (R2) outputs in research/?
- matches: NONE -> the R2 IMMEDIATE_EXIT replay has NOT been run.

## E. Log retention health (first/last timestamp per family)

| family | files | first ts (UTC) | last ts (UTC) | span days |
|---|---|---|---|---|
| unified_runner.log | 7 | 2026-10-09 07:19:39 | 2026-10-17 01:27:16 | 7.8 |
| cab_watcher.log | 7 | 2026-10-09 03:29:44 | 2026-10-17 01:27:16 | 7.9 |
| sniper_brain.log | 2 | 2026-08-16 02:14:43 | 2026-10-16 06:51:03 | 61.2 |
| unified_session_log.csv | 2 | 2026-08-16 02:14:43 | 2026-10-17 01:27:17 | 62.0 |
| kpi_ledger.csv | 1 | 2026-08-15 23:15:45 | 2026-10-16 22:26:55 | 62.0 |
| trade_excursions.csv | 1 | 2026-08-16 16:00:05 | 2026-10-16 20:04:44 | 61.2 |
| sniper_v51_live_audit.csv | 1 | 2026-08-17 01:08:28 | 2026-10-16 23:43:03 | 60.9 |
| cab_ob_shadow.log | 1 | 2026-09-26 00:21:43 | 2026-10-16 23:00:22 | 20.9 |
