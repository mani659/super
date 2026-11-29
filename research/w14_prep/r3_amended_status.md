# R3 status on the AMENDED definition (w14-prep, FIX 2)

**Generated (UTC):** 2026-10-24 12:03:49
**Source:** `ReportHistory-474167713.html` (true UTC; account 474167713).
**Bots by comment:** ST = `SuperTrend Bot v2.2`; CAB = `cab_managed`.

## AMENDMENT A1 definition (owner, 2026-10-17)

- Verdict method: i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound of mean net $/trade, seed 20261023.
- Weekly-block bootstrap: sensitivity only (cannot change the verdict).
- Window: all trades CLOSED 2026-10-05 00:00:00 .. 2026-10-23 20:57:53 UTC, weekends included.
- net $/trade = profit + commission + swap (demo commission/swap = 0).

## CAB (amended)

| metric | value |
|---|---|
| n (closed, all days) | 221 |
| n on weekends (Sat/Sun) | 16 |
| distinct ISO close weeks | 3 |
| mean net $/trade | +0.0191 |
| i.i.d. one-sided 95% LB (10,000, seed 20261023) | -1.0550 |
| weekly-block LB (sensitivity) | -1.2091 |
| verdict (i.i.d. LB > 0) | FAIL |

## ST (amended)

| metric | value |
|---|---|
| n (closed, all days) | 159 |
| n on weekends (Sat/Sun) | 0 |
| distinct ISO close weeks | 3 |
| mean net $/trade | -1.0215 |
| i.i.d. one-sided 95% LB (10,000, seed 20261023) | -1.8303 |
| weekly-block LB (sensitivity) | -1.4682 |
| verdict (i.i.d. LB > 0) | FAIL |

## Every trade closed on a Saturday or Sunday in the window

| close_utc | day | ticket | symbol | bot | net_usd |
|---|---|---|---|---|---|
| 2026-10-11 15:40:29 | Sun | 2542347842 | ETHUSDm | CAB | -4.74 |
| 2026-10-11 15:56:56 | Sun | 2542347443 | BTCUSDm | CAB | -9.08 |
| 2026-10-11 21:06:33 | Sun | 2540239427 | EURGBPm | CAB | +0.62 |
| 2026-10-11 21:07:03 | Sun | 2545396945 | EURGBPm | CAB | -0.94 |
| 2026-10-11 21:08:32 | Sun | 2543380173 | USDJPYm | CAB | -0.09 |
| 2026-10-11 21:45:03 | Sun | 2542348031 | GBPUSDm | CAB | -0.32 |
| 2026-10-11 22:00:04 | Sun | 2542348102 | AUDNZDm | CAB | +0.06 |
| 2026-10-11 22:01:04 | Sun | 2543380011 | USOILm | CAB | -3.69 |
| 2026-10-11 22:01:34 | Sun | 2542347199 | XAUUSDm | CAB | +3.11 |
| 2026-10-11 22:05:24 | Sun | 2543380248 | XAGUSDm | CAB | -12.95 |
| 2026-10-11 23:25:43 | Sun | 2545441559 | GBPUSDm | CAB | -1.31 |
| 2026-10-11 23:32:43 | Sun | 2545455529 | USOILm | CAB | -6.55 |
| 2026-10-17 21:38:58 | Sat | 2586092731 | BTCUSDm | CAB | -7.39 |
| 2026-10-18 21:05:53 | Sun | 2586092752 | EURGBPm | CAB | -3.68 |
| 2026-10-18 21:23:04 | Sun | 2584933040 | ETHUSDm | CAB | +6.91 |
| 2026-10-18 22:01:34 | Sun | 2586092683 | XAUUSDm | CAB | -2.56 |

## Reconciliation to the earlier W13-F2 counts (n=140 / n=105)

The earlier W13-F2 numbers counted CLOSED trades through W13 only and EXCLUDED weekend closes. Recomputing both variants:

| variant | CAB n | ST n |
|---|---|---|
| through W13 (2026-10-16), Mon-Fri only | 128 | 105 |
| through W13, all days | 140 | 105 |
| amended (to 2026-10-23), Mon-Fri only | 205 | 159 |
| amended (to 2026-10-23), all days | 221 | 159 |

**Explanation of any difference.** The earlier W13-F2 counts (CAB n=140, ST n=105) ALREADY included the weekend closes, so the amended window reproduces the same n (no count difference). The W12-only (68) + W13-only (60) CAB split sums to 128 because those weekly splits were weekday-only; the 12 CAB closes on **Sun 2026-10-11** (sum -$35.88, matching W13-F1) make 128 + 12 = 140. ST has 0 weekend closes, so 105 both ways. The only numeric difference vs W13-F2 is the i.i.d. lower bound, because W13-F2 used an ad-hoc seed whereas AMENDMENT A1 fixes seed 20261023 (CAB -0.318 vs -0.337; ST -2.344 vs -2.307). Both bots still FAIL (LB < 0) under either seed.

