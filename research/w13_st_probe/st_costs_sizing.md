Basis: times UTC. ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.


# Q10/Q11/Q12 - costs, overlap, sizing

## Q10 costs (commission+swap) by symbol

| symbol | n | gross $ (Profit col) | costs $ (comm+swap) | net $ | costs % of |gross| |
|---|---|---|---|---|---|
| XAUUSDm | 56 | 171.48 | 0.00 | 171.48 | 0.0% |
| BTCUSDm | 61 | 31.00 | 0.00 | 31.00 | 0.0% |
| USDJPYm | 56 | 0.76 | 0.00 | 0.76 | 0.0% |
| AUDNZDm | 84 | -2.53 | 0.00 | -2.53 | 0.0% |
| ETHUSDm | 86 | -5.66 | 0.00 | -5.66 | 0.0% |
| EURUSDm | 38 | -7.34 | 0.00 | -7.34 | 0.0% |
| GBPUSDm | 31 | -9.56 | 0.00 | -9.56 | 0.0% |
| USOILm | 70 | -10.55 | 0.00 | -10.55 | 0.0% |
| EURGBPm | 66 | -12.17 | 0.00 | -12.17 | 0.0% |
| USTECm | 29 | -15.97 | 0.00 | -15.97 | 0.0% |
| XAGUSDm | 55 | -50.30 | 0.00 | -50.30 | 0.0% |
| **ALL** | 632 | 89.16 | 0.00 | 89.16 | 0.0% |

Spread NOT quantified (no tick data). Costs here = commission+swap only.

## Q11 overlap / same-window clusters (30-min buckets, same USD-factor direction)
- 30-min buckets with >=2 ST opens: 144 (of 413 buckets)
- ...of those, single-direction (likely same-correlation) clusters: 134
- mean cluster (n>=2) P&L = $0.02 (total $2.62); single-trade buckets mean $0.32

## Q12 sizing sanity

Contract size / tick value are NOT in config.json (checked); with the terminal
down, $ risk cannot be computed. Proxy only: volume x SL-distance (price units).

| symbol | n | min vol | vol=0.01 share | median vol x SLdist (price) |
|---|---|---|---|---|
| AUDNZDm | 84 | 0.01 | 100% | 0.00001 |
| BTCUSDm | 61 | 0.01 | 100% | 5.44261 |
| ETHUSDm | 86 | 0.10 | 0% | 2.07339 |
| EURGBPm | 66 | 0.01 | 100% | 0.00000 |
| EURUSDm | 38 | 0.01 | 100% | 0.00001 |
| GBPUSDm | 31 | 0.01 | 100% | 0.00001 |
| USDJPYm | 56 | 0.01 | 100% | 0.00171 |
| USOILm | 70 | 0.01 | 100% | 0.00616 |
| USTECm | 29 | 0.05 | 0% | 4.02900 |
| XAGUSDm | 55 | 0.01 | 100% | 0.00440 |
| XAUUSDm | 56 | 0.01 | 100% | 0.16342 |
