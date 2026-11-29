# w14-st-placebo — PRE-REGISTRATION

**Written and hashed BEFORE any analysis was run.** 2026-10-24 (UTC).
**Question:** do SuperTrend's actual entries have predictive content beyond (a) random
entries, (b) merely being in an uptrend, (c) a fixed multiplier instead of K-means,
(d) simply being long?

**Seed:** 20261026.
**Scope:** READ-ONLY. No restart, no config/switch/parameter change, no `order_send` or
any trading call, **no MetaTrader5 import**, no terminal process. Cached files only.
Times UTC. No fixes and no parameter changes proposed.

---

## INPUTS (as inspected before this document was hashed)

| path | exists | content |
|---|---|---|
| `research/w13_st_probe/st_trades.csv` | yes | 632 trades, 46 cols, Aug 17 – Oct 16 2026; 603 BUY / 29 SELL |
| `research/w14_pack/st_trades_merged.csv` | **yes — not at the stated** `research/w13_st_probe/` **path** | 632 rows, same base cols **plus** `etype`, `repro`, `minutes_in_bar`, `trend_age`, `extension`, `fin_r` |
| `research/w13_st_probe2/raw.pkl` | yes | M1 (from 2026‑08‑15/16), M15 and M30 (from 2026‑07‑01), H1 (from 2026‑05‑01) for **11 symbols**; plus `info` (point, tick size/value, contract size) |
| `research/w13_st_probe3/st_engine.py`, `replay.py` | yes | verbatim ST signal code + numpy ST loop + `build_df` |
| `ReportHistory-474167713_1.html` | **no** — only `ReportHistory-474167713.html` exists | not needed: `exit_reason` is already a column of the CSVs |

**Coverage:** every one of the 11 symbols has M1 from ≤ 2026‑08‑16 22:05 to ≥ 2026‑10‑16
20:54, which contains all 632 trades (2026‑08‑17 00:20:41 → 2026‑10‑16 18:29:35).
**No symbol is excluded for missing coverage.**

## VARIANT UNIVERSE

**BUY only** (per the design). SELLs (29) are excluded from A–C and E. The 632-trade
fidelity checks in Step 0 keep all 632 so they can be compared with probe2/probe3.

## EXIT SIMULATOR (identical for every variant — only the entry differs)

The SL/TP-only simulator validated in `w13_st_probe2` (`run3_counterfactual.py`,
variant c; fidelity 93.4 %).

- Bars: M1 **bid** OHLC from `raw.pkl`.
- `SLdist = 2.0 × ATR_Wilder(14)(M15)`, `TPdist = 5.0 × ATR_Wilder(14)(M30)`, each taken
  from the **last bar fully closed at or before** the entry minute. SL = entry − SLdist,
  TP = entry + TPdist (BUY).
- Forward scan from the M1 bar containing the entry minute; first touch wins;
  **SL-first tie-break** on a same-bar hit; **7-day cap**, position marked at the cap
  bar's close if neither barrier was touched (count reported).
- Unit: `R = (exit − entry) / SLdist`. **Spread is NOT modelled**; commission+swap were
  $0.00 on all 632, so net = gross. Stated in every result table.

## A. REAL

The 603 actual BUY entries: entry time and symbol from the CSV, entry price =
`entry_px` (the broker fill). Report mean R, WR, n.

## B. PLACEBO-1 (random time, matched symbol + hour)

For each real BUY, draw a random M1 minute on the **same symbol**, in the **same UTC
hour-of-day**, inside the **same window**, **not within 30 min of any real ST entry**
(BUY or SELL) on that symbol. Same count per symbol as the real book. Entry price = that
minute's M1 **open**. **2000 placebo sets.** Report the distribution of mean R.

## C. PLACEBO-2 (random time, trend-up only)

As B, but the minute must also satisfy: the replayed ST cluster trend (**default
K-means config**, see D-i) on the **last fully closed M30 bar** at that minute is **UP
(trend == 1)**. The real entry condition is NOT required. **2000 sets.** This isolates
whether the breakout trigger adds anything beyond "being in an uptrend".

## D. ABLATION

Replay ST signals with (i) default K-means, (ii) fixed multiplier 3.0, (iii) fixed 2.0,
(iv) fixed 4.0. **Single pre-declared set of multipliers; no others.** Same volume gate
and entry rule in all four.

- Signal scan is bar-level: one evaluation per **closed M30 bar** over the window, on the
  full per-symbol series (indicators computed once over the full series, not a trailing
  1000-bar refit — a proxy, as in probe3 `freq.py`).
- Entry for D = **bar close** (time = bar open + 1800, price = that bar's close), then the
  same exit simulator. Identical construction in all four configs, so the comparison is
  internally consistent.
- Compare: signal counts (+1 / −1), overlap with the real entries (does the config produce
  a +1 signal in the M30 bar containing a real entry?), and mean R.
- No `max_positions=1` constraint is applied (counts therefore overstate tradable
  signals) — reported as a limit.

## E. BASELINE

- **Fixed hold:** for each real BUY, a long entered at the same time and symbol, held for
  **the real trade's own duration**, exited at the M1 close of the bar containing
  entry+duration, no stops. Report mean R-equivalent and mean $ at 0.01 lot.
- **Per-symbol buy-and-hold** over the window: first → last M1 close; report % move,
  $ at 0.01 lot, and R-equivalent using that symbol's median real SLdist.

## DECISION RULE (pre-registered)

- ST entries are **"distinguishable from random"** iff REAL mean R (A) is above the
  **95th percentile** of the 2000 PLACEBO-1 set means.
- The breakout trigger **"adds value beyond trend state"** iff A is above the **95th
  percentile** of the 2000 PLACEBO-2 set means.
- K-means **"adds value"** iff (D-i) mean R exceeds the **best** of (D-ii..iv) by more than
  the weekly-block bootstrap **95 % CI half-width** of the difference.

Also mandated and reported regardless of the verdicts: weekly-block bootstrap CI (ISO
weeks, 5000 resamples) for **A minus the placebo mean**; results **ex-XAUUSDm** and
**ex-top-3 trades**; and the split by **era** (pre_Sep23 / Sep23_Oct3 / Oct4plus).
Per-symbol tables only where **n ≥ 10**, otherwise flagged thin.

---

# IMPLEMENTATION DETAILS PINNED BEFORE HASHING

These fix ambiguities in the design above. They are not design changes; they are the
choices that had to be made before a single number was computed.

1. **Step 0 asserts must pass before any variant runs**, else the run stops and reports:
   (a) re-implementing probe2 variant (c) on all 632 with the CSV `risk_sl`/`tp` must
   give mean dR = −0.10 ± 0.02 (pre-measured −0.1015, 3 unresolved);
   (b) probe3 variant-A replay must reproduce 86.6 % ± 2 pp on all 632.
2. **ATR period:** `talib.ATR(..., timeperiod=14)` for both M15 and M30 (Wilder).
3. **Entry price asymmetry:** A uses the broker fill `entry_px`; B/C use the sampled
   minute's M1 open. The median |`entry_px` − M1 open| in R units is reported as a check.
4. **Eligible-minute pools** for B/C are built per symbol once, for minutes strictly
   inside [min real entry, max real entry] on that symbol, excluding ±30 min around every
   real entry of that symbol. A draw whose hour-of-day pool is empty is **dropped** and
   the set's realised n is reported; no substitution.
5. **Placebo draws are matched:** each of the 603 real BUYs yields exactly one draw per
   set, so every draw carries its source trade's symbol, era and hour. Subset statistics
   (ex-XAUUSDm, per era) use that mapping.
6. **ex-top-3:** drop the 3 highest-R entries. For A this is a fixed subset; for the
   placebo distribution each set drops its own 3 highest.
7. **"A minus the placebo mean":** placebo reference = mean of the 2000 set means;
   bootstrap resamples A's ISO-week blocks (5000 resamples) and the CI is the 2.5/97.5
   percentile of (resampled A mean − placebo reference).
8. **RNG:** one `numpy.random.default_rng(20261026)` created once, consumed in the order
   B (2000 sets), C (2000 sets), then the bootstraps. Deterministic and order-dependent
   by design.
9. **Trend-up for C and D-i** uses the engine's `perform_clustering` with
   `Config()` defaults (atr_period=10, factors 1.0–5.0 step 0.5, `cluster_choice="Best"`,
   volume_multiplier=1.2), i.e. the same defaults probe3 proved were the live effective
   ones. No config.json factors are used.
10. **Unresolved sims** (neither barrier inside 7 days) are marked at the cap close and
    counted; they are not dropped.
11. **One run only.** If a bug is found after the run starts, it is reported, not fixed
    and re-run. A pre-run smoke check (5 trades, 3 placebo sets) exercised the code paths
    and printed only shapes and timings — no means, no verdicts — so that the
    pre-registered run is the first and only time results are produced.
