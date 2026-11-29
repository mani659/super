# Week 10 Extraction Summary (Sep 22-26 2026)

**Generated:** 2026-09-26 20:02:38

## Ghost 202

- **Audit CSV fills (magic 202):** 367
- **Armed events:** 437 (audit CSV, full week)
- **Magic 204 fills:** 1 (audit CSV)
- **MT5 closed 202 positions:** 367 | WR 41.7% | P&L $-121.79
- **GHOST_FIRE_QUALITY lines (retained logs):** 115 bars dist {'2': 25, '1': 77, '0': 13}

### Session Breakdown (MT5 open_time, full week)

| Session | n | Win Rate | Sum P&L | Avg P&L |
|---------|---|----------|---------|---------|
| ASIAN | 199 | 41.7% | $-40.34 | $-0.20
| LONDON | 66 | 42.4% | $-34.30 | $-0.52
| NY_OVERLAP | 1 | 0.0% | $-2.60 | $-2.60
| NY_CLOSE | 101 | 41.6% | $-44.55 | $-0.44

## SuperTrend

- **MT5 closed:** 39 | WR 41.0% | P&L $+11.65
- **Hold >2h:** 3/39 = 7.7% (full week)
- **Post-Sep-23 closes:** 33 trades, 3 over 2h = 9.1%

## CAB

- **Total closed:** 58
- **Win rate:** 25.9%
- **Sum P&L:** $-18.63
- **BUY:** 28 n, 25.0% WR | **SELL:** 30 n, 26.7% WR
- **IMMEDIATE_EXIT fires (retained logs):** 6
- **REAPER fires (retained logs):** 0
- **M5_CONTEXT (retained logs):** 41
- **CAB_ENTRY_QUALITY (retained logs):** 31

## Liquidity gate (retained logs only)

- GHOST_LIQ_GATE_PASS: 0 | BLOCK: 0
- GHOST_TP_DECISION M15_POOL: 0 | FLUID_OOB: 0
- GHOST_ARM_BLOCKED_SESSION: 6306 (per-hour TRUE UTC: {12: 1434, 13: 1852, 14: 1227, 15: 1793})

## Account

- **Equity (KPI Fri close):** $6440.83 @ 2026-09-25 21:22:48 | live Sat: $6446.63 | **Balance:** $6441.16

## Health

- **Heartbeat entries (retained):** 1533
- **Last heartbeat:** 2026-09-26 00:22:48,415 [UnifiedRunner] WARNING | Heartbeat OK | 5 threads alive | Equity=6440.83 P&L=-0.33
- **CIRCUIT BREAKER fires:** 0
- **DEAD THREADS fires:** 0
- **Process starts (retained):** ['2026-09-26 00:21:42.472000']

## Coverage
- unified_runner.log rotations retained from: 2026-09-24 22:45:56.708000
- CLOCK DOMAIN: all timestamps (logs, audit CSV, MT5 deals) run UTC+3 wall-clock; session classification subtracts 3h (100% agreement on 1869 audit ARMED rows). Window bounds use the same wall clock as all prior analyses.
- W10 trading Sep 22-24 covered by MT5 deals + audit CSV only (logs rolled).
- CAB OB shadow virtual fills (full log): 7 {'XAUUSDm': 1, 'ETHUSDm': 1, 'USOILm': 1, 'EURUSDm': 1, 'GBPUSDm': 1, 'EURGBPm': 1, 'XAGUSDm': 1}
