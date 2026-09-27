# CAB Multi-Pair — Week Summary: 20–25 Sep 2026

**Account:** 260714012 | Magic: 999555  
**Phase:** LTF structure research logging (Phase 2)

## Results (MT5 ground truth)

| Window | Closes | Net P&L |
|--------|--------|---------|
| Seg 1 (13–19 Sep) | 45 | ≈ −$324 |
| Seg 2 (20–25 Sep) | 51 | ≈ +$22 |
| Full post-gate (13–25) | 96 | ≈ −$302 |

Ledger (post-gate n=96): sumUSD ≈ −$234; sumR ≈ +0.09; win% ≈ 47%

## Exit mix (post-gate)
- BROKER_SL n=25 ≈ −$1,211 (primary drag)
- OPP_H4_SIGNAL n=15 ≈ −$360
- BROKER_TP n=25 ≈ +$615
- H1_STRUCT_BREACH n=29 ≈ +$729

## BE_Hit split
- BE_Hit True n=41 ≈ +$1,405
- BE_Hit False n=55 ≈ −$1,639

## LTF flags (research only)
- LiqSweptPrior = 0 on all rows → still uninformative
- FvgWithSignal=1 worse than Fvg=0 on this sample → no live filter
- DistNextPoolAtr: no clear edge bin → no live filter
- Phase 3 sample size (~96) near/at ≥80 threshold; **no flag promotion**

## What did NOT change
- No entry filters from LTF flags
- No ZR, no signal flip, no ATR-breakout live
- No copying standalone Grid

## Interpretation
- Seg 2 stopped bleeding (~flat); full window still slightly red
- Management split (BE vs full stop) dominates; LTF flags not tradeable yet
