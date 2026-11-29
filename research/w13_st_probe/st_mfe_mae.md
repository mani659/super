Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.


# Q8 - MFE/MAE per trade (from logs/trade_excursions.csv, points)

Trades with excursion data: 372 of 632 (trade_excursions.csv joins by ticket).

Inferred point size per symbol [INFERRED from |entry-close|/MAE_points on ~-1R losers]:

| symbol | point_size | n |
|---|---|---|
| AUDNZDm | 0.000008 | 1 |
| EURGBPm | 0.000010 | 1 |
| GBPUSDm | 0.000008 | 2 |
| USOILm | 0.000943 | 1 |

MFE_R/MAE_R computed for 141 trades (approximate [INFERRED]).

## Split
- winners n=70: MFE_R mean 0.98 med 0.90 | MAE_R mean 0.40 med 0.37 | gave-back mean 0.45
- losers n=71: MFE_R mean 0.34 med 0.26 | MAE_R mean 0.56 med 0.55 | gave-back mean 0.65

- losers that were ever >= +0.5R (MFE_R): 21 of 71 (30%)
- losers that were ever >= +1.0R: 2 of 71 (3%)
