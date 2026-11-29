Basis: times UTC. SIMULATION (no orders sent; terminal read-only). Uses original risk_sl as R denominator.
ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.

# Step 3 - counterfactual replay

Variants: (a) M30 close in open+60..72min [old D1 decaying]; (b) M30 close >= open+2.5h [new bar-gated];
(c) original SL/TP only, M1 forward, cap 7d; (d) actual. A trade whose real close precedes the simulated
exit time is NOT re-timed (delta 0 by construction) and is excluded from that variant's delta stats.

## Fidelity check

- trades: 632; R_sim_actual (M1 close of the bar containing the report close) within +/-0.25R of real R: **93.4%**
- **Counterfactual reliability: RELIABLE** (threshold 80%)

## Variant (a)

| scope | n | mean dR | 95% CI R | mean d$ | 95% CI $ | weeks |
|---|---|---|---|---|---|---|
| ALL | 248 | +0.070 | [-0.005, +0.151] | +0.03 | [-0.59, +0.61] | 9 |
| pre_Sep23 | 159 | +0.073 | [-0.017, +0.165] | -0.14 | [-0.96, +0.74] | 6 |
| Sep23_Oct3 | 38 | +0.205 | [+0.155, +0.303] | +0.49 | [+0.31, +0.58] | 2 |
| Oct4plus | 51 | -0.041 | [-0.074, -0.001] | +0.23 | [-0.14, +0.54] | 2 |

## Variant (b)

| scope | n | mean dR | 95% CI R | mean d$ | 95% CI $ | weeks |
|---|---|---|---|---|---|---|
| ALL | 36 | +0.047 | [-0.090, +0.267] | +0.58 | [+0.11, +1.37] | 9 |
| pre_Sep23 | 22 | +0.110 | [-0.030, +0.436] | +0.83 | [+0.13, +2.24] | 5 |
| Sep23_Oct3 | 4 | +0.175 | [-0.013, +0.738] | +0.07 | [-0.08, +0.54] | 2 |
| Oct4plus | 10 | -0.143 | [-0.340, +0.053] | +0.21 | [-0.14, +0.56] | 2 |

## Variant (c) SL/TP only

| scope | n | mean dR | 95% CI R | mean d$ | 95% CI $ | weeks |
|---|---|---|---|---|---|---|
| ALL | 632 | -0.102 | [-0.274, +0.044] | -1.07 | [-2.53, +0.59] | 9 |
| pre_Sep23 | 442 | -0.048 | [-0.268, +0.116] | -0.86 | [-3.03, +1.47] | 6 |
| Sep23_Oct3 | 83 | -0.158 | [-0.352, +0.135] | -2.01 | [-2.82, -0.79] | 2 |
| Oct4plus | 107 | -0.280 | [-1.559, -0.209] | -1.21 | [-2.96, -1.15] | 3 |

Resolution of (c): {'SL': 512, 'TP': 117, 'UNRESOLVED': 3}

## Variant (d) actual

| scope | n | mean R | sum $ |
|---|---|---|---|
| ALL | 632 | -0.075 | +89.16 |
| pre_Sep23 | 442 | -0.023 | +227.05 |
| Sep23_Oct3 | 83 | -0.231 | -4.58 |
| Oct4plus | 107 | -0.165 | -133.31 |


Note: bootstrap = weekly-block resampling (ISO week of entry), 2000 resamples, percentile 2.5/97.5.

