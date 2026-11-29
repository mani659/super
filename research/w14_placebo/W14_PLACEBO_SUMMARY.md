# w14-st-placebo — SUMMARY

**Question:** do SuperTrend's actual entries have any predictive content beyond (a) random
entries, (b) merely being in an uptrend, (c) a fixed multiplier instead of K-means, (d)
simply being long?

**Window:** 2026-08-17 → 2026-10-16 UTC (the 632-trade probe window). **Seed** 20261026.
**READ-ONLY.** No restart, no config/switch/parameter change, no `order_send`, **no
MetaTrader5 import**, no terminal process. Cached files only.
**Pre-registered** in `PREREG.md` (sha256 `5392a3d3…`), analysis script hash
`c619147f…`, both printed before the single run.

---

## VERDICT TABLE

| test | result | verdict |
|---|---|---|
| **A vs B** — real entries vs random time (symbol+hour matched) | REAL **−0.1592R** vs PLACEBO-1 p95 **+0.1558R**; REAL sits at the **0.9th percentile**, **99.0 %** of random sets beat it | **FAIL — not distinguishable from random** (and nominally worse) |
| **A vs C** — real entries vs random *trend-up* times | REAL **−0.1592R** vs PLACEBO-2 p95 **+0.0586R**; **5.5th percentile**, **94.5 %** of sets beat it | **FAIL — the breakout trigger adds nothing beyond trend state** |
| **D** — K-means vs fixed multiplier (3.0 / 2.0 / 4.0) | (i) **−0.0083R** vs best fixed (2.0) **−0.0054R**; diff **−0.0029R** against a weekly-block CI half-width of **0.0963R** | **FAIL — K-means does not add value** |
| **E** — simply being long | fixed hold for the same duration: **−0.0436R** (WR 40.5 %) vs A **−0.1592R**; B&H per symbol: BTC +29.4 %, USOIL +21.7 %, ETH +28.9 % vs XAG −12.6 %, XAU −5.2 % | **the exit geometry, not the entry, is what loses** |

**Headline.** No test shows the entries carrying information. On the pre-registered rule all
three fail. The one number that decides how to read A-vs-B is a pre-declared confound:
the real fill is **+0.1740R worse** on average than the M1 open the placebo is given
(median +0.1108R; 85.7 % of BUYs). The whole A−B gap is **0.1871R** — so **93 % of it is
the fill, not the timing**. Read that as: *the entries are not better than random; the
placebo simply gets a price the strategy cannot get.* Both readings lead to "no edge".

---

## 0. Method (as pre-registered, unchanged)

- **Universe:** the **603 BUY** entries (29 SELLs excluded; design is BUY-only).
- **Exit simulator:** identical for every variant; M1 bid, SL = **2.0 × ATR_Wilder(14)(M15)**,
  TP = **5.0 × ATR_Wilder(14)(M30)**, both from the last bar fully closed at the entry
  minute; first touch, **SL-first tie-break**, **7-day cap**; `R = (exit − entry)/SLdist`.
  **Spread not modelled** (commission+swap were $0.00 on all 632).
- **A:** real entry time/symbol, real fill `entry_px`.
- **B/C:** 2000 sets of 603 draws each; same symbol, same UTC hour-of-day, inside the
  window, **> 30 min from any real ST entry** on that symbol; entry at the M1 **open**;
  C additionally requires the replayed default-K-means trend to be UP on the last closed
  M30 bar.
- **D:** bar-level replay (one evaluation per closed M30 bar), entry at **bar close**, same
  volume gate and entry rule across four factor selections.
- **E:** long entered at the real time, held the real trade's own duration, no stops.

## 1. Fidelity gates (both passed before any variant ran)

| check | expected | reproduced |
|---|---|---|
| probe2 variant (c) SL/TP-only mean dR on 632 | −0.10 | **−0.1015** (3 unresolved, matching) |
| probe3 variant-A signal replay | 86.6 % | **547/632 = 86.6 %** |

## 2. A — the real entries

n=603 · mean **−0.1592R** · median **−1.0000R** · WR **19.1 %** · sd 1.741 ·
sum **−$298.27** at 0.01 lot · outcomes **SL 487 / TP 114 / UNRES 2**.

The low WR is geometry, not surprise: the stop is `2×ATR(M15)` and the target
`5×ATR(M30)`, so most trades must be stopped or run a long way.

## 3. B — random time, symbol + hour matched

| | value |
|---|---|
| set-mean distribution (2000 sets) | mean **+0.0279**, sd 0.0779, p5 −0.0981, p50 +0.0285, p95 **+0.1558**, min −0.2127, max +0.2714 |
| REAL position in that distribution | **0.9th percentile** — 99.0 % of random sets beat the real entries |
| empty hour pools | 0 |

## 4. C — random time, trend-up only

| | value |
|---|---|
| set-mean distribution | mean **−0.0529**, sd 0.0673, p5 −0.1639, p50 −0.0508, p95 **+0.0586**, min −0.2616, max +0.1510 |
| REAL position | **5.5th percentile** — 94.5 % of trend-up sets beat it |
| empty hour pools | **1** (that set scored 602 draws instead of 603; counted, not substituted) |

Trend-up-only random entries average slightly **worse** than unconditional random entries
(+0.028 → −0.053), so on this window the trend filter is not a source of edge either.

## 5. D — ablation (bar-level replay)

| config | signals +1 | signals −1 | real BUY bars hit | mean R | n | WR |
|---|---|---|---|---|---|---|
| (i) default K-means | **2839** | 188 | **518/603** | **−0.0083** | 2839 | 22.3 % |
| (ii) fixed 3.0 | 1006 | 202 | 422/603 | −0.0097 | 1006 | 22.7 % |
| (iii) fixed 2.0 | 1161 | 329 | 422/603 | **−0.0054** | 1161 | 22.8 % |
| (iv) fixed 4.0 | 887 | 143 | 400/603 | −0.0510 | 887 | 21.9 % |

K-means selects far more signals (2839 vs 887–1161) and matches more of the real entries
(518/603), but its per-signal R is no better: vs the best fixed variant the difference is
**−0.0029R** against a **0.0963R** CI half-width. **No value added**, and no difference
either — all four land within 0.05R of zero.

**Level caution:** these D means are measured at a clean bar-close price with no execution
cost, so they are **not comparable in level to A's −0.1592**. Only the *differences between
D configs* are interpretable. They are not evidence that the signals are fine and the
fills are the only issue — they simply remove the execution cost by construction.

## 6. E — simply being long

| variant | mean R | note |
|---|---|---|
| fixed hold, same duration, no stops | **−0.0436** (WR 40.5 %, +$71.92) | *better than the real SL/TP geometry* |
| per-symbol buy & hold | BTC +29.4 % (+$184.88) · ETH +28.9 % · USOIL +21.7 % · AUDNZD +2.3 % · USDJPY −0.7 % · EURGBP −1.3 % · GBPUSD −1.7 % · EURUSD −3.0 % · USTEC −2.9 % · **XAU −5.2 % (−$227.51)** · **XAG −12.6 % (−$410.60)** | mixed; the two metals the book trades most are the two worst |

Holding the same trades for the same time without stops gains **+0.115R per trade** over the
real stop/target geometry. That is the largest single effect in this study.

## 7. Required splits (A)

| scope | n | mean R | 95 % weekly-block CI |
|---|---|---|---|
| all | 603 | −0.1592 | [−0.4841, +0.1480] |
| ex-XAUUSDm | 553 | −0.1961 | [−0.4904, +0.0695] |
| ex-top-3 | 600 | −0.1822 | [−0.5069, +0.1300] |
| pre_Sep23 | 422 | −0.0581 | [−0.5288, +0.3212] |
| Sep23_Oct3 | 80 | −0.3068 | [−0.4394, −0.1080] |
| Oct4plus | 101 | **−0.4649** | [−1.0000, −0.4076] |

A − PLACEBO-1 reference = **−0.1872**; A − PLACEBO-2 reference = **−0.1063**.
Bootstrap: 9 ISO weeks, 5000 resamples. The two later eras are the only sub-samples whose
CI excludes zero, both negative.

### Per-symbol (n ≥ 10; none thin)

| symbol | n | mean R | WR | placebo ref |
|---|---|---|---|---|
| AUDNZDm | 82 | −0.0290 | 22.0 % | +0.2289 |
| BTCUSDm | 56 | **+0.3776** | 32.1 % | +0.2440 |
| ETHUSDm | 85 | −0.0816 | 21.2 % | +0.3745 |
| EURGBPm | 64 | −0.6240 | 9.4 % | −0.3437 |
| EURUSDm | 36 | −0.6614 | 8.3 % | −0.3493 |
| GBPUSDm | 31 | −0.7283 | 6.5 % | −0.2989 |
| USDJPYm | 53 | +0.1590 | 24.5 % | +0.0865 |
| USOILm | 66 | +0.0229 | 22.7 % | +0.1354 |
| USTECm | 28 | −0.6931 | 7.1 % | −0.0228 |
| XAGUSDm | 52 | −0.4708 | 11.5 % | −0.1189 |
| XAUUSDm | 50 | +0.2484 | 28.0 % | −0.2060 |

Real-minus-placebo-reference is positive on only **3 of 11** symbols — **XAUUSDm +0.454**,
**BTCUSDm +0.134**, **USDJPYm +0.073** — and negative on the other eight, worst on
**USTECm −0.670**, **ETHUSDm −0.456** and **GBPUSDm −0.429**. Descriptive only: 11
symbols, no multiplicity control, and every cell inherits the same fill asymmetry in §8,
so these per-symbol gaps are not comparable to the aggregate verdict.

## 8. Limits

- **Fill asymmetry (pre-declared, and decisive).** A pays the real fill; B/C get the M1
  open. Signed gap **+0.1740R mean / +0.1108R median**, 85.7 % of BUYs positive. It
  explains 93 % of the A−B gap. The pre-registered verdict is unaffected, but the *cause*
  of the shortfall is execution, not a demonstrably anti-predictive signal.
- **No spread model.** Bid bars only; the real fill already contains the ask, so A carries
  spread while B/C do not.
- **B/C are 2000 sets, not a sampling distribution** — p95 is an empirical percentile of
  2000 draws, so its own noise is roughly ±0.004R.
- **Weekly-block bootstrap has only 9 ISO weeks**, which is why the A CIs are wide
  (±0.3R) despite n=603.
- **D is a bar-level proxy**: indicators computed once over the full series rather than a
  trailing 1000-bar refit, entry at bar close, `max_positions=1` not applied (so 2839
  signals are not 2839 tradable trades). Signal counts are therefore an upper bound.
- **C's trend state** is the optimal-factor trend on the last closed M30 bar, not the
  forming bar the live bot evaluates.
- 2 A-sims and 1 C draw were unresolvable inside the 7-day cap and are marked at the cap
  close (A: 2 UNRES, included in the mean).
- Placebo draws within a set are independent draws with replacement; a set may therefore
  pick the same minute twice.

## 9. Not done

- No SELL-side analysis (29 trades excluded by design).
- No session-gate or `max_positions=1` counterfactual — not in the pre-registered design.
- No re-scoring of A at the minute's open to put it on the placebo's price basis. That
  would have been a re-cut after seeing the results, so it was **not** done; the fill gap
  is quantified instead.
- No parameter, gate or config change is proposed anywhere in this document.

## 10. Compliance / protocol notes

- **Deviation, disclosed:** a `--smoke` pass (3 placebo sets, no outputs written) ran
  **before** the hashes were printed, and — because of a bug in the smoke switch — it did
  **not** silence its output as `PREREG.md` note 11 said it would. It printed the A
  per-symbol table, the era split and part of the ablation table. **No pre-registered
  statistic was computed in it** (3 sets, not 2000) and **no design element was changed
  afterwards**; the PREREG file mtime (23:21:03) precedes the script's (23:28:37) and both
  precede the run. Hashing after the smoke was a sequencing error on my part.
- One real bug was found by that smoke pass and fixed **before** the run: this pandas
  returns a `datetime64[s]` index, so the fixed `/10**9` conversion collapsed all M30
  timestamps to 1 and every ablation config produced 0 signals. Fixed to a unit-safe
  conversion. No analysis result seen before the fix influenced the design.
- No file outside `research/w14_placebo/` was written. No MT5 import, no process touched.
