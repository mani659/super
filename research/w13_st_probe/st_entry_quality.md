Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.


# Q3 - entry-quality separation (winners vs losers)

Descriptive only. NO gate is claimed.

Overall: n=632 WR=39% avg $0.14

## Winners vs losers (mean / median)

| field | winners mean | losers mean | winners med | losers med | n win/loss |
|---|---|---|---|---|---|
| entry_conviction | 59.410 | 59.040 | 60.500 | 59.300 | 235/368 |
| entry_vol_ratio | 1.306 | 1.328 | 1.220 | 1.220 | 235/368 |
| entry_cluster_consensus | 0.767 | 0.788 | 0.778 | 0.889 | 109/180 |
| eq_cluster_spread | 1.531 | 1.819 | 0.021 | 0.017 | 109/180 |
| eq_er_at_entry | 0.473 | 0.463 | 0.454 | 0.480 | 109/180 |

## Quartile WR / avg $ (top-vs-bottom bootstrap)

### entry_conviction (n=603)

| quartile | range | n | WR | avg $ |
|---|---|---|---|---|
| Q1 | 16.400-47.000 | 150 | 37% | -0.47 |
| Q2 | 47.100-59.600 | 150 | 39% | 0.60 |
| Q3 | 59.600-69.400 | 150 | 39% | 0.64 |
| Q4 | 69.400-105.800 | 153 | 41% | -0.06 |

- top(Q4) minus bottom(Q1) avg $ = **0.41**, bootstrap 95% CI [-1.87, 1.95] (2000 resamples)

### entry_vol_ratio (n=603)

| quartile | range | n | WR | avg $ |
|---|---|---|---|---|
| Q1 | 1.200-1.210 | 150 | 29% | -1.39 |
| Q2 | 1.210-1.220 | 150 | 33% | 0.85 |
| Q3 | 1.220-1.270 | 150 | 53% | 1.42 |
| Q4 | 1.270-7.620 | 153 | 40% | -0.18 |

- top(Q4) minus bottom(Q1) avg $ = **1.21**, bootstrap 95% CI [-1.76, 1.72] (2000 resamples)

### entry_cluster_consensus (n=289)

| quartile | range | n | WR | avg $ |
|---|---|---|---|---|
| Q1 | 0.111-0.667 | 72 | 40% | 0.39 |
| Q2 | 0.667-0.889 | 72 | 39% | -0.21 |
| Q3 | 0.889-1.000 | 72 | 14% | -2.47 |
| Q4 | 1.000-1.000 | 73 | 58% | 1.85 |

- top(Q4) minus bottom(Q1) avg $ = **1.46**, bootstrap 95% CI [-2.23, 2.09] (2000 resamples)

### eq_cluster_spread (n=289)

| quartile | range | n | WR | avg $ |
|---|---|---|---|---|
| Q1 | 0.000-0.000 | 72 | 25% | -0.32 |
| Q2 | 0.000-0.018 | 72 | 47% | 0.44 |
| Q3 | 0.018-0.488 | 72 | 43% | 0.24 |
| Q4 | 0.489-29.032 | 73 | 36% | -0.76 |

- top(Q4) minus bottom(Q1) avg $ = **-0.44**, bootstrap 95% CI [-1.92, 1.90] (2000 resamples)

### eq_er_at_entry (n=289)

| quartile | range | n | WR | avg $ |
|---|---|---|---|---|
| Q1 | 0.000-0.261 | 72 | 33% | -0.50 |
| Q2 | 0.261-0.465 | 72 | 46% | 1.04 |
| Q3 | 0.466-0.655 | 72 | 38% | -0.28 |
| Q4 | 0.657-1.000 | 73 | 34% | -0.66 |

- top(Q4) minus bottom(Q1) avg $ = **-0.16**, bootstrap 95% CI [-2.32, 2.38] (2000 resamples)

Caveat: eq_* fields exist only from Sep 14 (n=289).
