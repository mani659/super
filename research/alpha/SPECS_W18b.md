# SPECS W18b — one amendment: make the benchmark actually risk-matched

**Written:** 2026-11-16, **after** the frozen Spec A run and **before** this amended run.
**Status:** frozen. Single change. No parameter, sample, cost or gate change.

---

## 1. Why this amendment exists (the frozen spec is not being edited)

`SPECS_W18.md` said benchmark B1 is "vol-matched by construction". The frozen run refuted
that, using its own output:

| arm | realised vol | return | SR |
|---|---|---|---|
| S — long-only trend | **4.6%** | +3.69%/yr | +0.80 |
| B1 — always long, same per-asset sizing | **3.3%** | +1.03%/yr | +0.31 |

Same 10% per-asset vol target does **not** mean the same portfolio vol. S holds only the
assets whose trend is positive, so the book is concentrated in fewer names; B1 spreads capital
across all 22 at every date and diversifies more. S therefore runs ~1.4× the benchmark's risk,
and the measured alpha (+2.68%/yr) partly prices that extra risk rather than skill.

The frozen test still stands as run: **all seven conditions passed**. But a pass whose stated
justification ("no risk difference") is false cannot be deployed. This amendment raises the
benchmark's risk to match, which makes the test **harder** — that direction is the only reason
this is admissible after seeing the result. Lowering a bar after a fail would not be.

## 2. The amendment (exactly one)

Benchmark **B1'** = B1 × `k_t`, where

    k_t = vol60(S)_{t-1} / vol60(B1')_{t-1}

- `vol60(x)` = rolling 60-day standard deviation of that arm's **daily portfolio returns**,
  annualised by `sqrt(252)`;
- **lagged one day** (`t-1`), so the scaling is decided before the return it applies to —
  no look-ahead, unlike B2's full-sample scalar;
- `k_t` clipped to **[0.25, 4.0]** to stop a degenerate early-sample ratio producing absurd
  leverage (the clip is declared now, not chosen from the result);
- financing and spread scale linearly with weights, so scaling the benchmark's returns is
  equivalent to holding it at that leverage;
- the **same `k` series** (computed from the 1× arms) is applied to the 2× cost comparison, so
  there is one scaling rule, not two.

Everything else is copied from `SPECS_W18.md` unchanged: universe, 60d lookback, 10% target,
60d vol window, cap 2.0, daily reweighting, real broker swap via `financing.py`, equal-weight
portfolio, block bootstrap (block=21, draws=4000, seed 7), t-ind on non-overlapping 5-day sums,
era split 2000–2008 / 2009–2016 / 2017–end, PBO on the same 12-cell grid, DSR at N=80.

## 3. Decision rule (unchanged, applied to alpha' = S − B1')

`alpha'` must satisfy **all seven** conditions from `SPECS_W18.md` §2: positive with a 95% CI
excluding zero at 1× and 2× spread, t-ind > 2.0, positive in ≥2 of 3 eras, DSR > 0.90 at N=80,
PBO < 0.50, MDD within −25%.

**If it fails, the trend family closes** — the frozen pass is then recorded as "beta at lower
risk", not as an edge. No further amendments. There is no W18c.

## 4. Reporting

Both runs go in `docs/V2_W18_TEST_2026-11-16.md`, frozen run first, amendment second, with the
verdict of each stated separately. If the two disagree, **the amendment is the deployable
answer** and the disagreement is the finding.

## 5. Changelog

| date | change |
|---|---|
| 2026-11-16 | created after the frozen run passed; single change is a causal, lagged, clipped risk-matching multiplier on the benchmark. Gate and discard conditions untouched. |
