"""Spec A of SPECS_W18.md: is long-only trend more than a vol-matched long basket?

Frozen spec: research/alpha/SPECS_W18.md. Do not change parameters here without writing
a new spec - the point of the freeze is that this file is not a search.

Arms (exactly two, no grid):
  S  = long-only trend, 22 assets, 60d lookback, 10% vol target, real broker swap, 1x cost
  B1 = always long, same universe/sizing/vol target/swap/cost (causal, vol-matched)

Endpoint: alpha_t = S_t - B1_t. PASS requires all seven conditions in the spec.
Also prints DSR at N=12 and N=80, the 12-cell PBO, the era split, and B2 (in-sample
vol-scaled buy-and-hold, descriptive only - it can never decide anything).

The first thing this prints is whether it reproduces the recorded baseline. If it does
not, the test is not testing the frozen candidate and it aborts.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import financing  # noqa: E402
import stats  # noqa: E402

PERIODS_D = 252
LOOKBACK, TARGET, VOL_WIN, CAP = 60, 0.10, 60, 2.0
SPEC_DSR_TRIALS = 80          # programme-wide comparison count (spec section 4)
GRID_LOOKBACKS = (20, 60, 120, 250)
GRID_TARGETS = (0.08, 0.10, 0.15)

PASS_FLAGS = []


def line(char="-", width=100):
    print(char * width)


def flag(name, ok, detail):
    PASS_FLAGS.append((name, bool(ok), detail))
    print(f"  [{'PASS' if ok else 'FAIL'}] {name:<34} {detail}")


def book(panel, carry, lookback=LOOKBACK, target=TARGET, vol_win=VOL_WIN, cap=CAP,
         side="trend", cost_mult=1.0):
    """Net daily portfolio returns and the weights that produced them.

    side="trend": sign of the 60d return (long-only: clipped at 0).
    side="long" : always long at the same vol-targeted size - benchmark B1.
    """
    rets = panel.pct_change()
    vol = rets.rolling(vol_win).std() * np.sqrt(PERIODS_D)
    size = (target / vol).clip(upper=cap)
    if side == "long":
        sig = pd.DataFrame(1.0, index=panel.index, columns=panel.columns)
    else:
        sig = np.sign(panel.shift(1) / panel.shift(1 + lookback) - 1.0)
    w = (sig * size).shift(1)
    if side == "trend":
        w = w.clip(lower=0.0)

    gross = w * rets
    spread = pd.Series([data.COST_BPS[data.UNIVERSE.get(c, "fx")] / 1e4
                        for c in panel.columns], index=panel.columns)
    turn = (w - w.shift(1)).abs().fillna(0.0)
    cost = turn * spread * cost_mult
    drag = financing.daily_drag(w, carry)
    net = (gross - cost - drag).mean(axis=1, skipna=True).dropna()
    return net, w


def t_ind(rets, k=5):
    """t-stat on non-overlapping k-period sums. Overlapping windows overstate t."""
    r = np.asarray(rets, dtype=float)
    r = r[np.isfinite(r)]
    n = len(r) // k * k
    if n < 2 * k:
        return float("nan")
    sums = r[:n].reshape(-1, k).sum(axis=1)
    return float(sums.mean() / (sums.std(ddof=1) / np.sqrt(len(sums))))


def era_alpha(alpha, lo, hi):
    seg = alpha[(alpha.index.year >= lo) & (alpha.index.year < hi)]
    if len(seg) < 200:
        return float("nan"), 0
    return float(seg.mean() * PERIODS_D), len(seg)


def show(name, rets, n_trials):
    d = stats.summarise(name, rets, PERIODS_D, n_trials=n_trials)
    print(f"{name:<30} n={d['n']:>5} SR={d['sr']:>+5.2f} "
          f"[{d['lo']:>+5.2f},{d['hi']:>+5.2f}] t={d['t']:>+5.2f} "
          f"ret={d['mean_bp'] * PERIODS_D / 100:>+6.2f}%/yr vol={d['vol_ann'] * 100:>4.1f}% "
          f"mdd={d['mdd'] * 100:>6.1f}% DSR{N_trials_label(n_trials)}={d['dsr']:>4.2f}")
    return d


def N_trials_label(n):
    return f"(N={n})"


def buy_and_hold(panel, carry, index):
    """B2: equal-capital buy-and-hold, weights drift, scaled to the strategy's full-sample
    vol. In-sample scaling by construction -> descriptive only."""
    px = panel.reindex(index).ffill().dropna(how="all")
    idx = px / px.iloc[0]
    total = idx.mean(axis=1, skipna=True)          # mean of equal-capital indices
    bh_ret = total.pct_change().dropna()
    w = idx.div(idx.sum(axis=1), axis=0).reindex(bh_ret.index)
    drag = financing.daily_drag(w, carry).mean(axis=1, skipna=True)
    return bh_ret - drag.reindex(bh_ret.index).fillna(0.0)


def main():
    daily = data.daily_panel()
    carry, dropped = financing.carry_map()
    print(f"panel: {daily.shape[0]} rows x {daily.shape[1]} assets | "
          f"{daily.index.min().date()} -> {daily.index.max().date()}")
    print(f"financing: {len(carry)} mapped assets, {len(dropped)} dropped as unit artefacts"
          + (f" ({', '.join(d[0] for d in dropped)})" if dropped else ""))
    print()

    # ---- 0. reproduce the recorded baseline before testing anything ----
    s1, w_s = book(daily, carry, cost_mult=1.0)
    b1, _ = book(daily, carry, side="long", cost_mult=1.0)
    base = stats.sharpe(s1, PERIODS_D)
    line("=")
    print(f"0. BASELINE CHECK  strategy SR={base:+.2f} (recorded +0.80)  "
          f"n={len(s1)}  {s1.index.min().date()} -> {s1.index.max().date()}")
    line("=")
    if abs(base - 0.80) > 0.02:
        print("ABORT: this does not reproduce the frozen candidate. The test would be "
              "measuring a different rule.")
        return 2
    print("   reproduced within 0.02 SR.\n")

    # ---- 1. the two arms ----
    line("=")
    print("1. ARMS (1x spread, real broker swap)")
    line("=")
    show("S  long-only trend", s1, 12)
    show("B1 always-long (vol-matched)", b1, 12)
    s1d = show("S  DSR at programme N=80", s1, SPEC_DSR_TRIALS)
    print()

    # ---- 2. alpha vs B1 ----
    common = s1.index.intersection(b1.index)
    alpha1 = (s1.reindex(common) - b1.reindex(common)).dropna()
    a_ann = float(alpha1.mean() * PERIODS_D)
    lo, hi = stats.block_bootstrap_mean_ci(alpha1, block=21, draws=4000, seed=7)
    t5 = t_ind(alpha1, 5)
    line("=")
    print("2. ALPHA vs B1  (alpha_t = S - B1, daily)")
    line("=")
    print(f"  alpha      = {a_ann * 100:+.2f}%/yr   95% CI "
          f"[{lo * 100:+.2f}%, {hi * 100:+.2f}%]   (block=21, draws=4000)")
    print(f"  t-ind (5d non-overlapping sums) = {t5:+.2f}   n={len(alpha1)}")
    print()

    # ---- 3. 2x spread on both arms ----
    s2, _ = book(daily, carry, cost_mult=2.0)
    b12, _ = book(daily, carry, side="long", cost_mult=2.0)
    alpha2 = (s2.reindex(common) - b12.reindex(common)).dropna()
    a2_ann = float(alpha2.mean() * PERIODS_D)
    lo2, hi2 = stats.block_bootstrap_mean_ci(alpha2, block=21, draws=4000, seed=7)
    t5_2 = t_ind(alpha2, 5)
    line("=")
    print("3. COST SENSITIVITY (2x spread on BOTH arms)")
    line("=")
    show("S  2x spread", s2, 12)
    show("B1 2x spread", b12, 12)
    print(f"  alpha(2x)  = {a2_ann * 100:+.2f}%/yr   95% CI "
          f"[{lo2 * 100:+.2f}%, {hi2 * 100:+.2f}%]   t-ind={t5_2:+.2f}")
    print()

    # ---- 4. era split ----
    line("=")
    print("4. ERA SPLIT (alpha, %/yr)")
    line("=")
    eras = [("2000-2008", 2000, 2009), ("2009-2016", 2009, 2017), ("2017-end", 2017, 2100)]
    era_vals = []
    for name, lo_y, hi_y in eras:
        v, n = era_alpha(alpha1, lo_y, hi_y)
        era_vals.append(v)
        print(f"  {name:<10} alpha={v * 100:>+6.2f}%/yr   n={n}")
    print()

    # ---- 5. PBO over the 12-cell long-only grid that produced the candidate ----
    line("=")
    print("5. PBO over the 12-cell long-only grid (4 lookbacks x 3 targets)")
    line("=")
    cols = {}
    for lb in GRID_LOOKBACKS:
        for tg in GRID_TARGETS:
            r, _ = book(daily, carry, lookback=lb, target=tg)
            cols[f"L{lb}_T{int(tg * 100)}"] = r
    grid = pd.DataFrame(cols).dropna()
    pbo, logit = stats.pbo_cscv(grid.values, n_blocks=14, periods=PERIODS_D)
    print(f"  grid {grid.shape[0]} x {grid.shape[1]} | PBO={pbo:.2f} | "
          f"mean logit={logit:+.2f}")
    for c in grid.columns:
        print(f"    {c:<10} SR={stats.sharpe(grid[c], PERIODS_D):>+5.2f}")
    print()

    # ---- 6. B2, descriptive only ----
    line("=")
    print("6. B2 buy-and-hold, vol-scaled on the whole sample (DESCRIPTIVE ONLY)")
    line("=")
    bh = buy_and_hold(daily, carry, common)
    k = float(s1.reindex(common).std() / bh.std())
    show("B2 raw", bh, 12)
    show("B2 vol-scaled (in-sample k)", bh * k, 12)
    print(f"  scaling k={k:.2f} chosen on the full sample; it can never make S pass.")
    print()

    # ---- 7. the frozen decision rule ----
    line("=")
    print("7. DECISION (SPECS_W18.md section 2 - thresholds frozen before the run)")
    line("=")
    mdd_s = stats.max_dd(s1.reindex(common))
    flag("1. alpha > 0, CI excludes 0", a_ann > 0 and lo > 0,
         f"alpha={a_ann * 100:+.2f}%/yr CI[{lo * 100:+.2f},{hi * 100:+.2f}]")
    flag("2. alpha(2x) > 0, CI excludes 0", a2_ann > 0 and lo2 > 0,
         f"alpha(2x)={a2_ann * 100:+.2f}%/yr CI[{lo2 * 100:+.2f},{hi2 * 100:+.2f}]")
    flag("3. t-ind(5d) > 2.0", t5 > 2.0, f"t-ind={t5:+.2f}")
    pos_eras = sum(1 for v in era_vals if np.isfinite(v) and v > 0)
    flag("4. positive in >=2 of 3 eras", pos_eras >= 2, f"{pos_eras}/3 positive")
    flag("5. DSR > 0.90 at N=80", s1d["dsr"] > 0.90,
         f"DSR(N=80)={s1d['dsr']:.2f}  (DSR(N=12)={stats.summarise('x', s1, PERIODS_D, n_trials=12)['dsr']:.2f})")
    flag("6. PBO < 0.50", pbo < 0.50, f"PBO={pbo:.2f}")
    flag("7. MDD within -25%", mdd_s > -0.25, f"MDD={mdd_s * 100:.1f}%")
    print()

    passed = all(ok for _, ok, _ in PASS_FLAGS)
    line("=")
    if passed:
        print("VERDICT: SPEC A PASSES - long-only trend beats a vol-matched long basket.")
        print("Next: 4 weeks shadow (D10), then demo at 0.25x. Nothing trades today.")
    else:
        fails = [name for name, ok, _ in PASS_FLAGS if not ok]
        print("VERDICT: SPEC A FAILS - the trend family is closed. It is beta.")
        print(f"Failing conditions: {'; '.join(fails)}")
        print("No re-parameterisation. Record it and move to P3 (Thu).")
    line("=")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
