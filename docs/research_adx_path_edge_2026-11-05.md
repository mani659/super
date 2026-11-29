# ADX / path / edge research - cab_multi_pair + CAB standalone

**Generated**: 2026-11-05, read-only analysis of `cab_performance_ledger.csv`, `cab_watcher_production.log`, both `ReportHistory` xlsx. No strategy/config/live changes. Money rounded to cents; n shown per cell. Broker-time CloseTime used for weekly buckets (MT5 reports are true UTC, bot logs UTC+3 - not mixed here).

Ledger window (full file): CloseTime **2026-09-13 22:38:23 -> 2026-11-05 10:22:56**, n=321 closed tickets (skipped 0 corrupt/skipped rows). Post-gate window: OpenTime >= 2026-09-13.

### 1.1 ADX bins at entry (`Intel_H4_ADX`) - FULL file

| ADX bin | n | WR | net USD | mean R | med R | BE% | net$\|BE=T | net$\|BE=F | mean MFE_R | mean MAE_R | exit mix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [0-25) | 92 | 55% | $861.96 | +0.147 | +0.050 | 50% | $2,175.15 | $-1,313.19 | 0.870 | -0.409 | H1_STRUCT_BREACH=32, BROKER_TP=27, BROKER_SL=21, OPP_H4_SIGNAL=8, STAGNATION_DECAY=4 |
| [25-30) | 37 | 41% | $-235.49 | +0.216 | -0.193 | 30% | $450.84 | $-686.33 | 0.888 | -0.448 | BROKER_SL=13, H1_STRUCT_BREACH=11, BROKER_TP=7, STAGNATION_DECAY=3, OPP_H4_SIGNAL=3 |
| [30-40) | 75 | 52% | $-240.79 | -0.058 | +0.049 | 47% | $877.81 | $-1,118.60 | 0.600 | -0.414 | H1_STRUCT_BREACH=25, BROKER_TP=19, BROKER_SL=18, OPP_H4_SIGNAL=12, STAGNATION_DECAY=1 |
| [40-50) | 55 | 53% | $145.46 | +0.297 | +0.049 | 51% | $977.59 | $-832.13 | 1.010 | -0.420 | BROKER_TP=18, H1_STRUCT_BREACH=17, BROKER_SL=10, OPP_H4_SIGNAL=10 |
| [50-60) | 33 | 73% | $255.55 | +0.271 | +0.050 | 67% | $540.66 | $-285.11 | 0.957 | -0.333 | BROKER_TP=12, H1_STRUCT_BREACH=10, BROKER_SL=5, OPP_H4_SIGNAL=4, STAGNATION_DECAY=2 |
| [60+) | 29 | 59% | $-4.19 | +0.540 | +0.050 | 55% | $446.67 | $-450.86 | 1.519 | -0.374 | BROKER_TP=12, H1_STRUCT_BREACH=8, BROKER_SL=6, OPP_H4_SIGNAL=3 |
| unknown | 0 | | | | | | | | | | |

### 1.1 ADX bins at entry (`Intel_H4_ADX`) - POST-GATE 2026-09-13+

| ADX bin | n | WR | net USD | mean R | med R | BE% | net$\|BE=T | net$\|BE=F | mean MFE_R | mean MAE_R | exit mix |
|---|---|---|---|---|---|---|---|---|---|---|---|
| [0-25) | 91 | 56% | $879.80 | +0.153 | +0.050 | 51% | $2,175.15 | $-1,295.35 | 0.880 | -0.408 | H1_STRUCT_BREACH=31, BROKER_TP=27, BROKER_SL=21, OPP_H4_SIGNAL=8, STAGNATION_DECAY=4 |
| [25-30) | 35 | 37% | $-257.04 | +0.228 | -0.314 | 31% | $450.84 | $-707.88 | 0.930 | -0.473 | BROKER_SL=13, H1_STRUCT_BREACH=10, BROKER_TP=7, OPP_H4_SIGNAL=3, STAGNATION_DECAY=2 |
| [30-40) | 74 | 53% | $-231.67 | -0.056 | +0.049 | 47% | $877.81 | $-1,109.48 | 0.608 | -0.417 | H1_STRUCT_BREACH=25, BROKER_TP=19, BROKER_SL=18, OPP_H4_SIGNAL=12 |
| [40-50) | 55 | 53% | $145.46 | +0.297 | +0.049 | 51% | $977.59 | $-832.13 | 1.010 | -0.420 | BROKER_TP=18, H1_STRUCT_BREACH=17, BROKER_SL=10, OPP_H4_SIGNAL=10 |
| [50-60) | 33 | 73% | $255.55 | +0.271 | +0.050 | 67% | $540.66 | $-285.11 | 0.957 | -0.333 | BROKER_TP=12, H1_STRUCT_BREACH=10, BROKER_SL=5, OPP_H4_SIGNAL=4, STAGNATION_DECAY=2 |
| [60+) | 29 | 59% | $-4.19 | +0.540 | +0.050 | 55% | $446.67 | $-450.86 | 1.519 | -0.374 | BROKER_TP=12, H1_STRUCT_BREACH=8, BROKER_SL=6, OPP_H4_SIGNAL=3 |
| unknown | 0 | | | | | | | | | | |

### 1.1b Hypothesis A read (`<30` vs `>=30`)

| window | n<30 / n>=30 | BE%<30 | BE%>=30 | mean R<30 | mean R>=30 | $/trade<30 | $/trade>=30 | SL-ish%<30 | SL-ish%>=30 |
|---|---|---|---|---|---|---|---|---|---|
| POST-GATE | 126/191 | 45% | 53% | +0.174 | +0.193 | $4.94 | $0.86 | 32% | 21% |
| FULL | 129/192 | 44% | 53% | +0.167 | +0.190 | $4.86 | $0.81 | 32% | 22% |

*(SL-ish = ExitReason containing SL/STAGNATION. verdict in Verdicts section.)*

### 1.2 Path / scrape proxy - FULL (n=321)

- ever reached +0.3R: **199 (62%)**; ever reached +0.5R: **161 (50%)**
- reached -0.5R MAE before +0.3R (when both timestamps present): **0%** of 10
- of trades that reached +0.3R, closed red anyway (gave back): **15%** (n=199)

### 1.2 Path / scrape proxy - POST-GATE (n=317)

- ever reached +0.3R: **199 (63%)**; ever reached +0.5R: **161 (51%)**
- reached -0.5R MAE before +0.3R (when both timestamps present): **0%** of 10
- of trades that reached +0.3R, closed red anyway (gave back): **15%** (n=199)

### 1.3 Outliers - FULL (n=321, net $782.50)

- top-1 ticket $558.84 = **71.4% of net** (of gross wins 9.8%)
- top-3 tickets $852.82 = **109.0% of net** (of gross wins 14.9%)

| week (Mon close UTC-broker) | n | net | top ticket | top$ % of wk net | flag |
|---|---|---|---|---|---|
| 2026-09-07 | 1 | -$9.12 | -$9.12 | n/a |  |
| 2026-09-14 | 44 | -$283.22 | $141.76 | n/a |  |
| 2026-09-21 | 52 | $39.85 | $144.64 | 363% | NON-EVIDENCE |
| 2026-09-28 | 56 | -$353.39 | $94.32 | n/a |  |
| 2026-10-05 | 42 | $459.80 | $108.57 | 24% |  |
| 2026-10-12 | 42 | $441.27 | $144.74 | 33% |  |
| 2026-10-19 | 36 | -$358.34 | $82.67 | n/a |  |
| 2026-10-26 | 29 | $434.95 | $558.84 | 128% | NON-EVIDENCE |
| 2026-11-02 | 19 | $410.70 | $149.24 | 36% |  |

### 1.3 Outliers - POST-GATE (n=317, net $787.91)

- top-1 ticket $558.84 = **70.9% of net** (of gross wins 9.8%)
- top-3 tickets $852.82 = **108.2% of net** (of gross wins 15.0%)

| week (Mon close UTC-broker) | n | net | top ticket | top$ % of wk net | flag |
|---|---|---|---|---|---|
| 2026-09-14 | 41 | -$286.93 | $141.76 | n/a |  |
| 2026-09-21 | 52 | $39.85 | $144.64 | 363% | NON-EVIDENCE |
| 2026-09-28 | 56 | -$353.39 | $94.32 | n/a |  |
| 2026-10-05 | 42 | $459.80 | $108.57 | 24% |  |
| 2026-10-12 | 42 | $441.27 | $144.74 | 33% |  |
| 2026-10-19 | 36 | -$358.34 | $82.67 | n/a |  |
| 2026-10-26 | 29 | $434.95 | $558.84 | 128% | NON-EVIDENCE |
| 2026-11-02 | 19 | $410.70 | $149.24 | 36% |  |

### 1.4 Paused / half-risk sanity

- **GBPUSDm**: ledger closes n=23, last close 2026-10-16 18:21:16 -> **0 closes after that date** (empirically consistent with the frozen Week 1-3 pause policy; no GBPUSDm/XAUUSDm dollars in any later window)
- **XAUUSDm**: ledger closes n=23, last close 2026-10-16 16:38:12 -> **0 closes after that date** (empirically consistent with the frozen Week 1-3 pause policy; no GBPUSDm/XAUUSDm dollars in any later window)
- **USOILm** (half-risk): closes n=34, net $-22.73; pre-Oct25 n=28 mean vol 0.039 net $-220.57; post-Oct25 n=6 mean vol 0.022 net $197.84 (vol ratio post/pre = 0.55)

### 1.5 Ledger-vs-statement cross-check (multi_pair, ReportHistory stamp 2026.11.01 10:52)

- Statement (true full account): Total Net Profit $-1,709.66 over 610 trades, window 2026-08-03 -> 2026-11-01. Ledger CSV: 321 tracked closes 2026-09-13 -> 2026-11-05, net $782.50 -> **the ledger is a tracking subset (starts mid-September; statement's August red block is outside it), not a 1:1 dump; windows are labeled, never mixed.**
- **Statement-grade nets for Part 3:** full-statement $-1,709.66 (n=610) | statement post-gate subset (closed >= 2026-09-13) $322.33 (n=302) | ledger-window $782.50 (n=321).
- Per-ticket join on 302 common tickets: 252/302 within $0.05, median |diff| $0.00, p90 $0.15, worst $38.30. The few worst rows are tracker-vs-statement bookkeeping quirks on single tickets (worth knowing; bin comparisons use the ledger uniformly, so relative reads hold).

## Part 2 - CAB standalone (log `cab_watcher_production.log`, unrotated; first HARVESTED 2026-07-26, last 2026-11-04; 288 distinct tickets from 305 harvest lines; 64 tickets harvested before 2026-07-30 labeled **backfill/legacy era** and excluded from all CAB tables (placeholder metric math: R=0.00, MFE=MAE=|Profit|), 0 KILLED-only tickets skipped)


CAB windows used below: **STATEMENT-ERA** = ts >= 2026-07-30 (n=224, net log-side $-10,792.28) and **POST-GATE** = ts >= 2026-09-13 (n=120, net $2,154.78). The statement (stamp 2026.11.01 10:52) is authoritative for $; every $ table is reconciled in 2.3b.

Ticket handling: one ticket can emit >1 HARVESTED line (GRID_VWAP_PARTIAL mid-cycle snapshot, then the final line with the whole-cycle $). Kept **last line per ticket**; ADX/Sub/Session carried over from the first line when the final line has placeholders.

Basis note: HARVESTED `Profit` = cycle realized $ in the log, deduped to last line per ticket; verified against `ReportHistory-262924445.xlsx` (stamp 2026.11.01 10:52) in 2.3b below. The statement is authoritative for $ totals.

### 2.1 By subtype - STATEMENT-ERA 2026-07-30+

| Subtype | n | net USD | WR | mean R | mean ADX (where known) | exit mix |
|---|---|---|---|---|---|---|
| GRID_BASE | 101 | $326.07 | 84% | +0.017 | 22.3 | GRID_VWAP_TARGET=83, HARD_STOP=6, GRID_KILL_ADX35=5, GRID_VWAP_PARTIAL=4, GRID_BE_RECOVERY=1, GRID_TIME_STOP=1, GRID_TRAIL_EXIT=1 |
| GRID_ADDON | 30 | $295.26 | 63% | +0.037 | 21.9 | GRID_VWAP_TARGET=18, HARD_STOP=6, GRID_KILL_ADX35=5, GRID_BE_RECOVERY=1 |
| GRID_RECOVERY_* | 2 | $1,013.54 | 50% | +0.360 | 20.4 | GRID_TIME_STOP=2 |
| INV_* | 12 | $129.63 | 25% | -0.162 | 66.1 | H1_STRUCT_INVALID=9, TRAILING_STOP=2, HARD_STOP=1 |
| CONT_* | 8 | $-2,610.13 | 0% | -0.386 | 36.4 | H1_STRUCT_INVALID=6, REAPER_FLIP=2 |
| UNKNOWN sub | 65 | $-9,955.78 | 31% | +0.072 | n/a | HARD_STOP=19, H1_STRUCT_INVALID=14, GRID_VWAP_TARGET=11, STRUCTURAL_FLIP=9, GRID_KILL_ADX35=6, TARGET_HIT=3, TRAILING_STOP=3 |

### 2.1 By subtype - POST-GATE 2026-09-13+

| Subtype | n | net USD | WR | mean R | mean ADX (where known) | exit mix |
|---|---|---|---|---|---|---|
| GRID_BASE | 85 | $312.95 | 84% | +0.009 | 22.3 | GRID_VWAP_TARGET=68, HARD_STOP=6, GRID_KILL_ADX35=4, GRID_VWAP_PARTIAL=4, GRID_BE_RECOVERY=1, GRID_TIME_STOP=1, GRID_TRAIL_EXIT=1 |
| GRID_ADDON | 24 | $275.08 | 62% | +0.049 | 21.8 | GRID_VWAP_TARGET=14, HARD_STOP=6, GRID_KILL_ADX35=3, GRID_BE_RECOVERY=1 |
| GRID_RECOVERY_* | 2 | $1,013.54 | 50% | +0.360 | 20.4 | GRID_TIME_STOP=2 |
| INV_* | 9 | $553.21 | 22% | -0.147 | 65.6 | H1_STRUCT_INVALID=7, TRAILING_STOP=1, HARD_STOP=1 |
| CONT_* | 0 | | | | | |
| UNKNOWN sub | 0 | | | | | |

### 2.2 Grid BASE only - STATEMENT-ERA 2026-07-30+

GRID_BASE distinct tickets n=101. Exit-family table (one row per ticket; PARTIAL-not-finalized cycles listed at their partial $ only):

| exit family | n | net USD | note |
|---|---|---|---|
| VWAP full target (pre-v1.1) | 83 | $10,677.10 |  |
| VWAP PARTIAL -> trail (v1.1, complete) | 1 | $254.50 |  |
| VWAP PARTIAL, final not yet logged | 4 | $312.36 | partial $ sum $312.36, remainder $ unknown (statement xlsx ends Nov 1) - partial-only $ EXCLUDED from net totals |
| kills (BE_RECOVERY/ADX35/TIME/STRUCT/HARD/FLIP) | 13 | $-10,917.89 |  |
| other | 0 | | |

Counts: 83 full-VWAP, 1 complete PARTIAL->TRAIL cycle(s), 4 triggered-a-partial cycle(s) whose final trail $ is not yet in the log, 13 kills.

### 2.2 Grid BASE only - POST-GATE 2026-09-13+

GRID_BASE distinct tickets n=85. Exit-family table (one row per ticket; PARTIAL-not-finalized cycles listed at their partial $ only):

| exit family | n | net USD | note |
|---|---|---|---|
| VWAP full target (pre-v1.1) | 68 | $10,659.50 |  |
| VWAP PARTIAL -> trail (v1.1, complete) | 1 | $254.50 |  |
| VWAP PARTIAL, final not yet logged | 4 | $312.36 | partial $ sum $312.36, remainder $ unknown (statement xlsx ends Nov 1) - partial-only $ EXCLUDED from net totals |
| kills (BE_RECOVERY/ADX35/TIME/STRUCT/HARD/FLIP) | 12 | $-10,913.41 |  |
| other | 0 | | |

Counts: 68 full-VWAP, 1 complete PARTIAL->TRAIL cycle(s), 4 triggered-a-partial cycle(s) whose final trail $ is not yet in the log, 12 kills.

*(GRID_BASE ADX: mean 22.3 statement-era -> CAB BASE trades run in the LOW-ADX regime that multi_pair's [0-25) bin also favours; n still small. `GRID_TRAIL_EXIT` final lines override the partial's exit tag - single ticket, single net.)*

### 2.3 Outlier share - CAB STATEMENT-ERA 2026-07-30+ (n=224, HARVESTED-$ net $-10,792.28)

- top-1 ticket $1,773.00; net is **not positive** ($-10,792.28), so share-of-net is undefined; share of gross wins 6.7%
- top-3 tickets $4,758.48; net is **not positive** ($-10,792.28), so share-of-net is undefined; share of gross wins 18.0%

| week (Mon harvest ts, wall UTC+3) | n | net | top ticket | top$ % of wk net | flag |
|---|---|---|---|---|---|
| 2026-07-27 | 11 | $-688.30 | $1,304.00 | n/a |  |
| 2026-08-03 | 8 | $-7,210.62 | $-6.47 | n/a |  |
| 2026-08-10 | 10 | $220.99 | $1,773.00 | 802% | NON-EVIDENCE |
| 2026-08-17 | 18 | $-1,131.30 | $627.00 | n/a |  |
| 2026-08-24 | 18 | $-1,146.55 | $5.49 | n/a |  |
| 2026-08-31 | 20 | $-1,612.24 | $73.85 | n/a |  |
| 2026-09-07 | 19 | $-1,379.04 | $11.38 | n/a |  |
| 2026-09-14 | 19 | $1,414.71 | $372.29 | 26% |  |
| 2026-09-21 | 13 | $2,742.73 | $1,443.88 | 53% | NON-EVIDENCE |
| 2026-09-28 | 26 | $-1,565.61 | $424.60 | n/a |  |
| 2026-10-05 | 24 | $1,352.22 | $366.00 | 27% |  |
| 2026-10-12 | 14 | $-19.30 | $242.48 | n/a |  |
| 2026-10-19 | 14 | $-1,863.42 | $276.64 | n/a |  |
| 2026-10-26 | 5 | $-473.41 | $1,541.60 | n/a |  |
| 2026-11-02 | 5 | $566.86 | $254.50 | 45% |  |

### 2.3 Outlier share - CAB POST-GATE 2026-09-13+ (n=120, HARVESTED-$ net $2,154.78)

- top-1 ticket $1,541.60 = **71.5% of net** (of gross wins 7.8%)
- top-3 tickets $3,410.08 = **158.3% of net** (of gross wins 17.2%)

| week (Mon harvest ts, wall UTC+3) | n | net | top ticket | top$ % of wk net | flag |
|---|---|---|---|---|---|
| 2026-09-14 | 19 | $1,414.71 | $372.29 | 26% |  |
| 2026-09-21 | 13 | $2,742.73 | $1,443.88 | 53% | NON-EVIDENCE |
| 2026-09-28 | 26 | $-1,565.61 | $424.60 | n/a |  |
| 2026-10-05 | 24 | $1,352.22 | $366.00 | 27% |  |
| 2026-10-12 | 14 | $-19.30 | $242.48 | n/a |  |
| 2026-10-19 | 14 | $-1,863.42 | $276.64 | n/a |  |
| 2026-10-26 | 5 | $-473.41 | $1,541.60 | n/a |  |
| 2026-11-02 | 5 | $566.86 | $254.50 | 45% |  |

*(Statement-deal rows in the log: HARVESTED $ totals over STATEMENT-ERA are reconciled in 2.3b; the log-only 2026-11-02..04 rows post-date the Nov-1 stamp.)*

### 2.3b HARVESTED-log vs statement (`ReportHistory-262924445.xlsx`, stamp 2026.11.01 10:52) reconciliation

- Statement total net (2026-07-30 -> stamp 2026.11.01 10:52): $-700.88; statement Positions n=258.
- Matched tickets (in both log and statement): 203 -> statement $-4,190.01 vs log $-4,190.01 (diff $0.00).
- Statement-only $: $3,489.13 (opens before the log window, meta timing, or tickets whose harvest line differs in tag handling).
- Statement-only tickets (55 closed positions netting $3,489.13): CAB's own trades closed with**out** a HARVESTED line - comment families: H4_INV_* (31), GRID_BASE/ADDON (20), CONT_* (8 approx), incl. 2 untagged; closes ranged 2026-07-30 -> 2026-10-27 (early-era logging gaps / restarts). These are excluded from every subtype table in this doc - so subtype rows cover the 203 logged cycles exactly.
- Whole-account statement net: $-700.88 = logged-cycles $-4,190.01 + unlogged-cycles $3,489.13.
- Largest nonzero per-ticket diffs: none (log matches statement exactly on every matched ticket).

### 2.4 Explicit non-test

**NO H1/M15 inversion parity claim is made anywhere in this document**: the ledger carries no per-inversion leg history and there is no bar-replay harness; that question requires one. This document does not estimate it.

## Part 3 - Cross-book comparison (honest, labeled windows)

| Metric | multi_pair (ledger, POST-GATE 09-13+) | CAB GRID_BASE (log, POST-GATE) | CAB INV_* (log, STATEMENT-ERA) |
|---|---|---|---|
| n | 317 | 85 | 12 |
| net | $787.91 (statement full-acct $-1,709.66 is the true whole-period figure) | $312.95 | $129.63 |
| success rate | BE rate 50% ; WR 55% | harvest WR 84% | WR 25% |
| left-tail | BROKER_SL 23% of closes | kills 12/85 = 14% | H1_STRUCT 9/12 = 75% |
| top-1 % of gross wins | 9.8% | 3.5% | 90.2% |

Note: 'net' cells can't be added across books; each book is a separate account (multi_pair 260714012 / CAB 262924445) with its own statement. CAB subtype tables cover only HARVESTED-logged cycles (203/258 statement positions; the 55 unlogged closed positions netted +$3,489.13 and are NOT in subtype rows).

### 3.1 Interpretation rules (fixed BEFORE reading the rows)

1. If multi_pair ADX bins were flat on BE rate / SL rate / mean R -> ADX is mostly frequency, not quality; **do not add an ADX live filter on multi_pair from this study alone** (rule applied regardless of the actual shape).
2. If CAB low-ADX GRID_BASE scrapes look like multi_pair's low-ADX bin -> read it as regime-to-product alignment only, **still not proof to spam lower-TF inversions**.
3. Any green week whose top ticket > ~50% of that week's net is flagged **NON-EVIDENCE** in the weekly tables above and is NOT identifiably an edge.
4. Bin/weekly reads are descriptive exactly; n per cell shown; no H1-vs-M15 claims (bar-replay harness missing).

### 3.2 Verdicts

**Data shape read:** multi_pair ADX bins are NOT flat and NOT monotone: [0-25) is the best bin (BE 51%, net +$879.80, n=91), [25-40) is a trough (BE 31%/47%, net -$257.04/-$231.67), [40-60) is healthy (BE 51%/67%), and [60+) shows mean +0.54R but median only +0.05R with net roughly flat (-$4.19) -> high-ADX 'wins' are carried by a few big payoffs, not by repeated quality. CAB matches this: GRID_BASE lives at mean ADX 22.3 (84% harvest WR low-ADX scrape product), while INV_* only fires at mean ADX ~66 (WR 22-25%, net carried by single outsized tickets, 90.2% of its gross wins is one ticket).

1. **Randomness / outlier dependence: HIGH.** multi_pair POST-GATE: top-1 ticket $558.84 = 70.9% of net, top-3 = 108% (dropping the 3 biggest winners flips the book negative); 2 of 5 green weeks NON-EVIDENCE (the 3 others hold top-ticket 24-36% of weekly net); and the statement-grade full account is actually -$1,709.66 (ledger's +$782.50 starts only mid-September). CAB POST-GATE: top-1 ticket $1,541.60 = 71.5% of the +$2,154.78 logged net; statement-era base is deeply red before that. Both books' dollar results are outlier-carried; the *exit-family structure* (CAB VWAP 84% WR) is the only repeatable-looking feature, and it nets roughly zero vs its kill set (+$10,677 VWAP vs -$10,918 kills statement-era).
2. **ADX quality filter on multi_pair: INCONCLUSIVE.** Bins are not flat, so cycle-frequency alone is not the whole story; but the effect is non-monotone (a 25-40 trough, not 'low better' nor 'high better'), the strongest candidate [0-25) n=91 is a single bin with competing low-n noise elsewhere, and rule #1 bars adding a filter from this study. No live change.
3. **Support for CAB lower-TF expansion: NO (default holds).** Every aggravating rule fires: green weeks carried >50% by one ticket (CAB Sep-21 53%, multi_pair Sep-21 363% / Oct-26 128% anomaly-flagged), post-gate CAB net is one ticket at 71.5%, and the INV_* slice (the closest lower-TF analogue) wins 22-25% with a 75-78% H1_STRUCT left-tail. Scaling a regime that is outlier-carried into more decisions per day multiplies the same tails with no demonstrated edge.
4. **What would flip these answers:** (a) statement-grade per-bin ADX evidence reproduced on >=2 full months with n>=50/bin and monotone quality ordering, (b) top-1 < ~30% of green-week net over >=6 weeks, (c) a bar-replay harness for any H1/M15 inversion question. Until then the frozen Week-3 live policy stands unchanged.
