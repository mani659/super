# Week 14 Trading Plan
**Period:** Oct 19–23 2026
**Account:** 474167713 · Exness-MT5Trial15
**Phase:** R3 verdict window (W12–W14); measure only — no new gates or parameters
**Last Updated:** Oct 17 2026

## 0. Scorecard — W13 plan vs W13 data

(Full detail: docs/WEEK13_TRADING_PLAN.md §9.)

| W13-plan item | Verdict | Numbers |
|---|---|---|
| Threads / CB / FILL_NO_SL held | HELD | 5 threads; CB 0; FILL_NO_SL 0 |
| Gate observable (full week) | HELD | PASS 61 / BLOCK 431 / FAILOPEN 0 / EXCEPTION 0; FIRE_201_VIRTUAL 0 |
| Gate trigger (PASS<5 → widen) | NOT MET, not widened | 61 passes; range stays 1.0–2.0 ATR |
| Track B count / P&L | COUNT FAILED | 0 W13 fills (202 shadow writer silent since Oct 9, W13-F3); P&L PENDING |
| ST over-2h trigger (>20%) | NOT MEASURED | not extracted (W13-F5) |
| Account >$6,600 | NOT MET | close $6,372.54 (low $6,267.18 Oct 13) |
| "No code changes" | HELD | none in W13 |
| "202 live" | NOT HELD (by design) | 0 fills; 204 on (2 fires) |

W13 is the **first full-retention week**; its numbers are clean (no rotation
loss). The W13-vs-W12 comparison is still confounded by the Oct 3–4 behaviour
changes for ST exits and F6 blocks.

## 1. Objective

Complete the R3 window (W12–W14, Oct 5–23) with clean measurement, run the
pre-registered H-ST-2 forward test, and reach the R3 verdict at week end.
No new gates; no parameter changes; value now is measurement + logging (D6).

## 2. Running

- Ghost 204 only; 201 and 202 off (D1/D2).
- ST on (10 symbols, EURGBPm flagged per D3 — stays enabled; first positive
  week W13, n=3 +$1.98), decaying_tolerance_bars = 3 (D4).
- CAB Track A live (XAUUSDm 3.5×); Track B shadow (magic 999666, logging only).
- Pre-W13 patch (P1–P7) active; nothing else changes.

## 3. Allowed changes this week

None, except actions pre-committed in W12 plan §4: R2 (IMMEDIATE_EXIT flag flip
on the day of the replay verdict) and R4 (cut if equity < $6,000). No restart
required this week.

## 4. Daily checks

- **terminal64 running with a visible window and logged in to 474167713.**
- **Runner heartbeat age < 5 min (age of the last "Heartbeat OK" line in
  logs/unified_runner.log).**
- **start_bot.bat console open** (the runner's launcher window is present).
- Heartbeat 5 threads alive; no dead-thread lines.
- Log span per file (retention now healthy — alert if any family < 24 h).
- "MarketPulseEngine published" INFO count == symbols × 2 timeframes, then 0.
- KR_SYNC_NOTICE == 0; FIRE_201_VIRTUAL == 0.
- 204 fires; circuit breaker 0; FILL_NO_SL 0.
- Liquidity-gate PASS/BLOCK counters; FIRE_202 shadow rows (202 silent since
  Oct 9 — if rows resume, note it).
- Kill check uses MINIMUM equity in kpi_ledger.csv since last check (R4 $6,000).
- Check for a windowless terminal64 process before each Sunday open.

## 4b. Pre-Sunday-open checklist (operating rule, W13-F8)

Before each Sunday market open (and after any terminal restart):

- [ ] Terminal up: `terminal64` running with a **visible window**, logged in to
      **474167713**.
- [ ] All open positions have a stop-loss attached.
- [ ] Failover EA (`UnifiedFailover`) attached to the chart.
- [ ] Runner relaunched (`start_bot.bat` console open; fresh "UNIFIED RUNNER —
      Starting" banner).
- [ ] `BUILD_FINGERPRINT` and `SWITCH_STATE` present in logs/unified_runner.log.

**RESTART_TIME: `<OWNER TO FILL, UTC>`** — record the UTC time of the post-outage
restart here (do not invent a value).

## 5. End-of-week export

ALL rotations, MT5 report, audit CSV, kpi_ledger, ST logs, cab_ob_shadow log,
session log, extract_bot_logs.py run (check the STALE/INCOMPLETE block first) +
cab_ob_shadow_analysis.py.

## 6. Decision triggers (end of W14)

- **R3 formal verdict.** Window W12–W14, ≥100 closed trades, net of spread and
  commission, 95% lower bound of mean net $/trade > 0. **Fix the bootstrap
  definition before the verdict** (i.i.d. vs weekly-block; CAB is sensitive —
  only two weekly blocks exist; see W13-F2). Through W13: CAB n=140 mean
  +$1.272 (LB −$0.337 i.i.d. / +$0.643 weekly-block); ST n=105 mean −$1.275
  (LB −$2.307). If no bot passes → cut per W12 plan §4 / docs/W12_CUT_RUNBOOK.md.
- **H-ST-2 forward test.** `python research/prereg/st_minute_in_bar_v2.py --cutoff
  2026-10-19` (verify sha256 093658fc… unchanged; v1 hash 771709de… SUPERSEDED by
  PREREG AMENDMENT 1). SUPPORTED iff weekly-block one-sided 95% LB of
  (mean R early − mean R late) > 0. The verdict is produced only when the sample
  threshold is met (early n≥60 AND ≥6 ISO weeks); the end of W14 produces
  INSUFFICIENT SAMPLE by design.
- **R4.** Equity < $6,000 at any time before end of W14 = immediate cut.
- **Track B.** n>=30 + positive hypothetical avg → shadow continues (no live
  before W15).
- **ST symbol disables.** Need n>=5 AND a documented decision (EURGBPm per D3).
- **202/201 re-enable** only by an explicit documented decision.

### AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens)

AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens):
 (a) R3 verdict method: i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound of mean net $/trade, seed 20261023. Weekly-block bootstrap is reported as sensitivity only and cannot change the verdict.
 (b) R3 window: all trades CLOSED from 2026-10-05 00:00 to 2026-10-23 23:59:59 UTC, weekends included (crypto closes on Sat/Sun count).
 (c) R3 fallback REPLACED: if no bot passes, there is NO symbol cut and NO automatic switch-off. ST keeps running on all currently enabled pairs. Rationale: no per-symbol edge has been validated; XAUUSDm and BTCUSDm were positive only before Sep 23 and negative since. The R3 result is recorded as FAILED/PASSED per bot and nothing else changes automatically.
 (d) R4 unchanged ($6,000 hard stop). The R4 cut procedure in docs/W12_CUT_RUNBOOK.md is NOT amended by this entry; list it as an open owner question.
 (e) No other pre-committed rule is changed.

This supersedes the R3 fallback wording ("If no bot passes → cut per W12 plan §4 /
docs/W12_CUT_RUNBOOK.md") in this section and in W12 plan §4. The R3 method is now
fixed (seed 20261023, i.i.d.); update the R3 numerator with amended numbers at
week end. Weekly-block remains sensitivity only.

Amended R3 through the latest close (2026-10-16 20:04:44 UTC, weekends included):
CAB n=140 mean +$1.2724 (i.i.d. LB −$0.3184; weekly-block +$0.6431) **FAIL**;
ST n=105 mean −$1.2750 (i.i.d. LB −$2.3441) **FAIL**. See
research/w14_prep/r3_amended_status.md. (The pre-A1 numbers in §6 above used an
ad-hoc seed; only the seed changed, verdicts unchanged.)

## 7. Account context

W13 close $6,372.54 (closed P&L +$83.74; ex-top-3 CAB effect −$3.62). Low
$6,267.18 (Oct 13). Live deployment not in view (D6). R4 $6,000 breaker has
$267.18 of room (min-equity basis). R1–R4 stand — see W12 plan §4.

## 8. Pending items (carried from W13)

- ST pct_over_2h extraction (W13-F5).
- 202 shadow-writer silence investigation (W13-F3) — code task.
- Phase 4 IE replay → R2 verdict (still NOT run).
- Track B hypothetical P&L (run cab_ob_shadow_analysis.py).
- cab_entry config-section question (probe D11 UNRESOLVED).
- Commit the pre-W13 patch set so the tree and repo agree.

## 9. Explicitly off the table

Gate threshold changes; M15 TP fix; Track B live; lot size changes; new gates;
KR hard-block activation; more than one parameter change at once.
