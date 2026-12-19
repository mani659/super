# Smart Recovery v1.2 — DESIGN NOTES (design lab — NOT live)

**Status: design lab, not live.** Nothing in this file is implemented, and nothing
here is approved for implementation. The live bot runs **Smart Recovery v1.1 +
D1** (D1 = lone-BASE −0.75R chop gate; freeze doc:
`smart_recovery_v1_1_design_freeze.md` + `d1_chop_loss_gate_design_freeze.md`).
Do not treat v1.1/v1.1+D1 as modified by this file. Tracker:
`todo_ledger_shared_2026-11-05.md` P2.11.

## Operator framing (authoritative)

- **USP frozen:** BASE + scrape (VWAP half partial + trail) is **not** to be
  redesigned. Do not touch entry, partial, trail, or D1 for "expectancy"
  experiments.
- **Recovery is a separate lab, not an expectancy product.** Goal of recovery
  work is **maximum recovery when adverse cases arise** (damage control / repair),
  **not** lifting mean R. We do **not** kill or dilute the scrape USP to feed
  recovery.
- Recovery evolves via **week-on-week observation** of real MIXED / recovery / D1
  cases logged in `recovery_case_log.md`. Each distinct failure/success mode is
  logged; only after careful calibration may a case be **added to the recovery
  model** in a future design freeze — never rushed mid-week, never folded into
  BASE/scrape rules.

## Sequential mental model (keep short)

1. **Scrape when path allows (USP)** — BASE + VWAP half partial + trail.
2. **D1 when lone-BASE dies slow (−0.75R)** — bounded chop loss, lone BASE only.
3. **Opposite B only under current live gates** (4× M15 AGAINST, etc.) until a
   **calibrated** case log justifies a change.
4. **Future B lock / snap / residual C = candidates only**, added case-by-case
   after observation — not from MC alone.

## MC study pointer

`research/v12_mc/out/summary.md` — scrape-dominated; mean R | B ≤ 0 in sim.
**No code lock from S1–S4 this cycle.** The operator does **not** adopt the
study's "DO NOT LOCK recovery" as a ban on recovery observation or future
calibrated repairs; the operator **does** accept: do not ship S1–S4 into live code
this cycle; scrape + D1 remain the live spine. Intuition + live case log drive
recovery evolution, not a single offline MC pass.

## Non-goals

- Same-dir aggressive DCA.
- Changing BASE sizing / partial / trail for recovery theory.
- Implementing B lock, snap filter, residual C, or lot multipliers this cycle.
- Changing D1 threshold, `BASE_RISK_FRAC`, partial/trail constants.

## Candidate items (each must survive P2.11 gates: multi-leg sample ≥ 2 weeks +
formal design freeze + owner approval)

1. **Trail recovery leg** — after a recovery BASE leg banks profit, let the
   recovery exit become a trail (same `LONE_BASE_TRAIL_*` family) instead of a
   hard BE+costs take. Recovers more of strong reversal days.
2. **BASE size reduce from realized recovery profit** — only from **realized**
   (closed) recovery profit of the same book; never floating P/L; never a
   drawdown-builder.
3. **Further addons only while the hole remains** — the addon ladder stops the
   moment the book's realized+hole accounting says the adverse gap is closed.
4. **ADX kill policy by book shape** (logged 7 Nov 2026, operator/architect note):
   - **Lone BASE / same-direction addon:** keep the live ADX ≥ 35 full-basket
     flatten — the regime has left the scrape world; kill remains correct.
   - **Mixed book (BASE one way, recovery B opposite):** a blind ADX ≥ 35 full
     flatten can be **bad** — rising ADX may be exactly the move the recovery
     leg is aligned with to cover BASE; flattening both cancels the repair.
   - Frozen-rule candidates (pick ONE at design freeze):
     (a) suppress ADX full kill while mixed, rely on BE+costs /
     basket peak-retrace / equity fuse; (b) reduce or close only the
     regime-wrong leg, keep the aligned leg; (c) ADX soft-warn only (log tag,
     no forced flatten). **The hard 2% equity fuse remains in every candidate.**
   - CAB-only concept; multi_pair has no mixed grid-recovery product.
5. **Risk invariant — v1.2 adds scheduling, never risk.** Hard caps (equity fuse,
   cap-fail flatten, max legs) unchanged; addon sizing ladder unchanged in kind.

## Explicitly NOT scheduled

- **Not the Nov 8–14 measurement week** — that is a pure v1.1 repeat, no code
  changes of any kind, and the live ADX ≥ 35 kill keeps its current behaviour
  (including no mixed-book exception in code).
- No live date implied by this file's existence; value now is that the note is
  not lost before the v1.2 design work opens.
