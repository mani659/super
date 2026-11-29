Basis: times UTC. Independent indicators from H1 CLOSED bars per OWN symbol (MT5 read-only).
ST = 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026. ADX=Wilder(14), ER=Kaufman(20).

# Step 5 - independent regime (Wilder ADX(14) on H1 at entry)

## P&L by ADX bucket

| bucket | n | net $ | avg $ | WR | net ex-top3 | net ex-XAUUSDm |
|---|---|---|---|---|---|---|
| <20 | 264 | -11.16 | -0.04 | 37% | -153.19 | -35.26 |
| 20-25 | 112 | -83.80 | -0.75 | 39% | -123.33 | -44.98 |
| 25-35 | 159 | +285.69 | +1.80 | 40% | +90.14 | +80.02 |
| >35 | 97 | -101.57 | -1.05 | 43% | -151.22 | -82.10 |
| NA | 0 |

## P&L by Kaufman ER bucket (secondary)

| bucket | n | net $ | avg $ | WR | net ex-top3 | net ex-XAUUSDm |
|---|---|---|---|---|---|---|
| <0.2 | 293 | +224.21 | +0.77 | 41% | -7.59 | +143.44 |
| 0.2-0.35 | 171 | -89.72 | -0.52 | 40% | -163.69 | -125.27 |
| 0.35-0.5 | 119 | -62.05 | -0.52 | 33% | -130.59 | -88.64 |
| >0.5 | 49 | +16.72 | +0.34 | 43% | -31.34 | -11.85 |

## Reference: your prior H4-layer0 label bucketing (from w13_st_probe) vs independent ADX

| ST log regime | ADX<20 | ADX20-25 | ADX25-35 | ADX>35 |
|---|---|---|---|---|
| RANGING | 184/+140 | 64/-50 | 80/-33 | 33/-98 |
| TRENDING | 59/-123 | 42/-26 | 69/+287 | 61/-12 |
| EXHAUSTION | 2/-6 | 2/+0 | 5/+30 | 2/-3 |
| NA | 19/-22 | 4/-7 | 5/+2 | 1/+11 |

Note: 'ex-top3' drops the 3 largest net-$ trades WITHIN the bucket.

# Step 6 - weekly trending share (H1 ADX>25, independent) vs weekly ST net $

## Weekly H1 ADX>25 share per symbol

| wk | AUDNZDm | BTCUSDm | ETHUSDm | EURGBPm | EURUSDm | GBPUSDm | USDJPYm | USOILm | USTECm | XAGUSDm | XAUUSDm |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 34 | 68% | 75% | 68% | 28% | 75% | 72% | 47% | 56% | 56% | 75% | 77% |
| 35 | 57% | 35% | 23% | 23% | 21% | 29% | 12% | 55% | 6% | 5% | 34% |
| 36 | 37% | 41% | 60% | 33% | 57% | 32% | 60% | 63% | 43% | 92% | 100% |
| 37 | 75% | 44% | 15% | 25% | 55% | 31% | 79% | 40% | 22% | 42% | 48% |
| 38 | 8% | 65% | 67% | 70% | 62% | 93% | 42% | 57% | 36% | 30% | 56% |
| 39 | 24% | 49% | 49% | 13% | 65% | 66% | 24% | 62% | 90% | 54% | 26% |
| 40 | 20% | 17% | 9% | 92% | 35% | 28% | 44% | 36% | 5% | 31% | 30% |
| 41 | 32% | 44% | 48% | 36% | 60% | 48% | 12% | 11% | 57% | 44% | 23% |
| 42 | 46% | 29% | 44% | 42% | 57% | 46% | 30% | 48% | 60% | 75% | 57% |

## Spearman rho: weekly net $ vs weekly ADX>25 share

| scope | n weeks | rho |
|---|---|---|
| AUDNZDm | 9 | +0.12 |
| BTCUSDm | 9 | +0.74 |
| ETHUSDm | 9 | +0.37 |
| EURGBPm | 9 | +0.72 |
| EURUSDm | 9 | +0.61 |
| GBPUSDm | 9 | +0.47 |
| USDJPYm | 9 | -0.71 |
| USOILm | 9 | -0.43 |
| USTECm | 9 | +0.22 |
| XAGUSDm | 9 | -0.09 |
| XAUUSDm | 9 | +0.37 |
| **pooled** | 99 | +0.16 |

Plainly: n=9 weekly points per symbol (pooled ~99 symbol-weeks) is THIN. Correlation at weekly
resolution over one 2-month window cannot establish a regime edge; treat rho as weak/indicative only.
