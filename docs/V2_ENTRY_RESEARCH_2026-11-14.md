# V2 entry research — 14 Nov 2026

Question: the retired CAB H4-inversion entry grossed **+0.011R** and netted **−0.016R**
(`docs/V2_REPLAY_2026-11-14.md`). Exits cannot create edge, so this pass asks a different
question: **is there any entry rule on this book with a positive, stable expectancy?**

**Verdict: no. Nothing passed.** One structural clue survived (regime dependence on
EURUSDm); it is recorded as a hypothesis for a forward shadow test, not as an edge.

Reproduce: `python research/v2_replay_2026_11_14/entry_research.py`
(depends on the cached `.hcc` bars from `hcc.py`; terminal cache read-only).

---

## 1. Method — fixed before the results were looked at

- **Bars:** H4 built from the terminal's M1 history, 2026-01-01 → 2026-11-13. Book =
  the four retained symbols (`EURUSDm`, `GBPUSDm`, `USDJPYm`, `ETHUSDm`).
- **Signal quality measured directly, with no exit engineering.** For a direction `d`
  at bar `t`: `r = d × (close[t+H] − close[t]) / ATR14[t]`, i.e. forward return in R
  units. This deliberately removes the thing that burned us last time — tuning an exit
  to fit a signal that has no direction.
- **Split:** IS = 1 Jan – 31 Aug, OOS = 1 Sep – 13 Nov. A rule must keep its sign *and*
  rough size out of sample to count.
- **Uncertainty, three ways,** because forward returns over `H` bars overlap and a naive
  t-stat counts one trend many times:
  1. naive t (all observations — shows how misleading overlap is),
  2. **`t_ind`**: t on a non-overlapping subsample (every H-th bar),
  3. **95% CI from a weekly-block bootstrap** (resample whole weeks, 600 draws).
- **Tail check:** mean after dropping the best 5% of outcomes. Every arm in the earlier
  replay failed this; it is applied here from the start.
- **Baseline drift** is printed next to every rule. In a trending sample a long-only
  filter "earns" the drift and looks like skill.

Six hypotheses, all economically motivated, none tuned:

| id | rule | horizon |
|---|---|---|
| P1 | H4 momentum: sign(EMA20 − EMA50) | 24 bars (4 days) |
| P2 | short-term reversal: 3-bar move > 2 ATR, fade it | 6 bars |
| P3 | Donchian-20 breakout on close | 12 bars |
| P3b | P3, only when ATR percentile < 50 (compression) | 12 bars |
| P4 | session: unconditional forward return by H4 slot | 12 bars |
| P5 | P1 conditioned on ATR-percentile tercile | 24 bars |
| P6 | cross-sectional: rank the 4 symbols by 20-bar return, long top / short bottom | 24 bars |

## 2. What the data says

### 2.1 The sample is a one-way market, and that dominates everything

Unconditional forward return, 24 bars, in ATR units:

| symbol | full year | IS (Jan–Aug) | OOS (Sep–Nov) |
|---|---|---|---|
| EURUSDm | −0.431 | −0.017 | **−1.841** |
| GBPUSDm | −0.060 | +0.132 | −0.718 |
| USDJPYm | −0.201 | −0.226 | −0.115 |
| ETHUSDm | −0.040 | +0.261 | −1.067 |

The OOS window is a broad decline (EURUSD 1.17 → 1.10). Any short-biased rule looks
brilliant there and any long-biased rule looks broken. This is why every P4 session cell
in OOS sits at −0.4 to −1.0 ATR regardless of symbol or hour: the session is not doing
anything, the window is.

### 2.2 Momentum has no stable sign — it is regime, not edge

P1, horizon 24:

| symbol | IS mean | IS drop-5% | OOS mean | OOS CI | OOS t_ind |
|---|---|---|---|---|---|
| EURUSDm | −0.340 | −0.787 | **+0.583** | [−0.841, +2.223] | +0.8 |
| GBPUSDm | −0.519 | −0.858 | +0.171 | [−1.097, +1.563] | −0.3 |
| USDJPYm | **−1.221** | −1.555 | **−0.756** | [−1.936, +0.200] | −0.9 |
| ETHUSDm | +0.063 | −0.678 | +0.164 | [−0.578, +1.036] | +0.7 |

A fixed trend rule lost steadily through the Jan–Aug range and made money in the Sep–Nov
trend. That is not an edge, it is a coin that lands on the regime it is currently in. The
naive t on USDJPY is −7.5 while `t_ind` is −1.3: **overlap inflates significance by
roughly 5×.** Every large t in this screen is of that kind.

### 2.3 Reversal, breakout, compression — all zero

P2 (reversal) and P3/P3b (breakout) produce means between −0.07 and +0.05 with confidence
intervals straddling zero on both sides of the split, and every drop-5% figure negative.
The only marginally notable cell is ETHUSDm breakout **losing** in OOS (−0.043,
CI [−0.084, −0.004], drop-5% −0.071) — a fade lead at best, `t_ind` +0.6, no.

### 2.4 The one lead: EURUSDm momentum in the high-volatility tercile

| window | mean | 95% CI | WR | drop-5% | n |
|---|---|---|---|---|---|
| IS (Jan–Aug) | +0.491 | [−0.307, +1.262] | 52.1% | **+0.249** | 213 |
| OOS (Sep–Nov) | **+1.252** | [−0.304, +2.591] | 64.8% | **+0.952** | 193 |

It is the only cell that is positive in both halves *and* survives the tail test. It is
also **not evidence**, for three reasons that must be stated plainly:

1. **`t_ind` = +1.0.** The 193 OOS observations are 4h bars with a 24-bar horizon — about
   **8–12 independent windows**. A t of 5.6 on overlapping data means nothing.
2. **The block bootstrap CI includes zero** ([−0.304, +2.591]).
3. **Selection.** This pass ran ~80 comparisons (7 rules × 4 symbols × 2 splits, plus 24
   session cells). Under the null the expected maximum |t| across 80 tests is ≈ 3.4, so a
   single standout is what noise yields — the same trap as the ATR × 1.0 arm.

The other P5 cells confirm the instability rather than an effect: GBPUSDm high-vol flips
−0.372 → +0.249, USDJPYm high-vol −0.328 → +0.046, ETHUSDm high-vol +0.187 → **−0.560**.

### 2.5 Cross-sectional momentum fails out of sample

P6: IS +0.100 (CI [−0.252, +0.505], WR 51.1%), OOS **−0.206** (CI [−0.619, +0.199],
WR 48.0%), drop-5% negative in both. Sign flip, no.

## 3. Conclusion

1. **At H4 on this book, there is no entry with a stable positive expectancy in 2026.**
   Not inversion, not momentum, not breakout, not reversal, not session, not
   cross-sectional. The zeros are not a rounding error; they are the result.
2. **The book's problem is not signal construction, it is that signal has no persistent
   sign at this frequency.** Trend works in trend and fails in range; the 2026 sample
   contains both and no fixed rule knows which one it is in.
3. **The only defensible next step is regime conditioning, tested forward.** "Trade
   momentum only when volatility is high" is the strongest surviving description, but it
   must be frozen as a rule and validated on data that has not been looked at — a
   shadow-forward week, not another grid.

## 4. What would make me believe a rule

Same gate as `docs/V2_OWNER_DECISION_2026-11-14.md`, plus the two lessons from this pass:

- forward returns in R units (no exit tuning until the signal is proven),
- `t_ind` on non-overlapping windows **and** a block-bootstrap CI that excludes zero,
- positive after dropping the best 5%,
- positive in a rolling walk-forward (fit 6 months, test the next 1–2), not one split,
- a **pre-registered** rule with a fixed parameter set — no neighbourhood search after
  the fact,
- ≥ 100 independent (non-overlapping) observations before it is called anything.

Until a rule clears that, the bot does not trade live. That is the owner-level decision,
and it is cheaper than another −$144 fortnight.
