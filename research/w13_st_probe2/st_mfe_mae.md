Basis: times UTC. MT5 terminal 474167713 live; M1 pulled read-only. Math basis: true point/tick from symbol_info.
ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026. risk price = |entry - risk_sl (original SL)|.

# Step 1 - M1 coverage (entry-minute .. close+60min), per symbol

| symbol | trades | with M1 bars | coverage |
|---|---|---|---|
| AUDNZDm | 84 | 84 | 100.0% |
| BTCUSDm | 61 | 61 | 100.0% |
| ETHUSDm | 86 | 86 | 100.0% |
| EURGBPm | 66 | 66 | 100.0% |
| EURUSDm | 38 | 38 | 100.0% |
| GBPUSDm | 31 | 31 | 100.0% |
| USDJPYm | 56 | 56 | 100.0% |
| USOILm | 70 | 70 | 100.0% |
| USTECm | 29 | 29 | 100.0% |
| XAGUSDm | 55 | 55 | 100.0% |
| XAUUSDm | 56 | 56 | 100.0% |
| **ALL** | 632 | 632 | 100.0% |

No trades lacked M1 bars.

NOTE: terminal M1 history begins ~2026-08-16 22:01 UTC, which covers all ST trades (earliest open Aug 17).

# Step 2 - MFE_R / MAE_R (M1 intra-trade, true point size)

Computed for 632 of 632 trades. Winners=247 losers=385 (final R>0 / <=0).

| group | n | MFE_R mean | MFE_R med | MAE_R mean | MAE_R med | time-to-MFE med (min) | final R mean |
|---|---|---|---|---|---|---|---|
| winners | 247 | 1.50 | 1.19 | 0.44 | 0.37 | 56 | 0.83 |
| losers | 385 | 0.43 | 0.23 | 0.94 | 0.97 | 9 | -0.65 |

## Shares (MFE_R reached before closing)

| metric | count | share |
|---|---|---|
| losers that reached >= +0.5R | 99 | 25.7% of 385 losers |
| losers that reached >= +1.0R | 31 | 8.1% of 385 losers |
| winners that reached >= +0.5R | 224 | 90.7% of 247 winners |
| winners that reached >= +1.0R | 148 | 59.9% of 247 winners |

Caveat: the entry M1 bar is included, so MFE can include up to 1 min of pre-entry price. Report close/entry prices are broker fills; M1 uses bid OHLC.
