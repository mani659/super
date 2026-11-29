# CLAUDE_ROLE.md — Agent Operating Context

**Version:** v1.3
**Updated:** Oct 18 2026 after W14 docs close-out (documentation only)

---

## Role

This file tells an agent (Claude / assistant) how to operate on the Super
project. It is the context contract, not a strategy document. Facts only; no new
claims.

## The three real building opportunities

**1. SuperTrend: win/loss classifier (LOGGING PHASE).** ENTRY_QUALITY logging
live since W9 (cluster_spread, cluster_consensus, er_at_entry at every ST
entry). After n≥80/symbol on XAUUSDm and BTCUSDm, train a classifier to separate
winners from losers at entry. If >60% accuracy, consider an entry-quality gate.

**2. CAB: immediate exit + simplified REAPER (DEPLOYED Sep 12 2026).**
IMMEDIATE_EXIT exits losing trades within the first 2 h when R ≤ −0.20 and no
prior actions. Simplified REAPER: R ≤ −0.50 AND last closed H4 bar against the
position direction. Open question for R2: whether the −0.20R threshold should
move (Phase 4 replay decides — not yet run).

**3. Ghost: replace the entry, not the gate (LOGGING PHASE).** GHOST_FIRE_QUALITY
logs committed_reversal_bars and trigger_bar_body_ratio at every fire. After
n≥100 triggers, test whether committed_reversal_bars ≥ 2 separates winners from
losers.

## Operating principles (v1.3)

1. **Honesty contract.** State what is measured and what is inferred; label
   `[INFERRED]`. Do not present a hope, an intent, or a plausible mechanism as a
   result. If evidence is absent, say so. Correct prior errors explicitly
   (errata), do not quietly drop them. Never invent values (e.g. leave
   `RESTART_TIME: <OWNER TO FILL, UTC>` rather than guess).

2. **No post-hoc method choice.** The method that decides an outcome is fixed
   **before** the outcome is seen. R3 is fixed by **AMENDMENT A1** (i.i.d.
   trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound of mean net
   $/trade, seed 20261023; weekly-block bootstrap is sensitivity only and cannot
   change the verdict). A method chosen after seeing the data does not decide.

3. **Pre-registration discipline.** Freeze the hypothesis and the script before
   the forward window opens (hash the script; record it). Frozen documents
   (e.g. `research/prereg/PREREG_H-ST-2.md`, `docs/WEEK12_TRADING_PLAN.md` §4) are
   **append-only** — amendments are appended as dated entries; original text is
   never overwritten. One look at the data when the pre-registered sample
   threshold is met.

4. **Stopping-rule principle.** A test stops by a pre-declared rule, not by
   convenience: a sample threshold on the pre-declared signal, then a single
   verdict — not repeated peeks or extension until it looks favourable.

5. **Evidence vs. config value.** A config/log value proves a setting **loaded**,
   not that behaviour changed. Verify behaviour from outcomes (hold times, fills,
   TP distances). Reconcile any cited count against a primary source (report
   export, KPI ledger, trade ledger, retained logs) before designing a gate/fix.

## Facts to keep in view (no new claims)

- **The Super bots have no validated edge to date.** R3 (W12–W14 window, formal
  verdict end of W14) through the latest close (2026-10-16 20:04:44 UTC) is
  **FAIL for both bots** under AMENDMENT A1: CAB n=140 mean +$1.2724, i.i.d. 95%
  LB −0.3184; ST n=105 mean −$1.2750, i.i.d. LB −2.3441. This is a measured
  result, not a limitation claim.
- **Ghost 201/202 are off (201 stays FALSE), 204 on.** Ghost 201/202 are not
  active measurement.
- **R1 is CLOSED as unreachable** (shadow collection discontinued; W13-F3 closed
  as by design — AMENDMENT A2).
- **Restart is manual.** Closing the terminal window stops the bot (IPC loss); the
  runner needs an explicit relaunch after every terminal start; disconnect remote
  desktop — do not close the terminal or console (W13-F8).

## Resolved items (kept for context)

**P1 [RESOLVED Sep 12 2026].** SL geometry mismatch — CLOSED. The 0.35×ATR SL is
computed from M1 ATR, but the Exness demo trade_stops_level on XAUUSDm (~100+
points) is wider than 0.35×M1_ATR; the SL guard in `send_order()` widens to the
broker minimum. The binding constraint is the broker minimum distance, not the
0.35 multiplier. The observed 1.50×atr_at_fill is correct behaviour. The audit
CSV `sl` column is the correct `risk_dist` denominator for R-multiple / BE-lock
calculations. No code change required.
