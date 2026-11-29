# Week 13 Trading Plan
**Period:** Oct 12–16 2026
**Account:** 474167713 · Exness-MT5Trial15
**Phase:** First week with full log retention; measure ST and CAB (live book) and CAB Track B shadow; no new gates or parameters
**Last Updated:** Oct 17 2026

## 0. Scorecard — W11 plan vs W12 data

| W11-plan item | Verdict | Numbers |
|---|---|---|
| Threads/CB/naked trades held | HELD | 5 threads; CB 0; FILL_NO_SL per checklist (no exception reported) |
| Gate observable | HELD (Oct 9 only) | PASS 11 / BLOCK 53 / FAILOPEN 0 / EXCEPTION 0; full-week lost to rotation |
| Gate trigger (PASS<5 → widen) | NOT MET, not widened | Oct 9 alone has 11 passes; range stays 1.0–2.0 ATR |
| M15 TP held where visible | HELD | 11/11 M15_POOL Oct 9 |
| Track B count met, outcome pending | COUNT MET | 60 fills W12 (135 since Sep 26); hypothetical P&L PENDING |
| ST /3 held | HELD | /3 confirmed live |
| ST over-2h trigger (>20%) | NOT MET | 8.5% baseline → 9.6% W11 (per-cycle) → 14.0% W12 (first bar-gated week); 2–6h cohort n=7, 71% WR |
| Track A confirmed | HELD | Oct 9 XAUUSDm sl_dist/atr = 3.50, n=2 |
| Account >$6,600 | NOT MET | close $6,326.92 (low $6,199.55 Oct 8) |
| "No code changes" | NOT HELD between weeks (held during W11) | Oct 3–4 changes (T1/T2/T6a/T6b/T3/T4/T5), all documented per inventory |
| "202 live" | NOT HELD | shadow-only since Oct 3 (D1); 0 fills W12 |

W12-vs-W11 comparisons for ST exits, CAB and F6 blocks are CONFOUNDED by the
Oct 3–4 behaviour changes (T1 bar-gate, T6b protector skip, T2/T6a reconcile):
W12 is the first week with bar-gated tolerance — read it as a new-regime
baseline, not a trend continuation.

## 1. Objective

First week with full log retention; measure ST and CAB (live book) and CAB
Track B shadow; no new gates or parameters. Value now is measurement and
logging infrastructure (D6) — no live date implied.

## 2. Running

- Ghost 204 only; 201 and 202 off (D1/D2).
- ST on (10 symbols, EURGBPm flagged per D3 — stays enabled, FLAG ONLY),
  decaying_tolerance_bars = 3 (D4, no change).
- CAB Track A 3.5x (XAUUSDm, confirmed live W12-F6) and Track B shadow.
- Pre-W13 patch deployed (P1–P7); nothing else changes this week.

## 3. Allowed changes this week

None, except actions pre-committed in WEEK12 plan section 4: R2
(IMMEDIATE_EXIT flag flip on the day of the replay verdict) and R4 (cut if
equity < $6,000). Restart via start_bot.bat (first boot carries the patch +
201=false).

## 4. Daily checks

- Heartbeat 5 threads alive.
- BUILD_FINGERPRINT and SWITCH_STATE present after restart.
- Log span per file (alert if any family < 24 h at day 2).
- "MarketPulseEngine published" INFO count == symbols × 2 timeframes, then 0.
- KR_SYNC_NOTICE count == 0.
- FIRE_201_VIRTUAL == 0.
- 204 fires; circuit breaker 0; FILL_NO_SL 0.
- logs/ghost_shadow_fills.csv rows per day after each gate PASS (verifies
  201-off did not silence the 202 shadow writer; if rows stop, report it and
  consider switching 201 back on as a documented change).
- Kill check uses MINIMUM equity in kpi_ledger.csv since last check, not an
  end-of-day snapshot.
- Check for a windowless terminal64 process before each Sunday open.
- Writer-path recheck: confirm post-restart whether unified_session_log.csv
  and sniper_brain.log land in logs/ or are recreated at root (fact C).
- Commit test_w12_changes.py (untracked) with the patch set (fact D).

## 5. End-of-week export

ALL rotations, MT5 report, audit CSV, kpi_ledger, ST logs, cab_ob_shadow log,
session log, extract_bot_logs.py run (check the new STALE/INCOMPLETE block
first) + cab_ob_shadow_analysis.py.

## 6. Decision triggers

- Track B: n>=30 and positive hypothetical avg → shadow continues (no live
  consideration before W15).
- ST symbol disables: need n>=5 AND a documented decision (EURGBPm excluded
  per D3 — FLAG ONLY, no W13 action).
- Gate 5 lock review for BTCUSDm/XAUUSDm (lock ON HOLD).
- ST dead-branch decision at end of W13 (deferred per D5).
- 202/201 re-enable only by an explicit documented decision.

## 7. Account context

$6,326.92 (−36.7%). Live deployment not in view (D6). R4 $6,000 breaker
($326.92 of room) and R1–R3 still stand — see WEEK12 plan §4.

## 8. Pending items (unchanged unless closed above)

- Track B hypothetical P&L (run cab_ob_shadow_analysis.py): PENDING.
- cab_entry config-section question (probe D11 UNRESOLVED): PENDING recheck.
- Phase 4 IE replay → R2 verdict: PENDING.
- K1 baseline output: PENDING.
- R3 status after W12: ST mean −$1.87, 95% CI [−3.91, +0.14] (n=50); CAB mean
  +$1.28, CI [−1.51, +4.61] (n=68), ex top-3 −$0.90. Neither passes; n>=100
  reached in W13. (Approximate bootstrap, not the formal test.)

## 9. W13 Close-Out (Oct 17 2026)

**Documentation-only close-out. No code/config/switch changes; no restart.**

### 9.1 W12-plan scorecard vs W13 data

| W12-plan item | Verdict | Numbers |
|---|---|---|
| Threads/CB/naked trades held | HELD | 5 threads; CB 0; FILL_NO_SL 0 |
| Gate observable (full week) | HELD | Oct 12–16 PASS 61 / BLOCK 431 / FAILOPEN 0 / EXCEPTION 0; FIRE_201_VIRTUAL 0 |
| Gate trigger (PASS<5 → widen) | NOT MET, not widened | 61 passes in-week; range stays 1.0–2.0 ATR |
| Track B count / P&L | COUNT FAILED | 0 fills W13 (202 shadow writer silent since Oct 9, W13-F3); hypothetical P&L PENDING |
| ST over-2h trigger (>20%) | NOT MEASURED | not extracted this close-out (W13-F5); trigger not adjudicated |
| Account >$6,600 | NOT MET | close $6,372.54 (low $6,267.18 Oct 13) |
| "No code changes" | HELD | none in W13 (pre-W13 patch was Oct 11) |
| "202 live" | NOT HELD (by design) | shadow-only, 0 fills; 204 on (2 fires) |

### 9.2 W13 actuals

- Account: close **$6,372.54**, closed P&L **+$83.74**, low **$6,267.18**
  (Oct 13 00:58:31), DD −36.3%. R4 room $267.18 — breaker NOT triggered.
- By bot (close-time basis): CAB n=60 45.0% +$126.68 (ex-top-3 −$3.62);
  ST n=55 34.5% −$40.19; GHOST_204 n=2 −$2.75; GHOST_202 0. Total 117 +$83.74.
- ST per symbol: BTCUSDm −$22.97 (5th neg wk), XAUUSDm −$24.06 (neg W11–W13),
  XAGUSDm −$16.35, USOILm +$27.33, EURGBPm +$1.98 (n=3), ETHUSDm −$2.08.
- Reconciliation (W13-F1): +$83.74 reconciles to equity change +$45.62 via the
  Sun Oct 11 weekend crypto closes (−$35.88) + floating (Δ open −$2.24). The
  "gap" is NOT floating P&L alone.

### 9.3 R3 status through W13 (formal window ends W14)

Window W12–W14 (Oct 5–23); data through Oct 16. net = profit+commission+swap.

| Bot | n | mean net $/trade | i.i.d. one-sided 95% LB | weekly-block 95% LB | Pass? |
|-----|---|------------------|--------------------------|---------------------|-------|
| CAB | 140 | +$1.272 | −$0.337 | +$0.643 | No (as i.i.d.); method-sensitive |
| ST  | 105 | −$1.275 | −$2.307 | −$2.731 | No |

W12-plan CAB count reconcile: the plan's "68" = CAB W12 (Oct 5–9) only; the
Oct 5–16 (W12+W13) count is 140. Both are correct for their windows.

### 9.4 Delivered / outstanding

- Delivered: research/w13_close/partA_checks.{py,txt}; research/prereg/
  st_minute_in_bar.py (+ --selftest PASS) and PREREG_H-ST-2.md; doc updates
  (MDP v2.3, roadmap, todo_tracker v27, session_handoff, this plan,
  system_changelog, new WEEK14_TRADING_PLAN.md).
- Outstanding (carry to W14): ST pct_over_2h (W13-F5); 202 shadow writer
  (W13-F3); R2 IE replay; Track B hypothetical P&L; commit the patch set.

