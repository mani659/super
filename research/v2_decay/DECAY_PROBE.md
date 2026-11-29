# V2 DECAYING_TIMEOUT probe — is the decay exit the profit source?

**Window:** trades CLOSED 2026-10-19 00:00 – 2026-10-23 23:59:59 **true UTC** (W14).
**Sources:** `v2/ReportHistory-474228887.html` (true UTC), `v2_trade_ledger.jsonl`,
`v2_exit_ledger.csv`, `logs/supertrend_<SYM>.log` (V1 runner, wall clock UTC+3).
**Author:** V2 technical owner. Read-only analysis. No MT5 call, no order, no restart.

---

## Answer first

**The DECAYING_TIMEOUT cohort is not a proven profit source.** It is +$37.47 on 34
closes, but the 95% CI on its mean is **[−0.54, +2.87] $/trade — it includes zero**,
and with the 3 best trades removed it is **+$0.034/trade**. Third, holding the same
trades instead of exiting at decay is **statistically indistinguishable** from
exiting: mean delta **[−0.14R, t = −0.86]**.

So: the exits behaved *sensibly* (they cut 13 trades that were about to be stopped),
but they are not where the week's money came from, and raising
`decaying_tolerance_bars` is a coin flip worth about ±$0.05/trade, not a lever.

---

## 0. Findings that change how this must be read

### 0.1 `decaying_tolerance_bars` was decorative in both books — FIXED

`config/config.json` has carried `"decaying_tolerance_bars": 3` for **XAUUSDm** and
**BTCUSDm** since Sep 23. **Neither runner ever read it.**

| book | where the value comes from | effective value |
|---|---|---|
| V1 | `core/supertrend_bot.py:247` dataclass default | **3** (all symbols) |
| V2 | `v2/bots/supertrend_bot.py:62` dataclass default | **1** (all symbols) |

`v2_unified_runner.py` built `SuperTrendConfig` without that argument, so V2 ran 1
everywhere — including gold and BTC, where the config file says 3. The W14 review's
"V1 runs 3, V2 runs 1" (§2c) was right about the *values* but wrong about the
*cause*: it looked like a configured per-symbol difference and was in fact two
different dataclass defaults, with the config key inert on both sides.

Shipped in this change: `st_decaying_tolerance_bars` is now wired (V2-scoped prefix,
same convention as `st_sl_multiplier`) and logged as `decay_tol=` in
`ST_CONFIG_EFFECTIVE`. **Nothing sets the key yet, so runtime behaviour is
unchanged** — the parameter is now real, observable and testable instead of silently
inert.

### 0.2 A clock error I made and corrected — disclosed

My first pass compared report close times (UTC) against the ST log timestamps
**without** the +3 h wall-clock conversion. That produced a spurious result:
"holding would have cost −0.94R/trade, stop hit in 28/34". With the correct clock
the same test gives **−0.14R and 13/34**. The inflated version would have looked like
a strong argument for the exit; it was an artefact. Both validations now sit in the
output:

- `v2_exit_ledger.csv` `CloseTime` − report `close_utc`, **n = 148/148: exactly
  +3.000 h** (min +2.999, max +3.000).
- Offset sweep of log price vs report close price over the 34 decay closes:
  **+3 h → error 0.000189**, versus 0.006012 at +0 h (a 30× minimum).

Everything below is on the corrected clock.

---

## 1. Cohort shape (W14)

| metric | value |
|---|---|
| n (of 59 ST closes that week) | 34 |
| net | **+$37.47** |
| mean net $/trade | **+1.102** |
| 95% bootstrap CI (10,000, seed 20261024) | **[−0.536, +2.869]** |
| WR | 50.0% |
| net excluding top-3 | **+$1.04** → **+$0.034/trade** |
| side | **BUY 33 / SELL 1** |
| symbols | USOILm 9, AUDNZDm 6, XAGUSDm 5, BTCUSDm 4, GBPUSDm 3, ETHUSDm 3, XAUUSDm 2, EURUSDm 1, USDJPYm 1 |
| hold hours | min 1.00, median 1.12, max 4.71; **74% in 0.95–1.30 h** |
| realized R | mean +0.194, median +0.040, min −0.67, max +1.92 |

Two things to notice. The hold-time cluster at ~1.1 h is the mechanical fingerprint of
`tolerance=1` on M30 (two decaying bars, then exit) — that is the setting actually in
force, per §0.1. And **33 of 34 are BUY**: this cohort is a one-sided sample, so it
carries no directional evidence in either direction.

## 2. Counterfactual — same trades, held instead of exited

Price path rebuilt from the ST per-symbol logs, +3 h corrected, R basis
`|entry − initial_sl|` from `v2_trade_ledger.jsonl`.

| horizon | mean R held | delta vs realized | hold better on | t |
|---|---|---|---|---|
| exit (realized) | +0.193 | — | — | — |
| +30 m MTM | +0.233 | **+0.040** | 18/34 | +0.42 |
| +1 h MTM | +0.111 | **−0.082** | 16/34 | −0.76 |
| +2 h MTM | +0.056 | −0.137 | 13/34 | −0.92 |
| +4 h MTM | +0.039 | −0.154 | 13/34 | −0.85 |
| hold to original SL / +4 h | +0.049 | **−0.144** | 12/34 | **−0.86** |

**None of these is significant.** The trade-off is visible only when split:

| sub-population | n | realized R | held R | delta |
|---|---|---|---|---|
| original stop would have been hit < 4 h | 13 | −0.079 | −1.000 | **−0.921** |
| stop not hit < 4 h | 21 | +0.361 | +0.699 | **+0.338** |

So the exit *is* doing a job — it removes 13 trades that were about to be stopped,
saving ~0.92R each — but it also surrenders ~0.34R on the 21 that kept running, and
the two effects cancel. The sign of the net (−0.14R) is protective; the magnitude is
inside noise.

### 2.1 This is also the answer for tolerance 2 and 3

The counter is gated on distinct M30 bars, so one more tolerance unit = ~30 more
minutes of hold. The +30 m row is therefore the tolerance-2 estimate (**+0.040R**)
and the +1 h row the tolerance-3 estimate (**−0.082R**). Raising the tolerance moves
the result by about **±$0.05/trade** — against a cohort whose own sd is $4.95.

The realistic caveat in both directions: while DECAYING, the bot keeps tightening SL
to the SuperTrend line each bar, so a larger tolerance rarely gets the full extra
MTM — it usually gets stopped at the trailing line, close to the exit price. That
pulls both estimates toward zero. It does not change the conclusion.

## 3. Per-day (is this one day or a behaviour?)

| close day UTC | n | net |
|---|---|---|
| 2026-10-19 | 8 | −24.78 |
| 2026-10-20 | 6 | +23.11 |
| 2026-10-21 | 9 | +9.84 |
| 2026-10-22 | 5 | +19.60 |
| 2026-10-23 | 6 | +9.70 |

Five days, all active, no single-day dependence — but the −24.78 on Monday is
largest-magnitude day in the cohort, i.e. one day of the five the cohort lost money.

## 4. The rest of the ST book, same week

| | n | net | mean | WR |
|---|---|---|---|---|
| decay-exited | 34 | +37.47 | +1.102 | 50.0% |
| not decay-exited | 25 | **−53.10** | **−2.124** | **4.0%** |
| **ST total** | **59** | **−15.63** | **−0.265** | — |

**This is the finding that matters more than the decay parameter.** 25 ST closes
never reached a decay bar at all; 24 of them went to the broker stop and one to DEAD.
The decay cohort looks good mainly *because reaching decay at all is a selection
filter for trades that survived their first hour* — not because the exit manufactures
alpha. A parameter that only touches the 34 cannot fix the 25.

---

## 5. What this does not establish

- n = 34, one week, one account, **33 BUY / 1 SELL** — no directional inference.
- Counterfactuals are mark-to-market on a 30 s log price series, not on executable
  fills; spread and slippage are not modelled, and they matter most on the tightest
  stops (AUDNZDm risk $0.54).
- The price path is V1's logged cycle price under a validated +3 h correction, not
  M30 history from the terminal (terminal was closed for the weekend). The offset is
  proven (§0.2), the price *identity* is inferred.
- Log-derived, not broker-derived: `[INFERRED]` where the two disagree on tick
  placement.

## 5.1 Why this probe is trustworthy at all

It rests on `v2_exit_ledger.csv` being complete for ST, and it is: **59 of 59** W14 ST
closes are in the ledger (Ghost 6/6; CAB only 2 of 77). Had the gap been on the ST
side, this analysis would have been impossible rather than merely imprecise.

## 6. Reproduction

```
python research/v2_w14/probe_decay.py --from 2026-10-19 --to 2026-10-24
```
Output: `research/v2_w14/raw/probe_decay_20261019_20261023.txt`.
Same command with a new window re-runs the whole probe for W15.
