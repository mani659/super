# Grid Delayed-Entry Research Notes — CAB Standalone

**Scope:** CAB Standalone only (`cab/`, magics 9995551 / 9995553).
**Status:** Offline pass complete 26 Sep 2026; Theory1 **NOT approved
for live**. Observation only — no live-code changes.
**Date:** Sep 25 2026 (verdict appended Sep 26 2026)
**Parent constraint:** `docs/post_gate_plan.md` §3 (Explicit Non-Goals)
and `docs/next_week_plan_standalone.md` § Non-Goals remain in force
for the current measurement window.

---

## 0. Out-of-Scope Declaration (binding)

**REJECTED — Zone Recovery (ZR) / box / opposite-side hedge is out
of scope.** No ZR variant, no box-hedge variant, and no opposite-side
hedge leg may be added to the research agenda, the session handoff,
the roadmap, or any next-week plan on the basis of these notes.

"ZR/box opposite-side hedge is out of scope. Research focus is Grid
(same-direction delayed depth entry) and Inversion ADX>60
(delayed/LTF entry) only."

Rationale: the post-gate plan (Sep 13 2026) explicitly lists Zone
Recovery under non-goals after the observation gate failed on the
Continuation vector. Opposite-side hedging would introduce a new
live vector, violating the measurement-window freeze and the
one-variable-at-a-time principle. Any future ZR proposal must go
through a new plan document — it cannot ride on these notes.

---

## Theory 1 — Grid Depth Entry (same-direction delayed entry)

- **Vector:** Grid, magic 9995553 (ADX < 30 regime, VWAP fractional-ATR
  TP, geometric spacing, max 5 layers).
- **Idea under study:** delaying Grid depth-layer entries (ADDON legs)
  rather than taking them immediately — i.e. same-direction depth
  entry, entered later at a deeper level, not a new direction and
  not a hedge.
- **What would confirm it:** segment-level evidence that delayed ADDON
  entries improve Grid net P&L vs immediate ADDON entries, measured
  via Grid VWAP vs ADX-kill vs loss-cap exit mix in the harvest log.
- **What would reject it:** no measurable improvement, or delayed
  entries missing the snapbacks that pay for the grid (e.g. repeat
  of USDJPY-class ADX-kill events where depth became the loss).

## Theory 2 — Inversion ADX>60 Delayed / LTF Confirmation Entry

- **Vector:** Inversion, magic 9995551 (ADX > 60 parabolic-exhaustion
  mean reversion, H4 EMA50 trend-alignment gate).
- **Idea under study:** delaying Inversion entries until lower-timeframe
  confirmation prints — using the v2.1.2 M5 LTF snapshot telemetry
  (`snapshot_ltf_context()`: M5 ATR, ATR ratio, swing distance,
  structure label, stored in `trade_context.json`) as the confirmation
  data source. Delayed/LTF confirmation only.
- **Explicitly NOT Zone Recovery:** Theory 2 adds a confirmation
  condition to the existing same-direction Inversion entry. It does
  not open, hold, or manage any opposite-side position at any point.
  Any reading of Theory 2 as a hedge/box/ZR variant is rejected —
  see §0 above.
- **What would confirm it:** Inversion entries with LTF confirmation
  outperforming unconfirmed entries on R-multiple and WR in
  `trade_context.json` + harvest-log joins, at sufficient n.
- **What would reject it:** LTF structure shows no separation between
  winners and losers (telemetry stays diagnostic-only, as today).

---

## Offline backtest verdict (26 Sep 2026)

Harness: `cab/research/backtest_grid_delay.py` (closed H4 signals,
closed M15 evaluation, no spread model — see
`cab/research/README_delay_entry.md` for full bar rules and limits).
ZR/box: out of scope (rejected — see §0; no hedge leg was modeled).

GRID Theory1 (n=1,633 events, depth=1.0×ATR, skip ADX≥30):
- Live BASE(+addon): E[R]≈+0.027 | P(R>0) 77% | P(R≤−1) 3.5%
- Theory1 depth-only (n=786 entered): E[R]≈−0.114 | P(R>0) 61% |
  P(R≤−1) 10.7%
- Verdict: **Do not deploy Theory1 live.** Better entry price is
  outweighed by a fatter left tail (ADX-kill rate 19% on entered
  trades). Shallower depth (0.75×) narrows but does not close the gap.

INV ADX>60 (n=364 events, exits: REAPER / HARVESTER / H1-struct /
12h hold; PROTECTOR-trailing omitted, documented):
- B0 signal entry: E[R]≈+0.003
- B1 +1h entry if ADX≥55: E[R]≈+0.021 (337→355 entered; not deployed)
- B2 +1h + M15-align: E[R]≈−0.006, halves the sample (172 entered),
  misses 5/6 MFE≥1.5R big winners — **rejected**
- Verdict: no live Inv delay. B1 is neutral-harmless, B2 is harmful.

Optional future discussion only (NOT scheduled, NOT next week):
dual-magic experiment — control 9995553 plus one experiment magic
that enters only on ADDON confirm. Requires its own measurement plan
before any code. No new magics in the current window (see
next-week plan non-goals).

---

## Research Rules

1. Both theories are entry-timing refinements of existing live
   vectors (9995551, 9995553). No new magic numbers. No new vectors.
2. No backtest or live parameter change may be made on the basis of
   these notes alone — each theory needs its own measurement plan
   with pre-registered confirm/reject criteria.
3. ZR/box/opposite-side hedge language must not appear in these
   notes except in §0 (rejection). If it appears elsewhere, that
   section is void.
