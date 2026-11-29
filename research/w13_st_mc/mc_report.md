# Monte Carlo - fade SuperTrend (READ-ONLY)

Basis: times UTC. Window Aug 17 - Oct 16 2026. M1 first-touch replay, cap 5 days.
R = ST original stop distance |entry-risk_sl|. Entry: V1 = ST entry px/time; V2 = ST close px/time after a losing ST trade. Direction = opposite ST.
Cost model: demo commission/swap = $0; a live 'spread' column subtracts one full spread/R per trade.
Bootstrap = weekly-block (ISO week of entry), 5000 resamples. Null = circular time-shift of entry times within each symbol, 400 draws.

Variant sizes: V1 n=628, V2 n=381.

Reference: ST as-run net = +89.16 USD, mean R = -0.0750 (n=628).

## Point estimates, bootstrap CI, time-shift null

| variant | T | S | n | meanR | win%% | sumR | sum$ | sum$ (live cost) | boot 95%% CI R | null medR | null 95%% band | one-sided p |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| V1 | 0.5 | 1.0 | 628 | +0.0431 | 69.6 | +27.1 | -61.02 | -221.74 | [-0.038, +0.140] | - | - | - |
| V1 | 1.0 | 1.0 | 628 | +0.0081 | 50.5 | +5.1 | -147.17 | -307.89 | [-0.116, +0.140] | -0.038 | [-0.134, +0.048] | 0.155 |
| V1 | 1.5 | 1.0 | 628 | +0.0009 | 40.1 | +0.6 | -224.00 | -384.72 | [-0.159, +0.186] | - | - | - |
| V1 | 2.0 | 1.0 | 628 | +0.0402 | 34.9 | +25.2 | -192.84 | -353.56 | [-0.155, +0.272] | -0.049 | [-0.193, +0.061] | 0.075 |
| V1 | 3.4 | 1.0 | 628 | +0.0284 | 23.9 | +17.8 | +189.83 | +29.11 | [-0.212, +0.325] | -0.073 | [-0.250, +0.097] | 0.120 |
| V1 | 1.0 | 1.5 | 628 | +0.0591 | 62.4 | +37.1 | +71.81 | -88.91 | [-0.119, +0.259] | - | - | - |
| V1 | 1.0 | 2.0 | 628 | +0.0729 | 69.1 | +45.8 | +174.68 | +13.97 | [-0.132, +0.304] | - | - | - |
| V2 | 0.5 | 1.0 | 381 | -0.0328 | 64.6 | -12.5 | +12.94 | -81.46 | [-0.136, +0.056] | - | - | - |
| V2 | 1.0 | 1.0 | 381 | -0.0907 | 45.7 | -34.6 | -114.14 | -208.54 | [-0.268, +0.071] | -0.024 | [-0.134, +0.087] | 0.865 |
| V2 | 1.5 | 1.0 | 381 | -0.0524 | 38.3 | -20.0 | -15.50 | -109.89 | [-0.216, +0.105] | - | - | - |
| V2 | 2.0 | 1.0 | 381 | -0.0344 | 32.8 | -13.1 | -94.87 | -189.27 | [-0.225, +0.146] | -0.031 | [-0.197, +0.110] | 0.510 |
| V2 | 3.4 | 1.0 | 381 | -0.0645 | 22.3 | -24.6 | -112.89 | -207.28 | [-0.287, +0.138] | -0.052 | [-0.243, +0.155] | 0.540 |
| V2 | 1.0 | 1.5 | 381 | -0.0999 | 56.2 | -38.1 | +5.23 | -89.17 | [-0.269, +0.069] | - | - | - |
| V2 | 1.0 | 2.0 | 381 | +0.0195 | 67.5 | +7.4 | +166.91 | +72.51 | [-0.247, +0.289] | - | - | - |

Cols: sum$ = sum(fade_R * per-trade $risk) using each ST trade's implied $/R. live-cost sum$ subtracts one spread/R. one-sided p = P(null meanR >= observed) (signal-shuffle; small p => the ST timing adds information).

## Equity-path Monte Carlo (weekly-block resample), primary config T=1,S=1

| variant | median total $ | 5%% total $ | 95%% total $ | median maxDD $ | 5%% maxDD $ |
|---|---|---|---|---|---|
| V1 | -264.68 | -1183.69 | +473.72 | -407.68 | -1224.79 |
| V2 | -199.29 | -624.42 | +156.44 | -301.31 | -664.30 |

## Drill-down: regime split and tail dependence

Mean fade R by era (entry date):

| variant | config | pre_Sep23 | Sep23_Oct3 | Oct4plus |
|---|---|---|---|---|
| V1 | T=1.0 S=1.0 | -0.059 (n=438) | +0.229 (n=83) | +0.113 (n=107) |
| V1 | T=3.4 S=1.0 | -0.126 (n=438) | +0.431 (n=83) | +0.348 (n=107) |
| V2 | T=1.0 S=1.0 | -0.181 (n=254) | +0.283 (n=53) | -0.048 (n=74) |
| V2 | T=3.4 S=1.0 | -0.169 (n=254) | +0.162 (n=53) | +0.130 (n=74) |

Both fades are **negative in the early sample and positive only in the recent regime** - the exact mirror
of ST itself (positive early, negative recent). I.e. the edge is regime-dependent, not a stable signal edge.

Tail dependence - V1 T=3.4 S=1.0 (the only clearly positive-$ config, no cost):
n=628, sumR=+17.8, but **ex-top-5-trades sumR = +0.8**. The entire positive sum is 5 target hits.

## Verdict

- **No statistically significant edge** for either variant: min one-sided time-shift p = 0.075 (V1 2:1);
  V2 p = 0.51-0.87 (no edge / worse than random timing).
- **V2 (fade-after-stop) is rejected**: the 94.8% whipsaw to the ST *entry* does not become a tradable
  fixed-R bracket from the *stop* price - mean R is <= 0 for 6 of 7 configs.
- **V1 (invert-at-signal) is regime-fitting**: positive (and $-positive) only when ST was losing
  (Sep23+), negative over the full sample and in the early regime. The only positive-$ cell is 5 tail trades.
- Adding a live spread makes almost every cell worse; the median bootstrapped equity path is negative
  (V1 -264.68, V2 -199.29 USD) at the neutral 1:1 config.
