Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.


# Q1/Q2/Q6/Q7 - exit reasons, DEAD timing, direction, session

## Q1 reason x era=pre_Sep23

| key | n | net $ | avg $ | WR | med hold h |
|---|---|---|---|---|---|
| DECAYING_TIMEOUT | 220 | 410.75 | 1.87 | 56% | 1.14 |
| broker SL [INFERRED] | 156 | -544.87 | -3.49 | 13% | 0.63 |
| DEAD|ER_CHURN | 21 | 60.33 | 2.87 | 57% | 1.76 |
| broker TP [INFERRED] | 17 | 346.21 | 20.37 | 100% | 1.08 |
| unmatched [INFERRED other] | 13 | -22.65 | -1.74 | 69% | 1.12 |
| DEAD|ST_LINE_FLIPPED | 12 | -19.71 | -1.64 | 8% | 0.16 |
| DEAD|SI_COLLAPSED | 3 | -3.01 | -1.00 | 33% | 0.15 |

## Q1 reason x era=Sep23_Oct3

| key | n | net $ | avg $ | WR | med hold h |
|---|---|---|---|---|---|
| DECAYING_TIMEOUT | 38 | 75.06 | 1.98 | 58% | 1.15 |
| broker SL [INFERRED] | 33 | -89.83 | -2.72 | 6% | 0.78 |
| DEAD|ER_CHURN | 9 | 15.17 | 1.69 | 67% | 1.78 |
| unmatched [INFERRED other] | 1 | -3.82 | -3.82 | 0% | 1.00 |
| DEAD|SI_COLLAPSED | 1 | -0.37 | -0.37 | 0% | 1.04 |
| DEAD|ST_LINE_FLIPPED | 1 | -0.79 | -0.79 | 0% | 0.10 |

## Q1 reason x era=Oct4plus

| key | n | net $ | avg $ | WR | med hold h |
|---|---|---|---|---|---|
| DEAD|ER_CHURN | 47 | 87.68 | 1.87 | 51% | 1.66 |
| broker SL [INFERRED] | 47 | -217.78 | -4.63 | 11% | 0.84 |
| DEAD|ST_LINE_FLIPPED | 5 | -0.48 | -0.10 | 20% | 0.34 |
| broker TP [INFERRED] | 3 | 20.88 | 6.96 | 100% | 3.13 |
| unmatched [INFERRED other] | 3 | -22.70 | -7.57 | 0% | 0.86 |
| DEAD|SI_COLLAPSED | 2 | -0.91 | -0.45 | 0% | 1.41 |

## Q1 reason x era=ALL

| key | n | net $ | avg $ | WR | med hold h |
|---|---|---|---|---|---|
| DECAYING_TIMEOUT | 258 | 485.81 | 1.88 | 57% | 1.14 |
| broker SL [INFERRED] | 236 | -852.48 | -3.61 | 11% | 0.73 |
| DEAD|ER_CHURN | 77 | 163.18 | 2.12 | 55% | 1.72 |
| broker TP [INFERRED] | 20 | 367.09 | 18.35 | 100% | 1.15 |
| DEAD|ST_LINE_FLIPPED | 18 | -20.98 | -1.17 | 11% | 0.16 |
| unmatched [INFERRED other] | 17 | -49.17 | -2.89 | 53% | 1.02 |
| DEAD|SI_COLLAPSED | 6 | -4.29 | -0.71 | 17% | 0.81 |

## Q1 reason x ALL (all symbols combined) per-symbol total

| key | n | net $ | avg $ | WR | med hold h |
|---|---|---|---|---|---|
| ETHUSDm | 86 | -5.66 | -0.07 | 34% | 1.12 |
| AUDNZDm | 84 | -2.53 | -0.03 | 36% | 1.17 |
| USOILm | 70 | -10.55 | -0.15 | 49% | 1.10 |
| EURGBPm | 66 | -12.17 | -0.18 | 23% | 1.01 |
| BTCUSDm | 61 | 31.00 | 0.51 | 48% | 1.08 |
| XAUUSDm | 56 | 171.48 | 3.06 | 50% | 1.19 |
| USDJPYm | 56 | 0.76 | 0.01 | 43% | 1.21 |
| XAGUSDm | 55 | -50.30 | -0.91 | 45% | 1.11 |
| EURUSDm | 38 | -7.34 | -0.19 | 32% | 1.04 |
| GBPUSDm | 31 | -9.56 | -0.31 | 29% | 1.18 |
| USTECm | 29 | -15.97 | -0.55 | 41% | 1.01 |

## Q1 DEAD sub-type

| key | n | net $ | avg $ | WR | med hold h |
|---|---|---|---|---|---|
| DEAD|ER_CHURN | 77 | 163.18 | 2.12 | 55% | 1.72 |
| DEAD|ST_LINE_FLIPPED | 18 | -20.98 | -1.17 | 11% | 0.16 |
| DEAD|SI_COLLAPSED | 6 | -4.29 | -0.71 | 17% | 0.81 |

## Q2 DEAD exits - bars after entry

- DEAD exits with a Bars reading: 101
- bars-after-entry distribution: [(0, 15), (1, 3), (2, 4), (3, 58), (4, 12), (5, 1), (6, 1), (9, 4), (10, 1), (11, 1), (12, 1)]
- closed within 1 M30 bar of entry (Bars<=1): 18 (18%)
- overall trades with hold_h < 1h: 189 of 632

## Q6 direction (executed) by era

| era | BUY n | BUY net | SELL n | SELL net |
|---|---|---|---|---|
| pre_Sep23 | 422 | 261.05 | 20 | -34.00 |
| Sep23_Oct3 | 80 | -2.06 | 3 | -2.52 |
| Oct4plus | 101 | -134.54 | 6 | 1.23 |

SELL *signals generated vs executed*: NOT AVAILABLE - the ST logs contain no
signal/flip/cur_trend lines (grep of all ST logs: 0 matches). The dead
sell-side branch (cur_trend == -1) therefore cannot be evidenced from logs.

## Q7 session (get_session tag from ENTRY line) and UTC hour

| session | n | net | avg | WR |
|---|---|---|---|---|
| ASIAN | 230 | 68.27 | 0.30 | 38% |
| NY_OVERLAP | 210 | 58.43 | 0.28 | 44% |
| LONDON | 134 | -56.30 | -0.42 | 31% |
| OTHER | 18 | 13.07 | 0.73 | 44% |
| NY_CLOSE | 11 | 21.66 | 1.97 | 45% |

| UTC hour | n | net | avg | WR |
|---|---|---|---|---|
| 00 | 43 | 8.28 | 0.19 | 53% |
| 01 | 51 | -61.00 | -1.20 | 33% |
| 02 | 22 | 22.02 | 1.00 | 36% |
| 03 | 14 | -12.30 | -0.88 | 43% |
| 04 | 9 | -17.35 | -1.93 | 22% |
| 05 | 32 | 42.15 | 1.32 | 44% |
| 06 | 48 | 78.26 | 1.63 | 33% |
| 07 | 52 | 13.99 | 0.27 | 38% |
| 08 | 53 | 6.40 | 0.12 | 36% |
| 09 | 10 | -9.48 | -0.95 | 30% |
| 10 | 9 | -7.88 | -0.88 | 22% |
| 11 | 26 | -48.50 | -1.87 | 12% |
| 12 | 68 | 79.38 | 1.17 | 43% |
| 13 | 86 | 15.57 | 0.18 | 38% |
| 14 | 47 | -27.52 | -0.59 | 47% |
| 15 | 26 | -24.83 | -0.96 | 54% |
| 16 | 9 | 5.54 | 0.62 | 44% |
| 17 | 2 | 0.48 | 0.24 | 50% |
| 18 | 8 | 33.04 | 4.13 | 62% |
| 20 | 4 | 4.26 | 1.06 | 50% |
| 21 | 5 | -3.26 | -0.65 | 20% |
| 22 | 3 | -6.79 | -2.26 | 33% |
| 23 | 5 | -1.30 | -0.26 | 40% |
