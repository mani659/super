Basis: readable stream — variant A, reproduced trades only. Type = branch(es) of generate_signal that fired.
CONTINUATION is BUY-only (the cur_trend==-1 sell branch is unreachable); FLIP includes both BUY and SELL.

# Step 4 - FLIP vs CONTINUATION

Type x era

| group | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |
|---|---|---|---|---|---|---|
| ('FLIP', 'pre_Sep23') | 15 | -0.066 | +1.40 | 33% | +21.03 | -38.12 |
| ('FLIP', 'Sep23_Oct3') | 2 | -0.871 | -0.86 | 0% | -1.73 | +0.00 |
| ('FLIP', 'Oct4plus') | 9 | -0.146 | -3.00 | 33% | -27.01 | -33.09 |
| ('CONTINUATION', 'pre_Sep23') | 354 | -0.029 | +0.11 | 42% | +39.72 | -131.43 |
| ('CONTINUATION', 'Sep23_Oct3') | 69 | -0.197 | +0.17 | 41% | +11.51 | -49.83 |
| ('CONTINUATION', 'Oct4plus') | 87 | -0.158 | -0.94 | 30% | -81.61 | -131.62 |
| ('BOTH', 'pre_Sep23') | 8 | +0.258 | +1.89 | 38% | +15.13 | -10.46 |
| ('BOTH', 'Sep23_Oct3') | 3 | -0.590 | -5.40 | 0% | -16.21 | +0.00 |
| ('BOTH', 'Oct4plus') | 0 | - | - | - | - | - |

### Type x symbol (n<10 flagged *)

| type | symbol | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |
|---|---|---|---|---|---|---|---|
| FLIP | AUDNZDm* | 3 | -0.276 | -0.16 | 33% | -0.47 | +0.00 |
| FLIP | BTCUSDm* | 4 | -0.628 | -4.36 | 25% | -17.44 | -7.37 |
| FLIP | ETHUSDm* | 1 | +0.942 | +2.71 | 100% | +2.71 | +0.00 |
| FLIP | EURGBPm* | 2 | -0.680 | -0.30 | 0% | -0.61 | +0.00 |
| FLIP | EURUSDm* | 3 | +0.322 | +0.68 | 33% | +2.05 | +0.00 |
| FLIP | USDJPYm* | 2 | -0.803 | -1.25 | 0% | -2.51 | +0.00 |
| FLIP | USOILm* | 1 | -0.309 | -1.57 | 0% | -1.57 | +0.00 |
| FLIP | USTECm* | 1 | -0.442 | -1.96 | 0% | -1.96 | +0.00 |
| FLIP | XAGUSDm* | 5 | -0.224 | -6.93 | 20% | -34.65 | -31.00 |
| FLIP | XAUUSDm* | 4 | +0.558 | +11.68 | 75% | +46.74 | -12.41 |
| CONTINUATION | AUDNZDm | 66 | -0.165 | -0.10 | 33% | -6.64 | -10.32 |
| CONTINUATION | BTCUSDm | 53 | +0.172 | +0.91 | 49% | +48.20 | -4.21 |
| CONTINUATION | ETHUSDm | 79 | -0.070 | -0.04 | 34% | -3.41 | -25.11 |
| CONTINUATION | EURGBPm | 55 | -0.390 | -0.16 | 27% | -8.60 | -11.88 |
| CONTINUATION | EURUSDm | 31 | -0.204 | -0.23 | 32% | -7.28 | -12.82 |
| CONTINUATION | GBPUSDm | 29 | -0.227 | -0.24 | 31% | -7.10 | -14.15 |
| CONTINUATION | USDJPYm | 45 | +0.071 | +0.05 | 44% | +2.34 | -5.62 |
| CONTINUATION | USOILm | 55 | +0.033 | +0.05 | 55% | +2.81 | -44.56 |
| CONTINUATION | USTECm | 15 | -0.176 | -0.62 | 47% | -9.37 | -18.18 |
| CONTINUATION | XAGUSDm | 42 | -0.138 | -3.97 | 40% | -166.55 | -309.25 |
| CONTINUATION | XAUUSDm | 40 | +0.189 | +3.13 | 50% | +125.22 | +3.40 |
| BOTH | AUDNZDm* | 2 | +0.905 | +0.68 | 50% | +1.36 | +0.00 |
| BOTH | EURGBPm* | 1 | -0.024 | -0.03 | 0% | -0.03 | +0.00 |
| BOTH | EURUSDm* | 1 | -1.000 | -1.10 | 0% | -1.10 | +0.00 |
| BOTH | USDJPYm* | 2 | +0.344 | +0.32 | 50% | +0.63 | +0.00 |
| BOTH | USOILm* | 3 | -0.516 | -3.61 | 0% | -10.84 | +0.00 |
| BOTH | XAGUSDm* | 1 | +0.951 | +22.35 | 100% | +22.35 | +0.00 |
| BOTH | XAUUSDm* | 1 | -0.584 | -13.45 | 0% | -13.45 | +0.00 |

### Type x session

| type | session | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |
|---|---|---|---|---|---|---|---|
| FLIP | ASIAN* | 9 | -0.247 | +0.40 | 33% | +3.60 | -5.50 |
| FLIP | NY_OVERLAP | 15 | -0.126 | -1.83 | 27% | -27.51 | -69.23 |
| FLIP | OTHER* | 1 | +0.513 | +18.16 | 100% | +18.16 | +0.00 |
| CONTINUATION | ASIAN | 185 | -0.052 | +0.40 | 39% | +74.11 | -72.09 |
| CONTINUATION | LONDON | 124 | -0.252 | -0.44 | 32% | -54.74 | -128.43 |
| CONTINUATION | NY_OVERLAP | 160 | +0.064 | -0.41 | 45% | -66.05 | -182.52 |
| CONTINUATION | NY_CLOSE | 11 | -0.107 | +1.97 | 45% | +21.66 | -6.39 |
| CONTINUATION | OTHER | 15 | -0.198 | +0.27 | 47% | +4.01 | -10.38 |
| BOTH | ASIAN* | 4 | +0.340 | -0.15 | 25% | -0.61 | -1.82 |
| BOTH | LONDON* | 2 | -0.105 | -0.84 | 0% | -1.69 | +0.00 |
| BOTH | NY_OVERLAP* | 4 | +0.036 | +2.15 | 50% | +8.58 | -13.45 |
| BOTH | OTHER* | 1 | -1.001 | -7.36 | 0% | -7.36 | +0.00 |

### Type x minutes-in-bar

| type | bucket | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |
|---|---|---|---|---|---|---|---|
| FLIP | 0-5 | 9 | -0.024 | -1.30 | 44% | -11.71 | -36.19 |
| FLIP | 5-15 | 4 | -0.369 | -1.04 | 0% | -4.18 | -1.96 |
| FLIP | 15-30 | 13 | -0.181 | +0.63 | 31% | +8.18 | -36.16 |
| CONTINUATION | 0-5 | 6 | +0.089 | +0.23 | 67% | +1.36 | -2.29 |
| CONTINUATION | 5-15 | 65 | +0.335 | +2.73 | 57% | +177.35 | +60.88 |
| CONTINUATION | 15-30 | 439 | -0.136 | -0.48 | 37% | -209.09 | -355.29 |
| BOTH | 0-5 | 1 | -0.024 | -0.03 | 0% | -0.03 | +0.00 |
| BOTH | 5-15 | 6 | +0.136 | +0.18 | 33% | +1.08 | -22.63 |
| BOTH | 15-30 | 4 | -0.125 | -0.53 | 25% | -2.13 | -1.66 |

### Type x trend-age (bars since cur_trend last flipped)

| type | bucket | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |
|---|---|---|---|---|---|---|---|
| FLIP | 0-1 | 26 | -0.156 | -0.30 | 31% | -7.71 | -66.86 |
| CONTINUATION | 0-1 | 40 | -0.086 | +0.08 | 48% | +3.34 | -33.82 |
| CONTINUATION | 2-4 | 46 | +0.238 | +1.28 | 48% | +58.91 | -18.07 |
| CONTINUATION | 5-9 | 55 | -0.089 | -0.04 | 35% | -2.10 | -79.40 |
| CONTINUATION | 10+ | 369 | -0.109 | -0.25 | 39% | -90.53 | -261.68 |
| BOTH | 0-1 | 11 | +0.027 | -0.10 | 27% | -1.08 | -26.67 |

## FLIP vs CONTINUATION difference (weekly-block bootstrap, 2000 resamples)

- n_FLIP=26, n_CONTINUATION=510 (both exclude BOTH).
- mean R: FLIP -0.156 vs CONTINUATION -0.074 -> diff -0.082, 95% CI [-0.195, +0.075]
- mean $: FLIP -0.30 vs CONTINUATION -0.06 -> diff -0.24, 95% CI [-2.75, +5.28]
- Mann-Whitney U=6607.0 z=-0.03 p=0.976 (secondary).

Plainly: trades are clustered (multiple entries per symbol/day) and FLIP n is small (26); the CI is wide. Do not
cherry-pick a split - every table computed is listed above.
