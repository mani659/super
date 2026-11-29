---
# Week 12 Trading Plan
**Period:** Oct 5 – Oct 9 2026
**Account:** 474167713 · Exness-MT5Trial15
**Phase:** Phase 2 Demo Testing — Restore measurement, decide from full history
**Last Updated:** Oct 4 2026

**RESTART_TIME:** Oct 5 00:06:46 UTC
*(First start Oct 5 00:06:27 UTC failed/retried after the Oct 5 IPC failure;
second start 19 s later held — probe B7.)*


---


## Errata
- Review correction (Oct 4 2026): the ST DECAYING bar gate keys off `df.index[-1]` on **M30** (`core/supertrend_bot.py:1453-1455`, `get_data` uses `config.timeframe = mt5.TIMEFRAME_M30`); an earlier review report misworded this as "H1". Tolerance 3 = three M30 bars (~1.5 h).
- E1: The W11 plan said "Friday Sep 30". Friday was Oct 2. The extract window started Sep 29, dropping Monday Sep 28 from every extract table.
- E2: The W11 plan expected CAB XAUUSDm sl_dist ~420 points. XAU point = $0.001, so 3.5x ATR ~ $103 = ~103,000 points. The field is live; the 420 target was a planning error.
- E3: Extract report virtual-fill counts (36/38/30/20) are NOT corroborated. logs/sniper_hunter.log shows 8 virtual fills Sep 29 and 10 Sep 30, none later. The hunter log is not "stale": it ends at the last event (Sep 30 11:30 UTC; arming suppressed by H22 12:00–16:00 UTC, then the stale F6 thesis D2).
- E4 [DISPUTED]: Liquidity-gate counts for Mon Sep 28. The extract report reads 29 PASS / 7 BLOCK; a review reading transposed it to 7 PASS / 29 BLOCK. The hunter log shows 14 virtual fills (= passes) on wall-date Sep 28, which fits neither. BLOCK counts are unrecoverable (raw log rolled). Best estimate: pass rate ~7–13% (virtual fills fell from ~100–125/day pre-gate to 8–14/day), consistent with the ~11% research baseline. The W12 "PASS < 5" widen trigger is not met (>= 32 passes in 3 days).
- E5: The extract report says retained logs begin Oct 2 12:27 UTC; the excerpt actually starts ~07:45 UTC. st_weekly_symbol_monitor.py hardcodes Sep 22–26 and lives at repo root, so its stdout is W10 data.
- E6: The W10 extract subtracted 3h from HTML times. HTML (MT5 server) stamps are true UTC; machine/log wall time is UTC+3. W10 session counts built from HTML times should be re-read.


---


## 1. Objective


W11 "measurement week" did not measure what it was meant to: D1, D2 and D3
meant three of five W10 changes were inert (ST exit fix ran per-cycle, a stale
F6 thesis silenced Ghost most of Oct 2, M15 TP was discarded by send_order
Phase 2). State this plainly. W12 restores measurement: the Oct 3–4 fixes
(T1, T2, T6a, T6b) make the running system match the documented system, and
the week decides R1–R4 from full-history evidence plus the Phase 4 replay.


---


## 2. What Is Running This Week


### Ghost Grid (XAUUSDm)
- Magic 202: SHADOW-ONLY since Oct 3 (`switches.ghost_grid."202"=false).
  Shadow fills log to logs/ghost_shadow_fills.csv via `_write_ghost_shadow_fill`
  (fully try/except wrapped, never gates firing). Zero live 202 fills expected.
- Magic 201: shadow mode, unchanged.
- Magic 204: live, N_LAYERS=2, unchanged. 204 can still fire.
- F6 gate: ST LONG thesis blocks UP_PROBE (unchanged logic). F6 block log now
  carries `ticket=` and `age_h=`, rate-limited to one line per 60 s per ticket.
  Stale theses are removed by T2 reconcile (180 s grace + 2 consecutive
  misses, 5 if the read is empty, mass-abort above 5).
- Liquidity gate: LIVE, pass-rate estimate 7–13%. "Working" trigger NOT met.


### SuperTrend (10 symbols — USTECm disabled)
- decaying_tolerance_bars = 3, now BAR-GATED on M30 (T1, Oct 3–4 fix).
  Timeout fires on the 4th distinct DECAYING bar: earliest DECAYING_TIMEOUT
  is now ~2.5 h after entry (60 min incubation + ~90 min of bars).
  Expect pct_over_2h near 100% for timeout exits — read net $/trade with CI
  (rule R3), not the hold-time jump.
- ST per-symbol allowlist `switches.st_symbol_allowlist`: DORMANT (null =
  all symbols allowed, zero behaviour change). Hot cut path for R4.
- No symbol retirements mid-week. EURGBPm n=2 in W11 (disable trigger n>=5
  not met).


### CAB Watcher (all symbols)
- Track A live on all symbols (XAUUSDm 3.5×). PROTECTOR now tighten-only
  (T6b): a restart-style state (done empty, SL already beyond BE) marks done
  and logs PROTECTOR_SKIPPED_ALREADY_TIGHTER instead of moving the SL.
- Track B order-block shadow (magic 999666) continues, logging-only.
  Activation needs unique zones + decided fills + two weeks of Track A
  measurement — no activation this week.
- IMMEDIATE_EXIT stays ON (`global_settings.cab_immediate_exit_enabled=true`,
  default) until the Phase 4 replay verdict, executed the same day per R2.
- All fluid matrix thresholds unchanged: PROTECTOR 1.2R, HARVESTER 2.0R,
  REAPER H4-structure-based.


---


## 3. Code Changes List (Oct 3–4, LIVE/DORMANT)


LIVE:
- T1 ST bar gate (M30): DECAYING counter increments once per new M30 bar
  (`df.index[-1]`), timeout on 4th distinct bar.
- T2 KR reconcile every 60 s heartbeat: removes theses missing on 2
  consecutive reads (5 if the read is empty); mass-abort above 5 removals
  with CRITICAL; margin>0 with empty read skips the cycle; virtual theses
  exempt; 180 s grace. F6 block log shows ticket/age (rate-limited 60 s).
- T6a ghost watcher two-channel cleanup: SYNC mismatch alone logs
  KR_SYNC_NOTICE and keeps the thesis; unregister needs heartbeat-snapshot
  (>=2 misses) AND the watcher's own read missing it.
- T6b CAB PROTECTOR tighten-only guard (see above).
- T3 logs/ghost_shadow_fills.csv + research/ghost_shadow_resolver.py.
- T4 `cab_immediate_exit_enabled` flag (default true = no behaviour change).

DORMANT:
- T5 `switches.st_symbol_allowlist` (null).

Tests: 19+13+14+23+21 (test_w12_changes.py new), import smoke OK.

Known restart side effect: CAB theses are lost for the 8 open positions
(entry_atr falls back to fresh M15 ATR in PROTECTOR/LOCK_GATE/CONT_TIGHTEN/
HARVESTER_TRAIL buffers). Listing before restart: 8 CAB positions, one at
R 1.06 (BTCUSDm SELL, +$4.70), none with SL beyond entry. Cost judged
negligible.


---


## 4. Pre-Committed Rules (verbatim)


R1 Ghost 202 live re-entry: >=50 resolved shadow fills with gate_202 true, spanning >=2 distinct weeks, logged after shadow logging starts, with the 95% bootstrap lower bound of mean net $/trade (net of spread) > 0.

R2 IMMEDIATE_EXIT: decided on the replay the same day it is run. Disable iff simulator fidelity passes (>=80% of non-IE trades within +/-0.25R) AND the 95% CI lower bound of mean per-trade delta ($, hold minus IE) > 0. Keep iff fidelity passes AND the upper bound < 0. Otherwise keep and re-run W13. Each IE trade is compared with its OWN counterfactual hold path.

R3 Kill criteria: by end of W14 a bot passes if, over >=100 closed trades inside W12-W14 only, net of spread and commission, the 95% lower bound of mean net $/trade > 0. Ghost 202 cannot reach n=100 at ~20/week: its live path is closed (state it, do not let the arithmetic imply it). If no bot passes: cut per runbook to ST on XAUUSDm + BTCUSDm.
R4 Capital breaker: equity < $6,000 at any time before end of W14 = immediate cut, timetable void.


### AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens)

AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens):
 (a) R3 verdict method: i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound of mean net $/trade, seed 20261023. Weekly-block bootstrap is reported as sensitivity only and cannot change the verdict.
 (b) R3 window: all trades CLOSED from 2026-10-05 00:00 to 2026-10-23 23:59:59 UTC, weekends included (crypto closes on Sat/Sun count).
 (c) R3 fallback REPLACED: if no bot passes, there is NO symbol cut and NO automatic switch-off. ST keeps running on all currently enabled pairs. Rationale: no per-symbol edge has been validated; XAUUSDm and BTCUSDm were positive only before Sep 23 and negative since. The R3 result is recorded as FAILED/PASSED per bot and nothing else changes automatically.
 (d) R4 unchanged ($6,000 hard stop). The R4 cut procedure in docs/W12_CUT_RUNBOOK.md is NOT amended by this entry; list it as an open owner question.
 (e) No other pre-committed rule is changed.

Amended R3 through the latest close (2026-10-16 20:04:44 UTC, weekends included):
CAB n=140 mean +$1.2724 (i.i.d. LB −$0.3184; weekly-block +$0.6431) **FAIL**;
ST n=105 mean −$1.2750 (i.i.d. LB −$2.3441) **FAIL**. See
research/w14_prep/r3_amended_status.md. (The pre-A1 numbers in §4 above used an
ad-hoc seed; only the seed changed, verdicts unchanged.)


### AMENDMENT A2 (owner, 2026-10-17)

AMENDMENT A2 (owner, 2026-10-17):
 (a) Ghost 201 stays **FALSE**. **R1 is CLOSED as unreachable** — shadow
     collection is discontinued. 202 and 201 are off; 204 is on. **W13-F3 is
     closed as by design** (the shadow writer is reachable only when switch
     `ghost_grid.201` is on, so silence with 201 off is by design — see
     research/w14_prep/fix4_shadow_writer_rootcause.md).
 (b) AMENDMENT A1(d) resolved: the R4 cut procedure in docs/W12_CUT_RUNBOOK.md
     is **KEPT unchanged** (capital-preservation cut); the A1(d) open owner
     question is closed and the runbook text is not amended.
 (c) Verified state (read-only, config mtime 2026-10-10 21:57:45 UTC):
     `st_symbol_allowlist = null` (dormant; key absent from config), **USTECm
     disabled** (absent from `symbols`), switches **unchanged**
     (`supertrend_enabled=true`, `cab_enabled=true`, `201=false`, `202=false`,
     `204=true`).
 (d) No other pre-committed rule is changed.


---


## 5. Daily Checklist

- Heartbeat: 5 threads alive, no dead-thread lines.
- SuperTrend: DECAYING n/3 counts repeat within one M30 bar (not per cycle);
  first DECAYING_TIMEOUT hold >= ~150 min.
- Ghost: GHOST_ARM_BLOCKED_ST_LONG carries `ticket=` and fires only while a
  live ST XAU long exists; zero Ghost 202 fills; 204 fires normally.
- KR: counts of KR_RECONCILE_STALE_THESIS / KR_RECONCILE_MASS_ABSENT /
  KR_SYNC_NOTICE (mass-absent or repeated errors = roll-back signal).
- Shadow: ghost_shadow_fills.csv rows/day and PASS split.
- CAB: IMMEDIATE_EXIT count with sl_dist_pts; watch 12:30/16:00 UTC
  clustering; PROTECTOR_SKIPPED_ALREADY_TIGHTER only right after restart.
- Equity vs $6,000 (R4); research/w12_kill_check.py output.


---


## 6. End-of-Week Triggers


| Trigger | Status to record |
|---------|------------------|
| R1–R4 statuses | per rule text above |
| ST DECAYING_TIMEOUT | hold-time distribution + net $/trade with CI |
| EURGBPm disable | only if n>=5 and negative |
| Track B | unique-zone count + decided count (no activation this week) |
| Liquidity gate | PASS count + avg P&L (widen trigger already not met) |


---


## 7. Explicitly Off the Table


Gate threshold changes; M15 TP fix; Track B live; lot size changes; new
gates; KR hard-block activation; more than one parameter change at once.


---


## 8. Account Context


W11 close: $6,325.63 (−$115.20 week, −36.7% from $10,000 inception).
W5 close $6,977.50 → W11 close = −$652 in six weeks (~−$109/week).
R4 breaker at $6,000 is $325.63 below the W11 close.

W11 KPI table (UTC; two bases labelled):

| Basis | CAB | Ghost 202 | ST | 204 |
|-------|-----|-----------|----|-----|
| HTML closed, Mon–Fri by close day (verified from ReportHistory-474167713.html) | n=81, WR 21.0%, net −$109.97 | n=19, WR 42.1%, net −$4.74 | n=50, WR 36.0%, net −$8.72 | 0 |
| Extract report, Sep 29 onward | n=67, −$272.52 | n=17, −$15.97 | n=41, −$4.92 | — |

HTML-closed sum −$123.43 vs equity change −$115.20 (difference = open P&L
+$8.23). CAB Monday +$165.54 closed came mostly from two Sep-25 runners
(XAUUSDm +$60.97, XAGUSDm +$109.70, held ~57–58 h; runners sum +$170.67,
Monday CAB total +$165.54 including other closes).

Daily equity (KPI ledger, UTC, last-row basis): Mon +~$186 (process-start
equity ~$6,448.5, no deposit), Tue −37.34, Wed −94.86, Thu −87.52,
Fri −79.12. Cross-check note: recomputing Tue–Fri from KPI last-row UTC-day
snapshots gives −37.59 / −92.21 / −89.31 / −81.69 (each within $0.25–$2.65;
boundary/basis difference, both values kept — DISCREPANCY - see errata,
research/w12/DOC_UPDATE_REPORT.md).

CAB exit split, Mon–Fri (trade ledger EXIT rows): IMMEDIATE_EXIT n=26
−$213.99 (0% WR, median hold 39 min); OSI n=44 −$117.18; runners (no ledger
EXIT row; [INFERRED] broker SL/trailing closes) n=11 +$221.20. Ledger-sum
cross-check: IE −$211.93, OSI −$117.68, runners implied +$219.64
(cent-level per-trade rounding accumulation; both values kept —
DISCREPANCY - see errata, research/w12/DOC_UPDATE_REPORT.md).
Seven XAU+XAG IE trades = −$183.1 (86% of IE loss). IE trades: mean MFE
0.06R, mean MAE 0.25R (never favourable). Oct 2 12:30 UTC: six IE exits
within ~1–2 minutes (XAU, XAG, EURUSD, GBPUSD, USDJPY, EURGBP), −$73.0,
one USD-factor move [likely US data release — NOT verified from files].
Seven CAB positions opened 12:00 UTC were effectively one USD-strength bet;
KR Layer-3 buckets bypassed by RAW_LOGGING_MODE.

Ghost 202 (19 fills Mon–Wed): ASIAN n7 +$3.43, LONDON n7 −$6.56, NY_CLOSE n5
−$1.61, NY_OVERLAP 0; H4-at-fill UP n15 −$11.73, DOWN n4 +$6.99. All SELL.
No Ghost 202 closes after Sep 30 11:30 UTC.

ST: pct_over_2h 9.8% (W11, Sep29+) vs 8.7% baseline. 21 DECAYING_TIMEOUT
exits Mon–Fri, 17 of 21 at 61.5–71.8 min hold. EURGBPm n=2 (disable trigger
n>=5 not met). 2–6h bucket n=4 +$1.42/trade (only supportive evidence).

Track B shadow: 75 raw log fills = 57 unique zones (in-memory dedupe resets
on restart; bursts Sep 26 00:21, Sep 27 23:00, Sep 28 00:38 wall). Window
fills: 38 raw / 36 unique. Simulator: 17 decided (41.2% WR, avg_R +0.011),
8 expired, 23 pending, 27 no_data. BUY 0/10, SELL 7/7 (market direction, not
edge). Break-even WR at the shadow geometry ~40.3%. The "$45.31 avg USD"
figure is unusable (8 XAU/XAG trades dominate).

Circuit breaker: daily_drawdown_pct is measured from process-start equity
(S6 reset never called). It reads +1.92% at W11 end vs a "daily" label.


---


## 9. Pending Analysis Results


- IE replay verdict (R2): PENDING — runs Phase 4, decided same day.
- Phase 3 A–E (restart buffer report, Track B fidelity, gate-pass counting,
  M15 TP two-point scope, H4/M15 ATR audit): PENDING.
- K1 baseline (research/w12_kill_check.py first output): PENDING.


---


*This document governs W12 decisions. One variable at a time.
Evidence before action.*
---

## W13 update (Oct 17 2026) — R3 window now has W12+W13 data

The R3 formal window is W12–W14 (Oct 5–23). Through W13 (data to Oct 16):
CAB n=140, mean net +$1.272/trade, 95% one-sided LB −$0.337 (i.i.d.) but
+$0.643 (weekly-block); ST n=105, mean −$1.275, LB −$2.307. **Neither passes
as written.** The CAB verdict is sensitive to the bootstrap definition (only
two weekly blocks exist) — fix the method before the W14 verdict. The W12-plan
"68" CAB count = W12 only; W12+W13 = 140 (both correct for their windows).
Full: docs/WEEK13_TRADING_PLAN.md §9 and MDP §4 W13-F2.
