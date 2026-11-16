# Spec BETA1b — the beta book measured the way it would actually be implemented

**Frozen:** 2026-11-16, **before** any return under the corrected construction is computed.
**Status of BETA1:** its *decision* stands (the book is implementable and worth building), but
its *measurement* is superseded for implementation purposes by this spec. Reason below.

---

## 1. The defect BETA1 did not catch

The 10-day shadow (built the same day) exposed a mismatch between the book that was measured and
the book the spec describes. Three separate construction artefacts, all in `beta_product.book()`
and inherited from `beta_test.book()`:

1. **Row-position shifts on a union calendar.** `panel.shift(1)/panel.shift(61)` moves each column
   by row, but the panel index is the union of all assets' dates (crypto trades weekends; FX does
   not). A non-crypto asset therefore had `NaN` at the shifted positions on ~20% of rows, and its
   weight was silently dropped for that day.
2. **A double shift.** `w = (sig*size).shift(1)` where `sig` was already computed from `t-1`.
   Harmless on a clean panel, but combined with (1) it widened the window in which a single missing
   row could delete an asset.
3. **Dividing by the number of *available* assets.** `net_i.mean(axis=1, skipna=True)` gives each
   surviving asset weight `1/N_active`, not `1/17`. When assets dropped out, the survivors were
   **levered up**, not left at their target size.

Measured effect: the "17-asset" book held on average **9.4 assets per day** and only **5.7 on
Mondays**; 42–60% of asset-days had no weight at all. So BETA1's **+3.74%/yr** was produced by a
randomly subsetted, silently relevered book — not by the book the spec describes. It is not a
conscious parameter change to correct this; it is a bug fix that must be re-measured before
anything is implemented.

## 2. The corrected rule (what the bot will actually do)

For each of the same **17 instruments** (universe unchanged from BETA1):

- Work on each asset's **own session series** (drop `NaN`; no forward-fill of prices).
- `r_t = c_t / c_{t-1} - 1`.
- `sigma_t` = annualised stdev of the **last 60 own-session returns**, requiring **>= 45** valid
  observations (holidays tolerated; no fabrication). Below that: no position.
- `s_t = 1` if `c_t / c_{t-60} > 1`, else `0` (long-only, 60 own sessions).
- `w_t = s_t * min(0.10 / sigma_t, 2.0)` — the **sub-book weight**, unchanged.
- **Position held on day `t` is `w` computed at the close of the previous session** (one-session
  lag; causal).
- **Portfolio contribution = sum over assets of `(w * r - cost - financing) / 17`.** The divisor
  is **fixed at 17**, never the number of available assets. If an asset has no data, the book is
  simply under-allocated that day; it is not relevered.
- `cost` = `|w_t - w_{t-1}| * spread_bps/1e4` on the day a weight changes.
- `financing` = `w * (-carry_side)/365` on **every calendar day held**, including weekends, using
  the real broker carry from `financing.carry_map()`.
- The daily series is a **calendar-day** series: returns land on session days, financing on every
  day. Annualisation: mean `x 365`, vol `x sqrt(365)`.

Unchanged from BETA1: universe, 60-session lookback, 10% per-asset vol target, cap 2.0,
long-only, real financing on every position, spread by asset class.

## 3. Arms

- **P** — the 17-instrument corrected book.
- **P-ex** — same, crypto removed (15 instruments), diagnostic only.

## 4. Decision conditions (identical to BETA1)

1. P net > 0 **and** the 95% block-bootstrap CI on the annualised mean excludes zero
   (block 21 on the daily series, 4000 draws, seed 7).
2. P MDD > **−25%**.
3. P net > 0 in **>= 2 of 3 eras** (E1 2001-11-13→2008-12-31, E2 2009-01-01→2016-12-31,
   E3 2017-01-01→2026-11-14).
4. P net > 0 at **2x spread**.
5. Label: if crypto > 50% of net P&L, the product is **CRYPTO-BETA** in every document and log
   line. (Expected: yes, and higher than BETA1's 81.5%, because the releveraging is gone.)
6. P-ex reported in full; no threshold.

## 5. Fail rule

If any of 1–4 fails, the beta product is **not implementable at this sizing**. The next decision
is then about **sizing and cost** — a smaller book, a different broker, or fewer instruments — not
another lookback, target, filter, or universe. In particular, **do not** re-introduce the
available-asset divisor to restore the higher number; that is the bug.

## 6. Trial accounting

Not an alpha trial; alpha comparisons remain **86, closed**. This is the **same** rule measured
with a corrected construction, not a second attempt at a failing one (BETA1 passed). Both numbers
stay in the record; neither can be deleted.

## 7. Forbidden

- Any parameter change (lookback, target, cap, min_periods, universe, eras).
- Forward-filling prices to make an asset "available".
- Re-running BETA1b on a different window or subset to improve it.
- Implementing anything before the corrected book passes and the shadow is rebuilt on it.
