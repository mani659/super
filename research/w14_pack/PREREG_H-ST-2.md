# PRE-REGISTRATION — H-ST-2 "Minute-in-bar timing" (SuperTrend BUY)

**Status:** FROZEN — registered before the forward window opens.
**Frozen (UTC):** 2026-10-17 15:56:57
**Forward window opens:** 2026-10-19 00:00:00 UTC (cutoff = `2026-10-19`)
**Owner of the test:** research / W13 close-out (documentation-only task; no live changes)
**Authority:** ADR-003 (one variable at a time, shadow before live). This is a measurement
pre-registration, not a live-change proposal.

---

## 1. Hypothesis

**H-ST-2.** Within the 30-minute bar in which a SuperTrend (ST) BUY is opened, trades entered
**late** in the bar (minute-in-bar **15–30**) perform worse than trades entered **early** in the
bar (minute-in-bar **5–15**), measured in R.

Directional claim (one-sided): `mean R(early) − mean R(late) > 0`.

## 2. Metric (per trade)

- `minute_in_bar = (open_utc.minute % 30) + open_utc.second / 60`
  (minutes since the most recent `:00`/`:30` UTC boundary of the entry time).
- `R = (net price move in the trade direction) / |entry_px − original_SL|`
  - `entry_px` = position open price (MT5 report **Entry** column).
  - `original_SL` = the ENTRY **log** line's SL for that ticket (pre-trailing), i.e. the value
    recorded as `risk_sl` in `research/w13_st_probe/st_trades.csv`.
  - The MT5 report **S/L** column is the **final** (post-trailing) SL and is **not** used when an
    ENTRY log line exists. Trades with no recoverable original SL are excluded from scoring.

All times UTC (MT5 report and `kpi_ledger.csv` are true UTC; bot-log wall-clock is UTC+3).

## 3. Population

- ST trade = MT5 position whose comment starts with `"SuperTrend"`.
- **Forward test population = ALL ST BUY entries opened on/after the cutoff** (`2026-10-19`,
  UTC), closed by evaluation time. This is deliberately broader than the in-sample probe-3
  subset (which was restricted to `CONTINUATION` BUY, `repro=1`).

## 4. Cells

- `early` = `5 ≤ minute_in_bar < 15`
- `late`  = `15 ≤ minute_in_bar < 30`
- `0–5` is reported but is **not** part of the test.

## 5. Decision rule (pre-registered)

**SUPPORTED iff** the **weekly-block bootstrap one-sided 95% lower bound** of
`mean R(early) − mean R(late)` is **> 0**.

- Bootstrap: resample **ISO calendar weeks of the entry time** with replacement, **10,000**
  resamples, seed `20261019`, take the **5th percentile** (one-sided 95% lower bound).
- Weekly blocks (not i.i.d.) are used because trades within a week are not independent.

## 6. Frozen artifact

- Script: `research/prereg/st_minute_in_bar.py`
- `sha256 = 771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332`
- bytes = 14050
- Run: `python research/prereg/st_minute_in_bar.py --cutoff 2026-10-19` (read-only)
- Self-check: `python research/prereg/st_minute_in_bar.py --selftest`

Any change to the script **after** the freeze invalidates the pre-registration; the hash above
must be re-verified before interpreting a forward result.

## 7. Self-check (in-sample reproduction) — PASS

`--selftest` recomputes `minute_in_bar` and `R` **from the MT5 HTML + ENTRY logs** for the
probe-3 `CONTINUATION` BUY, `repro=1` sample (n=510) and reproduces the frozen probe-3 cells:

| cell  | n (recomputed / frozen) | mean R (recomputed / frozen) | delta  |
|-------|--------------------------|-------------------------------|--------|
| 0–5   | 6 / —                    | +0.0892                       | —      |
| 5–15  | **65 / 65**              | **+0.3371 / +0.335**          | +0.0021 |
| 15–30 | **439 / 439**            | **−0.1349 / −0.136**          | +0.0011 |

`minute_in_bar` mismatches vs the probe-3 column: **0**. The only `R` mismatches (5 rows) are
the **disabled `USTECm`** symbol, whose probe-3 `fin_r` used the replay-engine SL rather than a
live ENTRY log; all other rows match. The drift is bounded by **2.1e-3 R** and does not change
n or the qualitative result.

In-sample context (probe-3, CONTINUATION BUY): early 5–15 was positive, late 15–30 negative —
the pattern H-ST-2 predicts. The forward test above is the confirmatory test.

## 8. Non-goals / guardrails

- No orders, no config/parameter/gate changes, no switch flips, no process restarts.
- Read-only; may read the running terminal via `copy_rates_from_pos` **with an explicit path**
  (never `initialize()` without a path) solely to verify M30 `:00`/`:30` alignment.
- Result of the forward test is reported as-is; a SUPPORTED verdict is still subject to the
  ADR-003 shadow-before-live rule before any code change is proposed.

---

## AMENDMENT 1 (2026-10-17, before the forward window opens)

**Status:** the pre-registration is amended in place. Metric, cells, bootstrap, seed and
decision rule are **UNCHANGED**; this entry documents the re-freeze of the frozen script.

**Reason.**
1. A **one-week** weekly-block bootstrap has **zero variance** (a single block resampled is
   always itself), so any verdict on ~1 week of forward data would be degenerate. A
   minimum-sample rule is added so no verdict is produced until the sample is meaningful.
2. The v1 alignment check imported `MetaTrader5` and could **launch / connect to a terminal
   process** (`mt5.initialize` + `copy_rates_from_pos` + `mt5.shutdown`). The forward test
   must be strictly offline: the alignment check now reads an already-pulled cache and never
   touches a terminal.

**Changes (and only these).**
- (a) Removed **all** MetaTrader5 usage. `check_m30_alignment()` is now offline: it reads M30
  bar open times for XAUUSDm from the already-pulled cache
  `research/w13_st_probe2/raw.pkl` (`data["rates"][("XAUUSDm","M30")]["time"]`; pulled
  2026-10-17 from the live terminal) and asserts every bar time `% 1800 == 0`. If the cache
  is unreadable it prints `UNVERIFIED` and continues.
- (b) Added the minimum-sample rule: the forward verdict is computed **only if** the early
  cell (5–15) has **n ≥ 60** AND the sample spans **≥ 6 distinct ISO weeks**; otherwise the
  script prints `INSUFFICIENT SAMPLE: early n=<x>, weeks=<y>; no verdict` and exits 0.
  **Single look:** when the threshold is first met, the verdict is final.
- (c) Metric, cells, bootstrap (weekly-block, 10,000 resamples, seed 20261019) and decision
  rule are **unchanged**.

**Frozen artifact (v2).**
- Script: `research/prereg/st_minute_in_bar_v2.py`
- `sha256 = 093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97`
- bytes = 15610
- Run: `python research/prereg/st_minute_in_bar_v2.py --cutoff 2026-10-19` (read-only)
- Self-check: `python research/prereg/st_minute_in_bar_v2.py --selftest` → **PASS**
  (reproduces the frozen in-sample cells: early 5–15 n=65 mean +0.3371; late 15–30 n=439
  mean −0.1349; minute-in-bar mismatches 0; only USTECm has the known R mismatch).

**Supersession.** The previous frozen hash
`771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332` (v1) is **SUPERSEDED** and
must not be used. Every document that cites it is updated to the v2 hash.

**Decided-text correction.** "decided by end of W14" is corrected everywhere to: "decided
when the sample threshold is met (expected about 8 weeks; the end of W14 produces
INSUFFICIENT SAMPLE by design)".
