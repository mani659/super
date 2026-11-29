---
# Session Handoff — Super Bot V1
**Date:** Oct 17 2026
**Phase:** Week 14 — R3 verdict window (measure only); W13 close-out complete

## Status in one line

W13 (Oct 12–16) measured cleanly on full log retention: close $6,372.54,
closed P&L **+$83.74**. No code/config/switch changes were made in W13 or in
this close-out (documentation only). R3 verdicts land at end of W14.

## Decisions D1–D6 (unchanged)

- D1: Ghost 202 shadow-only since Oct 3 (switch false). D2: Ghost 201 off
  Oct 11; 204 on. D3: EURGBPm stays enabled (first positive week W13: n=3
  +$1.98) — FLAG ONLY. D4: ST decaying_tolerance_bars = 3 (no change).
  D5: ST sell-side dead branch deferred. D6: no live date implied; value now
  is measurement + logging.
- Rule (unchanged): every switch/config flip logged in todo_tracker the same day.

## W13 actuals (for the record)

Close $6,372.54; closed P&L +$83.74; low $6,267.18 (Oct 13); DD −36.3%.
Bots — CAB: 60 closes, 45.0% WR, +$126.68 (BUY 41.4%/SELL 48.4%; ex-top-3
−$3.62 — carried by 3 trades). ST: 55 closes, 34.5% WR, −$40.19 (BTCUSDm 5th
negative week −$22.97; XAUUSDm negative W11–W13 −$24.06; USOILm +$27.33).
204: 2 fires −$2.75. 202: 0 (off). CB 0. Liquidity gate Oct 12–16: PASS 61 /
BLOCK 431 / FAILOPEN 0 / EXCEPTION 0; FIRE_201_VIRTUAL 0.

Measurement reconciliation (W13-F1 errata): the +$83.74 closed P&L reconciles
to the full equity change +$45.62 (W12 close $6,326.92 → report $6,372.54) as
the **Sun Oct 11 weekend crypto closes (−$35.88)** plus floating P&L (Δ open
−$2.24) — NOT floating P&L alone. Balance identity: 83.74 − 35.88 = +47.86 =
kpi Δbalance.

## W13 close-out findings (full text: MDP §4 W13-F1–F7)

- W13-F1 reconciliation errata (above). W13-F2: R3 through W13 — CAB n=140
  mean +$1.272 (LB −$0.337 i.i.d. / +$0.643 weekly-block); ST n=105 mean
  −$1.275 (LB −$2.307); neither passes, formal verdict ends W14. W13-F3: 202
  shadow writer silent since Oct 9 (ghost_shadow_fills.csv no W13 rows despite
  gate PASSes). W13-F4: ST "DEAD-state" errata — bleed is broker stop-outs.
  W13-F5: ST pct_over_2h unmeasured (carry to W14). W13-F6: CAB concentration.
  W13-F7: deployed-tree drift = only extract_bot_logs.py vs the Oct 11 snapshot.

## Pre-registered hypothesis

H-ST-2 (ST BUY minute-in-bar 5–15 vs 15–30) frozen Oct 17:
research/prereg/PREREG_H-ST-2.md; script sha256
771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332. Forward
test starts Oct 19; decided by end of W14.

## Restart checklist outcome (W13 boot)

Pre-W13 patch restart Oct 11 10:00:38 UTC. NOTE: 3 RUNNER_START events since
Oct 11 (10:00:38, 10:04:02, 23:31:21); only the first is the documented patch
restart — the other two are unexplained (open_items_W13 §B). Retention fix
effective (all families ≥ 24 h by Oct 17).

## Open PENDING items

- ST pct_over_2h extraction (W13-F5) — carry to W14.
- 202 shadow-writer silence (W13-F3) — code investigation.
- Phase 4 IE replay → R2 verdict (still NOT run).
- Track B hypothetical P&L (run cab_ob_shadow_analysis.py).
- cab_entry config-section question (probe D11 UNRESOLVED).
- Commit the pre-W13 patch set (test_w12_changes.py + deploy changes) so the
  tree and repo agree.

## Immediate next steps

1. Run W14 per docs/WEEK14_TRADING_PLAN.md (daily checks; no code changes).
2. At end of W14: R3 formal verdict (fix bootstrap definition first) + H-ST-2
   forward test; then cut/continue per W12 plan §4.
3. Close the carried PENDING items; refresh project copies from the deployed
   tree (W12-F5 rule).

## Standing directives (unchanged)

No code changes mid-week without explicit request. One variable at a time.
V1/V2 separation. Every switches/config flip logged in todo_tracker same day.
Project copies refreshed from the deployed tree at each weekly handoff.
---
