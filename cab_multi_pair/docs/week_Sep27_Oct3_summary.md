# CAB Multi-Pair — Week Summary: 27 Sep – 3 Oct 2026

**Account:** 260714012 | Magic: 999555  
**Phase:** LTF structure research logging (no live filters)

## Results (MT5 ground truth)

| Window | Closes | Net P&L |
|--------|--------|---------|
| Seg 1 (13–19 Sep) | 45 | ≈ −$324 |
| Seg 2 (20–26 Sep) | 51 | ≈ +$22 |
| This week (27 Sep–3 Oct) | 57 | ≈ −$371 |
| Full post-gate (13 Sep–3 Oct) | 153 | ≈ −$673 |

Ledger this week: n=57, sumUSD ≈ −$372, sumR ≈ −3.7, WR ≈ 53%

## Exit mix (this week)
- BROKER_SL n=16 ≈ −$845 (primary drag)
- OPP_H4_SIGNAL n=4 ≈ −$99
- BROKER_TP n=19 ≈ +$265
- H1_STRUCT_BREACH n=16 ≈ +$317

## BE_Hit split (this week)
- BE_Hit True n=29 ≈ +$650
- BE_Hit False n=28 ≈ −$1,022

## LTF flags (research only)
- LiqSweptPrior = 0 on all rows → still uninformative / broken telemetry
- FvgWithSignal: no useful separation this week → no live filter
- DistNextPoolAtr: no promotion
- Post-gate sample large (n≈153); **no flag promotion**

## Symbols (this week, rough)
- Drag: GBPUSDm, EURGBPm, XAUUSDm
- Better: EURUSDm; crypto mixed small green

## Interpretation
- Seg 2 flat did not persist; book red again
- Management split (reach BE vs full SL) still dominates
- LTF flags still not tradeable
- No entry-logic changes during the week

## What did NOT change
- No live LTF filters, no ZR, no flip, no ATR-breakout live, no standalone Grid copy

## Decision
- Next week: **continue current code** — LTF log-only, zero entry-logic changes
