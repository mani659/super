# V2 Change-Set Week-1 Readout — Verdict

**Window:** 2026-09-28 01:19:40 → 2026-10-02 21:01:02 UTC (log clock 09-28 01:19 → 10-03 09:44).
**Length:** 4.82 days = **69% of the pre-registered 7-day window.**
**Full readout:** `backtest_results/v2_week1_readout.txt` (376 lines, 12 PASS / 10 FAIL).
**Script:** `v2_week1_readout.py` (re-runnable).

---

## Verdict

**Do not take the day-7 decision. The window is incomplete and three of the five
conformance gates cannot be evaluated as written.**

| gate | result | blocker |
|---|---|---|
| C1 guard liveness | **PARTIAL** | rows/decisions/mode PASS; ST+CAB veto rates 75%/24% vs the ≤2% expectation FAIL |
| C2 shadow liveness | **PARTIAL** | R-construction + net-of-spread PASS; row count 640 vs 656 FAIL (restart) |
| C3 ST change in market | **FAIL** | 0 `ST_M1_TIMING_PROBE` lines — the V2 ST bot emitted no logs at all |
| C4 no unintended vetoes | **FAIL** | ST +70%/day, CAB +56%/day vs ±30% tolerance |
| C5 clock integrity | **PARTIAL** | snapshots PASS; 3 MT5 IPC failures FAIL |

---

## 1. The guard's premise is still refuted, and now the live census proves it

The guard is in `log` mode and vetoed nothing — correct. But the census shows what
`enforce` would do, and it is **not** a Ghost-only filter:

```
GHOST  WOULD_VETO 265/265  (100%)   median cost_of_stop  8.99%  (gold)
ST     WOULD_VETO  39/52   ( 75%)   median cost_of_stop  4.68%  (gold 1.32%)
CAB    WOULD_VETO  18/76   ( 24%)   median cost_of_stop  1.33%  (gold 0.24%)
GHOST share of all WOULD_VETO: 82.3%  (needs ≥99%)
```

The non-Ghost vetoes are almost entirely **FX and crypto**, where a $0.0003 spread
against a 0.005–0.008 price stop is a large *percentage* but a trivial dollar
amount — and `at_min_lot=True` on those rows. Enforcing at 2.5% would switch off
**USDJPYm, AUDNZDm, GBPUSDm, ETHUSDm, EURGBPm, EURUSDm and XAGUSDm for ST**, and
**AUDNZDm and EURGBPm for CAB**. That is not a Ghost switch; it is a large
unrequested de-risking of the whole book.

The gold medians also do **not** reproduce the protocol's expected values
(ST 1.32% vs 1.90% expected, CAB 0.24% vs 0.33%) — within 20% on CAB, outside on ST.
The 10.0% Ghost figure reproduces at 8.99% (PASS).

## 2. The shadow is behaving, and is already at +4.3pp / +5.7pp

Net of the $0.26 spread, as required:

| variant | n | mirror hit rate | null 60% | edge | net $/trade | t |
|---|---|---|---|---|---|---|
| MIRROR_NATIVE | 328 | **64.3%** [59.0, 69.3] | +4.3pp | | **+$0.055** | +0.24 |
| MIRROR_WIDE | 312 | **65.7%** [60.3, 70.8] | +5.7pp | | **+$0.579** | +0.69 |

Construction verified: 211/211 NATIVE barrier wins are exactly `+0.66667R`,
116/116 barrier losses exactly `−1.0R`, and `implied_usd_net == implied_usd − 0.26`
on every row. **WIDE is the only variant that clears the min-viable-stop floor**, and
it is the only one with a mean big enough to matter — but at t=+0.69 it is still
indistinguishable from zero. Needs ~19 days.

## 3. Three defects found in the window

**D1 — the shadow lost 16 legs to a mid-window restart.** 640 rows = 328 NATIVE +
312 WIDE; 16 signals have NATIVE only, every one a TP opened 09-29 02:21–05:20,
which is inside the gap between the two `INVERTED_SHADOW_ACTIVE` lines
(09-28 01:19 and 09-29 08:29). `_open` is in-memory and the CSV opens in append
mode, so the WIDE counterparts died with the process. NATIVE's hit rate above is a
**lower bound**; C2's `rows == 2×signals` check can never pass while restarts are
possible. Fix: persist open legs to a sidecar JSON, or count distinct
`(signal_ts_utc, variant)`.

**D2 — the V2 SuperTrend bot emits no telemetry, so C3 is blind.** Zero
`ST_M1_TIMING_PROBE` lines exist because the `SuperTrendBotV2` logger wrote
**nothing at all after 2026-09-06** (1,661 lines, all ≤ 09-06; no `CYCLE` lines in
the current log). Yet 51 ST_V2 positions opened post-T0 and the router approved
them. So the bot is trading but not logging. The `st_sl_multiplier=2.5` change is
therefore **unverified in the live process** — `ST_CONFIG_EFFECTIVE` only proves the
config was *loaded*. The one indirect corroboration: 3 gold ST guard rows show
`stop_atr_mult` median 2.914 (≥2.3 PASS), consistent with a 2.5×ATR(M15) stop plus
entry drift.

**D3 — 3 MT5 `IPC send failed` at 2026-10-03 09:44:32**, the tail of the window.

## 4. Clock convention — read every artifact carefully

| artifact | clock | evidence |
|---|---|---|
| `logs/v2_unified_runner.log*` | **LOCAL (UTC+3)** | ST ticket 2493279049 broker ts 15:36 == log ts 15:36 |
| `logs/v2_risk_guard.csv` | UTC | `utcnow()` at `risk_guard.py:384` |
| `logs/v2_shadow_inverted_ghost.csv` | UTC | `utcfromtimestamp()` |
| `v2/ReportHistory-474228887.html` | BROKER (+3) | parsed then −3h |

So the **logs run ~3h ahead of the CSVs**. T0 is `2026-09-28 01:19:40` on the log
clock = `2026-09-27 22:19:40` UTC. The protocol's "+24h / day-3" gates are
ambiguous by 3h; this readout evaluates them on the **log clock** and states it.

## 5. The book, with the honest error bars

Post-T0: 233 positions, −$320.47, **−$1.375/trade, t=−3.18**, 95% CI
[−$2.222, −$0.529]. Same-length pre-T0 window: 187 positions, **+$0.474/trade**.

That swing is real in the artifacts but **not attributable** — n=233 is far too
small, XAGUSDm alone is −$99.95 of the −$320.47 on 8 trades, and the protocol's own
power math says a 7-day mean is only distinguishable from zero at |mean| > $3.50 for
ST / $3.73 for CAB. Note also that ST and CAB **frequency rose ~60–70%** vs the
pre-window, which is not a guard effect (log mode) and needs to be checked against
the W10 change set.

---

## Recommended next actions, in order

1. **Fix D2** — find why the `SuperTrendBotV2` logger is silent. C3 is unverifiable until then.
2. **Fix D1** — persist shadow open legs across restarts.
3. **Re-scope C1/C4** — the `≤2% ST/CAB WOULD_VETO` gate is failing on min-lot FX rows, not on a real risk problem. Either exempt min-lot rows from the census or replace the gate.
4. **Do not flip to enforce at day 7** on the current census: 82.3% Ghost < 99%.
5. Restart the 7-day clock once D1/D2 are fixed, or accept a 5-day window and note the gap.
