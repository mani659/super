Basis: variant A (defaults config), reproduced trades. Times UTC. extension = (entry - ST line)*dir / ATR(M30).

# Entry timing & extension

## Minutes into the M30 bar at entry, by type

| type | n | mean min | median min | share 0-5 | 5-15 | 15-30 |
|---|---|---|---|---|---|---|
| FLIP | 26 | 13.7 | 13.6 | 35% | 15% | 50% |
| CONTINUATION | 510 | 21.5 | 22.6 | 1% | 13% | 86% |
| BOTH | 11 | 14.2 | 13.1 | 9% | 55% | 36% |

## Extension at entry (ATR units) - quartiles x type

| type | quartile | ext range | n | mean R | mean $ | WR |
|---|---|---|---|---|---|---|
| FLIP | Q1 | <1.75 | 7 | -0.299 | -3.42 | 29% |
| FLIP | Q2 | 1.75..3.17 | 6 | +0.142 | +5.76 | 33% |
| FLIP | Q3 | 3.17..4.41 | 6 | +0.103 | +1.04 | 50% |
| FLIP | Q4 | >4.41 | 7 | -0.489 | -3.51 | 14% |
| CONTINUATION | Q1 | <2.42 | 129 | -0.021 | +0.82 | 39% |
| CONTINUATION | Q2 | 2.42..3.06 | 126 | -0.150 | -0.41 | 38% |
| CONTINUATION | Q3 | 3.06..3.96 | 127 | -0.097 | -0.58 | 39% |
| CONTINUATION | Q4 | >3.96 | 128 | -0.028 | -0.08 | 43% |
| BOTH | Q1 | <2.33 | 3 | +0.002 | +2.36 | 33% |
| BOTH | Q2 | 2.33..3.21 | 3 | -0.729 | -3.37 | 0% |
| BOTH | Q3 | 3.21..3.59 | 2 | -0.112 | -0.16 | 50% |
| BOTH | Q4 | >3.59 | 3 | +0.899 | +0.76 | 33% |

## Distance above the previous 3-bar extreme at entry (ATR units) - quartiles, pooled

| quartile | range | n | mean R | mean $ | WR |
|---|---|---|---|---|---|
| Q1 | <0.28 | 138 | -0.038 | -0.65 | 41% |
| Q2 | 0.28..0.59 | 136 | -0.048 | -0.50 | 41% |
| Q3 | 0.59..1.01 | 137 | -0.179 | +0.85 | 35% |
| Q4 | >1.01 | 136 | -0.036 | +0.01 | 40% |

## Outcome shape by type (reuses st_trades + M1)

| type | n | MFE_R mean | MAE_R mean | ttm med(min) | losers>=+0.5R | losers>=+1.0R | whipsaw30 | brokerSL | sl original/trailed |
|---|---|---|---|---|---|---|---|---|---|
| FLIP | 26 | 0.77 | 0.46 | 15 | 7 (39%) | 4 (22%) | 65% | 9 | 4/5 |
| CONTINUATION | 510 | 0.80 | 0.71 | 22 | 80 (26%) | 21 (7%) | 49% | 189 | 148/41 |
| BOTH | 11 | 0.94 | 0.66 | 30 | 3 (38%) | 2 (25%) | 64% | 5 | 3/2 |

## Exit reason mix by type

| type | DECAYING_TIMEOUT | DEAD|ER_CHURN | DEAD|ST_LINE_FLIPPED | DEAD|SI_COLLAPSED | brokerSL/TP/inferred |
|---|---|---|---|---|---|
| FLIP | 8 | 2 | 6 | 0 | 10 |
| CONTINUATION | 214 | 67 | 6 | 1 | 219 |
| BOTH | 4 | 1 | 0 | 0 | 6 |

## ER(8) and volume ratio at entry by type (descriptive)

| type | mean ER(8) | mean vol_ratio | mean ext | mean dist_prev3 |
|---|---|---|---|---|
| FLIP | 0.402 | 1.39 | 3.07 | 0.83 |
| CONTINUATION | 0.495 | 1.36 | 3.20 | 0.74 |
| BOTH | 0.419 | 1.28 | 3.28 | 1.53 |
