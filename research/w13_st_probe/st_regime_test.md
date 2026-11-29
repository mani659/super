Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.


# Q4/Q5 - regime test (three definitions side by side)

**(c) INDEPENDENT recomputation NOT DONE**: the MT5 terminal is down and the
task forbids restarting processes, so no H1/M30 bar pull was possible. ADX/KER
buckets from price are therefore absent. This is the key gap.

## (a) kpi_ledger regime_xauusd (M15 MPE label, forming-bar)

| bucket | n | net $ | avg $ | WR | net ex-top3 |
|---|---|---|---|---|---|
| RANGING | 369 | -133.88 | -0.36 | 37% | -276.58 |
| TRENDING_UP | 127 | 171.80 | 1.35 | 48% | 47.35 |
| TRENDING_DOWN | 91 | 77.09 | 0.85 | 40% | -58.72 |
| EXHAUSTION | 42 | -25.44 | -0.61 | 31% | -88.46 |
| UNKNOWN | 3 | -0.41 | -0.14 | 33% | -0.41 |

## (b) ST entry-log regime (H4 Layer-0 as ST saw it)

| bucket | n | net $ | avg $ | WR | net ex-top3 |
|---|---|---|---|---|---|
| RANGING | 361 | -41.65 | -0.12 | 38% | -183.68 |
| TRENDING | 231 | 124.89 | 0.54 | 40% | -60.21 |
| EXHAUSTION | 11 | 21.89 | 1.99 | 36% | -28.46 |

## (c) independent ADX(14)/KER(20) from H1/M30 price
NOT COMPUTED - no price bars available (terminal down; no restart allowed).

## Agreement (a) x (b) for XAUUSDm entries only is meaningful; all-symbol cross-tab:

| ST log regime (b) | kpi XAU regime (a) | n |
|---|---|---|
| RANGING | RANGING | 225 |
| TRENDING | RANGING | 119 |
| RANGING | TRENDING_UP | 66 |
| TRENDING | TRENDING_UP | 57 |
| RANGING | TRENDING_DOWN | 47 |
| TRENDING | TRENDING_DOWN | 37 |
| RANGING | EXHAUSTION | 23 |
| TRENDING | EXHAUSTION | 15 |
| EXHAUSTION | RANGING | 6 |
| TRENDING | UNKNOWN | 3 |
| EXHAUSTION | TRENDING_UP | 3 |
| EXHAUSTION | EXHAUSTION | 1 |

The two definitions DISAGREE on a large share of entries (kpi is a forming-bar
M15 label; ST's is a closed H4 label) - see table. Treat (a) with caution.

## Q5 per-symbol x regime (use (b) since (c) unavailable). n<10 flagged with *

| symbol | EXHAUSTION | RANGING | TRENDING |
|---|---|---|---|
| ETHUSDm | 1/-1* | 44/2 | 41/-6 |
| AUDNZDm | 1/0* | 52/1 | 31/-4 |
| USOILm | 1/4* | 50/-13 | 19/-2 |
| EURGBPm | 2/-0* | 44/-9 | 20/-3 |
| BTCUSDm | 1/-5* | 35/6 | 25/31 |
| XAUUSDm | 3/27* | 30/-6 | 23/150 |
| USDJPYm | 1/-2* | 35/4 | 20/-1 |
| XAGUSDm | - | 30/-13 | 25/-37 |
| EURUSDm | 1/-0* | 21/-1 | 16/-6 |
| GBPUSDm | - | 20/-12 | 11/3 |
| USTECm | - | - | - |

Cell format: n/net $  (* = n<10). ST trades with no entry-log line (n=29) excluded.
