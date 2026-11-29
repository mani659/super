Basis: times UTC. MT5 terminal 474167713; deal history pulled read-only. ST = 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.

# Step 4 - stop-out anatomy

Input set: trades with exit_reason containing 'broker SL [INFERRED]': **236**.

## Confirmation from deal history (closing deal reason of each ticket)

| reason | n |
|---|---|
| SL | 235 |
| EXPERT | 1 |
| (no closing deal found) | 0 |

Report close price vs closing-deal price: mean diff +0.00000 (n=236).

## Original-SL vs trailed-SL exit

| classification | n |
|---|---|
| closed at ORIGINAL SL (final sl == risk_sl) | 183 |
| SL moved (trailed/BE), closed at the moved SL | 53 |
| SL moved but fill far from both levels (slip/gap) | 0 |

Rules: 'moved' iff |final sl - risk_sl| > 5% of risk. `risk_sl`=original SL from ENTRY log; `sl`=final SL from report.

## Timing and SL distance

- time entry->stop: mean 0.86 h, median 0.73 h
- SL distance in ATR(M15) at entry: n=236 mean 2.15 median 2.09
- SL distance in ATR(M30) at entry: n=236 mean 1.58 median 1.57

## Reversal to entry before stopping

- trades with M1 bars in the 30 min before the stop: 236
- ...that touched the original entry price in that window: **129 (54.7%)**

Caveat: ATR uses Wilder(14) on the last fully-closed bar before entry; SL fill vs level can slip (classified with 5%-of-risk tolerance).
