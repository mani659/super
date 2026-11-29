# W11 Data Extract Report — V1, Sep 29 00:00 UTC → Oct 3 23:59 UTC

Generated: 2026-10-03 (data through Oct 3 ~07:00 UTC; Sat, post Friday close).
Account: 474167713. Mode: READ-ONLY (no code/config/doc changes, no restarts,
no MT5 writes; MT5 reads attempted, API down — see §1).

## 0. Clock domains (read this before any timestamp)

Machine/log/audit/MT5-wall run **UTC+3** (machine offset measured +3:00;
audit-session proof carries over: 1869/1869 rows). **MT5 server stamps
(HTML export) are TRUE UTC** — proven this session by 16/17 exact-price
audit→HTML matches at audit_minus_HTML = +3.000–3.015h (1 orphan, no
price match). kpi_ledger, v2_risk_guard.csv, v2_shadow CSVs are true UTC
(labeled / utcfromtimestamp). All UTC-day buckets below use converted
times. CORRECTION: the W10 extract subtracted 3h from HTML times; that
was backwards — HTML needs no shift. W10 session counts using HTML
times should be re-read with direct UTC hours.

## 1. Header: window, files used, files MISSING

Window (UTC): 2026-09-29 00:00 → 2026-10-03 23:59.
Sources: ReportHistory-474167713.html (27,807 rows, closes through
Oct 3 00:00 UTC), sniper_v51_live_audit.csv (3,593 rows, STOPS Sep 30
14:59 wall), logs/unified_runner.log*.6 (retained from Oct 2 12:27 UTC),
logs/cab_watcher.log*.6 (from Oct 2 05:47 UTC), logs/sniper_hunter.log
(STALE — ends Sep 30 14:30 wall), logs/supertrend_*.log (full history),
logs/cab_ob_shadow.log (from Sep 26), logs/kpi_ledger.csv (live to
Oct 3 06:45 UTC), logs/trade_excursions.csv, data/trade_ledger.csv,
unified_session_log.csv, config/config.json (redacted copy),
logs/v2_risk_guard.csv + logs/v2_shadow_inverted_ghost.csv (V2 runner).
sniper_brain.log: ABSENT (never existed on disk).
sniper_conviction_log.csv: ABSENT (never existed on disk).
MT5 API: DOWN (initialize hangs; terminal busy/offline Saturday) —
HTML export used as outcome source instead.
MT5 HTML export: PRESENT and fresh at repo root (14.5 MB, through
Oct 3 00:00 UTC); copied into inputs/ (was already present, not a new
manual upload this session).
Step-1 notes: `research/st_weekly_symbol_monitor.py` lives at repo
ROOT, not research/ (plan path stale); it hardcodes the Sep 22–26
window and its MT5 init failed → its stdout is a W10 re-analysis via
HTML fallback, NOT W11 output. st_weekly run exit 0, extract_bot_logs
exit 0, cab_ob_shadow_analysis exit 0 (75 fills parsed).

## 2. Deploy verification (Step 2)

| # | Check | Result |
|---|---|---|
| a | Process restarts in window | UNKNOWN intra-week (Sep 29–Oct 2 12:27 UTC rolled away). None in retained window (heartbeat continuity, no start lines). ONE documented restart Sep 28 pre-window (operator message; prior session verified gate code + /3 + sl_dist_pts + Track B loaded after it). |
| b | Last restart after Sep 25–28 fixes | YES — Sep 28 restart postdates all Sep 23–24 file changes; Monday gate lines (29/7/0/0), /3 denominators, sl_dist_pts values and Track B ONLINE all observed post-restart. |
| c | Track A live (XAU SL ≈420 pts?) | 5 XAUUSDm CAB entries, all post-restart: SL $98.51 / $102.05 / $102.16 / $102.97 / $103.92. sl/ATR ratio NOT directly computable (0 CAB rows in audit CSV; MT5 API down so no ATR fetch). sl_dist_pts field live, XAU value 102,966.0 (point $0.001 → $102.97). The "≈420 pts" expectation is inconsistent with point=$0.001 (≈103k pts at 3.5×); dimensionless confirmation pending ATR data. Config 3.5 + post-restart entry timing = applied. |
| d | ST exit fix live (DECAYING /3) | YES — 145 log lines show /3, 0 show /1 (full ST-log history). Sample: `2026-09-29 17:47:40,829 [XAUUSDm] [INFO] #2466454843 DECAYING 1/3 \| SI=0.895 \| ER=0.223` |
| e | Liquidity-gate logging live (first line) | YES Monday Sep 28 01:07 (prior evidence). Zero gate lines in W11 retained logs because Ghost went silent Oct 2+ (see §3) and Sep 29–Oct 1 rolled. |
| f | config.json state | 10 symbols, USTECm ABSENT, XAUUSDm cab_entry cab_atr_multiplier 3.5 (+ note), switches: supertrend_enabled true, cab_enabled true, ghost_grid 201/202/204 all true. Full redacted copy: inputs/config.redacted.json. |

## 3. Log counts (UTC day; ROLLED = rotations start later; STALE = file ended)

| Pattern | 09-29 | 09-30 | 10-01 | 10-02 | 10-03 | Total retained |
|---|---|---|---|---|---|---|
| Heartbeat OK (threads min/max) | ROLLED | ROLLED | ROLLED | 974 (5/5) | 406 (5/5) | 1380, all 5 threads |
| DEAD THREADS | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| CIRCUIT BREAKER | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| reconnect FAILED | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| GHOST_LIQ_GATE_PASS / BLOCK / FAILOPEN / EXCEPTION | ROLLED | ROLLED | ROLLED | 0/0/0/0 | 0/0/0/0 | 0 (Mon Sep 28: 29/7/0/0, prior evidence) |
| GHOST_TP_DECISION M15_POOL / FLUID_OOB | ROLLED | ROLLED | ROLLED | 0/0 | 0/0 | 0 |
| M15_TP_TARGET (median dist_pts: n/a, 0 in retained) | 9 | 9 | 0 | 0 | 0 | 18 |
| GHOST_ARM_BLOCKED_SESSION | ROLLED | ROLLED | ROLLED | 12412 | 0 | 12412 |
| GHOST_ARM_BLOCKED_ST_LONG | ROLLED | ROLLED | ROLLED | 641 | 0 | 641 |
| GHOST_ARM_BLOCKED_H4_DOWN | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| ARMED UP / DN | ROLLED (audit: 129/0) | ROLLED (audit: 75/0... see note) | ROLLED | 0/0 | 0/0 | 0 (audit Sep 29: 129 ARMED, Sep 30: 75 ARMED; Oct 1+: audit stalled) |
| GHOST_CACHE_FIRE | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| GHOST_FIRE_QUALITY | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 (115 Monday, prior evidence) |
| FILL_NO_SL / ORDER_ERROR / ORDER_SKIP / 10016 | ROLLED | ROLLED | ROLLED | 0/0/0/0 | 0/0/0/0 | 0 |
| VIRTUAL_FILL magic=201 | 36 | 38 | 30 | 20 | 0 | 124 |
| DECAYING_TIMEOUT (ST logs, full history) | 2 | 8 | 2 | 6 | 0 | 18 |
| ST closes/day (ST logs) | 3 | 8 | 5 | 9 | 0 | 25 |
| ST entries/day (ST logs) | 7 | 12 | 6 | 16 | 0 | 41 |
| ST DEAD (ST logs) | 1 | 3 | 3 | 0 | 0 | 7 |
| ST ENTRY_QUALITY (XAU log) | 7 | 12 | 6 | 16 | 0 | 41 |
| ST_M1_TIMING_PROBE (V1 logs) | 0 | 0 | 0 | 0 | 0 | 0 (V2-only feature) |
| IMMEDIATE_EXIT (cab log; retained from Oct 2) | ROLLED | ROLLED | ROLLED | 14 | 0 | 14 (7 fires; see §5E) |
| REAPER fires | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| HARVESTER fires | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| OSI lines | ROLLED | ROLLED | ROLLED | 21 | 5 | 26 |
| PROTECTOR lines | ROLLED | ROLLED | ROLLED | 4 | 0 | 4 |
| LOCK_GATE | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| M5_CONTEXT | ROLLED | ROLLED | ROLLED | 18 | 0 | 18; m5_bars_in_dir {0:9, 1:3, 2:5, 5:1} |
| CAB_ENTRY_QUALITY | ROLLED | ROLLED | ROLLED | 18 | 0 | 18 |
| CAB_OB_VIRTUAL_FILL (dedicated log) | 11 | 8 | 10 | 9 | 0 | 38 |
| Stale-snapshot warnings | ROLLED | ROLLED | ROLLED | 0 | 0 | 0 |
| MAGIC_ISOLATION (logs + session CSV) | 0 breaches in window (all sources) | | | | | 0 |
| v2_risk_guard.csv rows (V2 runner, acct per protocol) | present Sep 29–Oct 2 | — | — | — | — | 303 |
| v2_shadow CSV rows (V2 runner) | present Sep 29–Oct 2 | — | — | — | — | 500 |

Note: audit ARMED Sep 29: 129 rows, Sep 30: 75 rows (171 ARMED + 17 magic-202 fills = 188 audit rows in window; Oct 1+ absent — file ends Sep 30 14:59 wall).

## 5A. Account (kpi_ledger, true UTC, n=6163 rows in window)

Start $6,627.34 (Sep 29 00:00) → end $6,325.63 (Oct 3 06:45) → week **−$301.71**. Min $6,315.10. Max daily_drawdown_pct 2.07%. Vs W10 close $6,440.83: −$115.20. Vs $6,600 trigger: BELOW by $274.37.

## 5B. Ghost 202 (HTML matched closes, n=17)

n=17, WR 35.3% (6/17), avg −$0.939, total −$15.97.
Session (UTC): ASIAN 6 (33.3%, −$4.56) | LONDON 7 (28.6%, −$6.56) | NY_OVERLAP 0 | NY_CLOSE 4 (50.0%, −$4.85).
ATR quartiles (audit-joined, n=17): Q1 ≤1.300: 50.0%, +$0.165 | Q2 ≤1.460: 50.0%, −$0.182 | Q3 ≤1.682: 25.0%, −$1.325 | Q4 ≤1.889: 20.0%, −$2.120.
H4 at fill: UP 15 (40.0%, −$0.782), DOWN 2 (0.0%, −$2.120). Regime: RANGING 15, EXHAUSTION 2.
Audit→HTML join rate: 17/17 (100%; 1 extra audit row Sep 29 03:00:31 has no price match — unmatched, reported).
R multiples (HTML close-time SL): 10× exactly −1.000 (full-SL hits), 3× exactly +1.000 on +$0.03 (BE-lock scratches), 3× artifacts +65.7/+79.4/+114.5 (SL trailed to near-entry by BE-lock, then drift). Mean R is meaningless under SL migration; distribution reported instead.
GHOST_TP_DECISION split: 0 lines retained → could not compute.
PASS→fill join: 0 PASS lines retained → could not compute (Monday Sep 28: 29/7/0/0 on 36 evaluations, prior evidence). Fill-vs-PASS verifiability from retained logs: could not compute.
Ghost exit reasons: could not compute (ledger has 0 Ghost EXIT rows; brain/conviction logs absent; watcher BE/HARVESTER lines absent retained).
Fill count vs W10: 17 vs 367 (−95.4%).

## 5C. Ghost 204 / 201

204 fires retained: 0. Ghost 201 VIRTUAL_FILL: 124 (36/38/30/20 Sep 29,30,Oct 1,2; 0 Oct 3).

## 5D. SuperTrend (HTML, n=41, WR 36.6% (15/41), avg −$0.120, total −$4.92)

Per symbol (n, WR, total): AUDNZDm 3, 33.3%, −$1.26 (NEG); BTCUSDm 4, 25.0%, −$9.37 (NEG); ETHUSDm 7, 28.6%, −$3.98 (NEG); EURGBPm 2, 0.0%, −$1.25 (NEG); EURUSDm 3, 0.0%, −$3.36 (NEG); GBPUSDm 4, 50.0%, −$1.98 (NEG); USDJPYm 4, 25.0%, +$1.11; USOILm 6, 50.0%, +$4.81; XAGUSDm 2, 100.0%, +$18.20; XAUUSDm 6, 50.0%, −$7.84 (NEG).
Hold buckets: 0–2h 37 (32.4%, −$10.59); 2–6h 4 (75.0%, +$5.67, avg +$1.417); 6h+ 0. pct_over_2h = 9.8% (baseline 8.7%, target >20%).
Exit reasons (ledger, 25/41 coverage): DEAD 7, DECAYING_TIMEOUT 18.
EURGBPm: W11 n=2, 0.0%, −$1.25. History: matrix ≤Sep 14 all-negative except Sep-14 +$0.70; scorecard Sep-22 week n=11 avg −$0.31 (negative); W10 n=11 −$3.42. Disable trigger needs W11 n≥5 → NOT MET (n=2).
XAUUSDm ST_M1_TIMING_PROBE rows: 0 (V2-only log; absent in V1 by design).

## 5E. CAB Track A (HTML, n=67, WR 17.9% (12/67), avg −$4.067, total −$272.52)

BUY 34 (23.5%, −$49.92, avg −$1.468); SELL 33 (12.1%, −$222.60, avg −$6.745).
Per symbol (n, WR, total): AUDNZDm 5, 20.0%, −$0.41; BTCUSDm 5, 60.0%, +$17.47; ETHUSDm 8, 12.5%, −$6.27; EURGBPm 8, 0.0%, −$5.10; EURUSDm 10, 10.0%, −$5.90; GBPUSDm 8, 25.0%, −$6.35; USDJPYm 6, 0.0%, −$7.24; USOILm 4, 25.0%, −$33.29; XAGUSDm 8, 25.0%, −$145.00; XAUUSDm 5, 20.0%, −$80.43.
Exit mix (ledger, 57/67 coverage): OSI 34 (−$104.65), IMMEDIATE_EXIT 23 (−$183.63).
XAUUSDm entries with SL distance: 2026-09-30 12:00 SELL o=4187.557 sl=4291.477 ($103.92); 2026-10-01 12:00 BUY o=4183.620 sl=4085.110 ($98.51); 2026-10-01 16:00 SELL o=4170.164 sl=4272.216 ($102.05); 2026-10-01 20:00 BUY o=4177.715 sl=4075.559 ($102.16); 2026-10-02 12:00 SELL o=4181.231 sl=4284.197 ($102.97). (Times UTC; sl/ATR ratio unavailable — no CAB audit rows, MT5 API down.)
IMMEDIATE_EXIT, each (R, held, sl_dist_pts): #2496365617 −0.20/89min/334.0; #2492529258 −0.28/29min/732.0; #2492529284 −0.27/29min/1135.0; #2492529544 −0.30/29min/2265.0; #2492529188 −0.28/30min/102966.0 (XAUUSDm); #2492529244 −0.21/30min/730.0; #2492529388 −0.20/64min/330.0. (Per-symbol: EURGBPm 330–334, EURUSDm 730, GBPUSDm 732, USDJPYm 1135, XAGUSDm 2265, XAUUSDm 102966. The ≈420 expectation is inconsistent with point=$0.001 (→≈103k pts at 3.5×); field is live and comparative, absolute target needs the point-size basis stated.)
MFE/MAE (excursions, 60/67 matched): MAE median 226.0 / mean 2943.2; MFE median 148.0 / mean 849.2 (points).
M5_CONTEXT × outcome (ticket join, 10/67 matched — retained-window tickets only): bars==0: n=6, WR 16.7%, avg −$5.713; bars>=1: n=4, WR 25.0%, avg −$8.618.

## 5F. CAB Track B shadow

38 virtual fills (UTC day: 09-29: 11, 09-30: 8, 10-01: 10, 10-02: 9; 10-03: 0). Per (symbol, dir) from dedicated log; full rows in inputs/cab_ob_shadow.log. Analysis stdout (full history): 75 parsed, 17 decided (41.2% WR, avg_R +0.011), 8 expired, 23 pending. Raw-line count 38 ≥ 30 threshold; decided-basis below it — threshold basis ambiguous, stated both.

## 5G. Anomalies

Naked trades (FILL_NO_SL): 0 (retained; hunter stale). Magic isolation breaches: 0 (logs + session CSV). Circuit breaker: 0. Reconnects: 0. Gap-open P&L: n/a (no weekend inside window; trailing Saturday had no trading). Stale-snapshot warnings: 0. Audit pipeline stall Sep 30 14:59 wall (no rows Oct 1–3 despite 124 magic-201 virtual fills + ST/CAB activity in retained logs) — relevant, open. Hunter log stale Sep 30 14:30. Brain/conviction logs absent (never existed). MT5 API down all session (reads only attempted). st_weekly_symbol_monitor path in plan is stale (lives at root) and hardcodes Sep 22–26 with MT5-failover to HTML (its stdout = W10 re-analysis, not W11).

## Could not compute (with reason)

- GHOST_TP_DECISION M15_POOL/FLUID_OOB split + M15_TP_TARGET median: 0 lines retained; Sep 29–Oct 1 rolled; Oct 2+ had no fires (suppressed).
- PASS→fill join + fill-vs-PASS verifiability + Ghost exit reasons: same log gap (Monday Sep 28 proof exists separately: 29/7/0/0).
- Ghost ATR/H4/regime splits beyond n=17 audit-joined subset: no ATR/H4 source for Oct fills (audit stalled, MT5 down).
- XAU sl/ATR ratio: no CAB audit rows exist at all; MT5 ATR unfetchable.
- ST_M1_TIMING_PROBE in V1: feature does not log there (V2-only).
- Per-symbol×per-day ST matrix: per-day totals + per-symbol totals reported separately (see §3/§5D).

## Files written (all under research/w11_extract/)

- W11_EXTRACT_REPORT.md (this file)
- stdout_extract_bot_logs.txt, stdout_st_weekly_monitor.txt, stdout_cab_ob_shadow_analysis.txt
- inputs/: sniper_v51_live_audit.csv, sniper_hunter.log, unified_runner.log+.1-.5, cab_watcher.log+.1-.5, cab_ob_shadow.log, supertrend_{10 symbols}.log (no rotations exist), kpi_ledger.csv, trade_excursions.csv, trade_ledger.csv (data/), unified_session_log.csv, config.redacted.json (login/password → ***REDACTED***), ReportHistory-474167713.html (pre-existing fresh export, copied as found)
- w11_package.zip (18,337,150 bytes: report + stdout + small inputs + redacted config)
- w11_logs_big.zip (21,760,950 bytes: unified/cab/supertrend rotations)
- Side effects outside w11_extract/: NONE — Step-1 scripts regenerate
  log_extract/summary.md, log_extract/runner_health.md,
  research/cab_ob_shadow_results.txt and
  research/st_weekly_monitor_20260926.txt in place; those four
  refreshed copies are preserved here as summary.md, runner_health.md,
  cab_ob_shadow_results.txt, st_weekly_monitor_20260926.txt, and the
  tracked originals were restored byte-identical via git checkout
  (verified: no `M` entries outside pre-existing Oct-1 cab docs work).
