# Outage Exposure — R3 window (read-only computation)

**Task:** w14-docs-closeout, PART B. **Mode:** read-only. No bot code, config, switch or
process change; no restart; no trading call. **Times: UTC** (bot/log wall clock = UTC+3;
report = true UTC). No fix or parameter proposal is made.

**Sources:** `ReportHistory-474167713.html` (true UTC, account 474167713);
`logs/unified_runner.log{,.1,.2}`; `research/w14_prep/fix5_restarts.md`;
`research/w14_prep/host_evidence.md`.

**Window:** R3 amended window — trades CLOSED 2026-10-05 00:00:00 → latest close
**2026-10-16 20:04:44 UTC** (weekends included).

---

## 1. Outage intervals (runner down)

From the runner log gap analysis (fix5_restarts.md) and the MT5 terminal journals
(host_evidence.md). A "gap" = ≥15 min with no runner log line = process not running.

| ID | down start (UTC) | down end (UTC) | duration | cause (from host_evidence) |
|---|---|---|---|---|
| **G1** | 2026-10-09 21:11:52 | 2026-10-11 07:00:38 | 33.81 h | MT5 terminal closed cleanly (exit 0) |
| (brief) | — | — | 0.14 h up | two short runs inside the G1→G2 tail |
| **G2** | 2026-10-11 07:09:05 | 2026-10-11 20:31:21 | 13.37 h | MT5 terminal closed cleanly (exit 0) |
| **G3** | 2026-10-16 22:27:16 | 2026-10-17 09:10:02 | 10.71 h | MT5 terminal closed cleanly (exit 0) |
| G3b | 2026-10-17 10:11:43 | (no restart) | ongoing | terminal closed; runner never relaunched |

Only **G1 and G2** fall inside the R3 window (window ends 2026-10-16 20:04:44; G3/G3b
start after it). Between G1 and G2 the runner ran for ~0.14 h total (two short boots,
2026-10-11 07:00:38–07:09:05).

## 2. Hours the runner was down while the market was open (R3 window)

Symbol classes: **FX / metals / indices** = the CFD set (XAUUSDm, XAGUSDm, EURUSDm,
GBPUSDm, USDJPYm, EURGBPm, AUDNZDm, USOILm; USTECm disabled) — closed on the weekend;
**crypto** (BTCUSDm, ETHUSDm) — open 24/7.

Weekend closure for the CFD set taken as the Exness/industry standard **Friday 21:00 UTC
→ Sunday 21:00 UTC** (corroborated by the report: the last CFD close before the weekend
was 2026-10-09 20:00:20 and the first CFD open after it was 2026-10-11 21:07:03).

| outage | crypto open-hours lost | FX/metals/indices open-hours lost |
|---|---|---|
| G1 (Fri 21:11:52 → Sun 07:00:38) | 33.82 h | **0.00 h** |
| G2 (Sun 07:09:05 → 20:31:21) | 13.38 h | **0.00 h** |
| **R3-window total (G1+G2)** | **47.20 h** | **0.00 h** |

Both outages fell **entirely inside the weekend closure** for the CFD set: G1 begins
Fri 21:11:52 (after the 21:00 close) and ends Sun 07:00:38 (before the 21:00 reopen); G2
is entirely on Sunday before 21:00. **So the unmanaged market-open exposure is confined to
crypto.** (If the Friday CFD close were as late as 22:00 UTC, the FX figure would rise to at
most ~0.8 h; the report shows no CFD activity after 20:00 Friday.)

## 3. Positions open at any time during an outage

A position counts if its [open, close) interval intersects the outage interval.

**G1 (10 positions, all CAB `cab_managed`, all opened 2026-10-09):**

| ticket | symbol | side | open (UTC) | SL | close (UTC) | net $ |
|---|---|---|---|---|---|---|
| 2540239427 | EURGBPm | sell | 2026-10-09 12:00:09 | 0.84956 | 2026-10-11 21:06:33 | +0.62 |
| 2542347199 | XAUUSDm | buy | 2026-10-09 16:00:14 | 4088.441 | 2026-10-11 22:01:34 | +3.11 |
| 2542347443 | BTCUSDm | sell | 2026-10-09 16:00:17 | 83655.55 | 2026-10-11 15:56:56 | −9.08 |
| 2542347842 | ETHUSDm | sell | 2026-10-09 16:00:18 | 2532.73 | 2026-10-11 15:40:29 | −4.74 |
| 2542348031 | GBPUSDm | buy | 2026-10-09 16:00:20 | 1.31705 | 2026-10-11 21:45:03 | −0.32 |
| 2542348102 | AUDNZDm | buy | 2026-10-09 16:00:21 | 1.24033 | 2026-10-11 22:00:04 | +0.06 |
| 2543380011 | USOILm | sell | 2026-10-09 20:00:21 | 93.950 | 2026-10-11 22:01:04 | −3.69 |
| 2543380108 | EURUSDm | buy | 2026-10-09 20:00:22 | 1.11458 | 2026-10-12 08:00:17 | +0.27 |
| 2543380173 | USDJPYm | sell | 2026-10-09 20:00:23 | 159.103 | 2026-10-11 21:08:32 | −0.09 |
| 2543380248 | XAGUSDm | sell | 2026-10-09 20:00:25 | 62.611 | 2026-10-11 22:05:24 | −12.95 |

**G2:** the same 10 positions (they remained open across G2).
**G3 / G3b:** **0** positions (none open in those intervals).

All 10 positions had a stop-loss attached for the whole outage, so risk was bounded
broker-side even with the runner down.

## 4. Closes during an outage, with mechanism

Close mechanism read from the Deals table comment (`[sl …]` = broker server-side stop;
otherwise market/other).

| outage | closes | mechanism breakdown |
|---|---|---|
| G1 | **0** | — |
| G2 | **2** | **2 × broker SL** |
| G3 | **0** | — |

G2 detail (both while the terminal was offline; broker executed server-side):

| close (UTC) | symbol | ticket | close px | SL | mechanism | net $ |
|---|---|---|---|---|---|---|
| 2026-10-11 15:40:29 | ETHUSDm | 2542347842 | 2532.73 | 2532.73 | broker SL (comment `[sl 2532.73000]`) | −4.74 |
| 2026-10-11 15:56:56 | BTCUSDm | 2542347443 | 83671.48 | 83655.55 | broker SL (comment `[sl 83655.55000]`; +15.93 slippage) | −9.08 |

No market/EA close occurred during any outage (the runner and terminal were both down).
The other 8 weekend closes (all CFD, Sun 21:06–22:05) happened *after* G2 ended (Sun
20:31:21) with the runner back up.

## 5. Reconciliation and measurement caveat

- Weekend (Sat/Sun) closes in the R3 amended window: **12**, summing to **−$35.88** —
  matches r3_amended_status.md and W13-F1.
- **Measurement caveat (unmanaged stretches):** the R3 result includes unmanaged
  market-open exposure — **47.20 h of crypto** (BTCUSDm/ETHUSDm) across G1+G2, during
  which no bot logic (management or entries) ran; the only actions in that stretch were
  the two broker SL closes in §4. FX/metals/indices carried **0 h** of unmanaged
  market-open exposure (both outages fell wholly inside the weekend closure).
- **Effect on the R3 verdict: none.** The amended verdicts already FAIL by a wide i.i.d.
  lower bound (CAB −0.3184; ST −2.3441) and the unmanaged stretch is small (47.2 h over a
  12-day window) and confined to crypto. This computation does not change either verdict;
  it is recorded as a caveat.

## 6. What could not be measured (and why)

- **Runner log retention starts 2026-10-09 16:47:12 UTC** (`unified_runner.log.2` first
  line). Down-hours for **2026-10-05 00:00 → 2026-10-09 16:47 UTC** cannot be measured
  from retained logs (rotation). The §2 totals are therefore a **lower bound** on
  down-while-open hours within the R3 window.
- The report lists **closed** positions only; any position still open at 2026-10-16
  20:04:44 (or opened and closed wholly between snapshots) is not enumerable here.
- G3/G3b are outside the R3 window but are listed for completeness in §1.

**No fix, parameter, gate or config proposal is made.**
