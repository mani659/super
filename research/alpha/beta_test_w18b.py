"""Spec A amendment W18b: the benchmark, actually risk-matched.

SPECS_W18b.md is the authority. The frozen B1 was declared "vol-matched by construction";
the run showed 3.3% realised vol against the strategy's 4.6%, because trend selection
concentrates the book. This scales B1 by a causal lagged ratio:

    k_t = vol60(S)_{t-1} / vol60(B1)_{t-1}, clipped to [0.25, 4.0]
    B1' = k_t * B1

Everything else is identical to beta_test.py, which is imported rather than copied so the
two runs cannot drift apart.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import financing  # noqa: E402
import stats  # noqa: E402
from beta_test import (  # noqa: E402
    PERIODS_D, PASS_FLAGS, book, era_alpha, flag, line, show, t_ind,
)

K_LO, K_HI = 0.25, 4.0


def vol60(daily_rets):
    return daily_rets.rolling(60).std() * np.sqrt(PERIODS_D)


def matched_benchmark(s, b):
    """B1 scaled to S's trailing vol, decided on t-1."""
    common = s.index.intersection(b.index)
    s, b = s.reindex(common), b.reindex(common)
    k = (vol60(s).shift(1) / vol60(b).shift(1)).clip(lower=K_LO, upper=K_HI)
    return b * k.reindex(b.index), k.dropna()


def main():
    daily = data.daily_panel()
    carry, dropped = financing.carry_map()
    print(f"panel: {daily.shape[0]} rows x {daily.shape[1]} assets | "
          f"{daily.index.min().date()} -> {daily.index.max().date()}")
    print(f"financing: {len(carry)} mapped, {len(dropped)} dropped "
          f"({', '.join(d[0] for d in dropped)})")
    print()

    s1, _ = book(daily, carry, cost_mult=1.0)
    b1, _ = book(daily, carry, side="long", cost_mult=1.0)
    print(f"baseline reproduction: S SR={stats.sharpe(s1, PERIODS_D):+.2f} (recorded +0.80)")
    if abs(stats.sharpe(s1, PERIODS_D) - 0.80) > 0.02:
        print("ABORT: does not reproduce the frozen candidate.")
        return 2

    b1p, k = matched_benchmark(s1, b1)
    print(f"risk multiplier: mean={k.mean():.2f} median={k.median():.2f} "
          f"min={k.min():.2f} max={k.max():.2f} (clip [{K_LO},{K_HI}])")
    at_bound = ((k <= K_LO + 1e-9) | (k >= K_HI - 1e-9)).mean()
    print(f"share of days at a clip bound: {at_bound * 100:.1f}%\n")

    line("=")
    print("1. ARMS (1x spread, real broker swap) - B1' is the risk-matched benchmark")
    line("=")
    show("S  long-only trend", s1, 12)
    show("B1  always-long (raw)", b1, 12)
    show("B1' always-long, risk-matched", b1p.dropna(), 12)
    s1d = stats.summarise("S", s1, PERIODS_D, n_trials=80)
    print(f"S DSR(N=80)={s1d['dsr']:.2f} "
          f"(N=12: {stats.summarise('S', s1, PERIODS_D, n_trials=12)['dsr']:.2f})")
    print(f"realised vol: S {s1.std() * np.sqrt(PERIODS_D) * 100:.1f}% | "
          f"B1' {b1p.dropna().std() * np.sqrt(PERIODS_D) * 100:.1f}%")
    print()

    common = s1.index.intersection(b1p.dropna().index)
    alpha1 = (s1.reindex(common) - b1p.reindex(common)).dropna()
    a_ann = float(alpha1.mean() * PERIODS_D)
    lo, hi = stats.block_bootstrap_mean_ci(alpha1, block=21, draws=4000, seed=7)
    t5 = t_ind(alpha1, 5)
    line("=")
    print("2. ALPHA vs B1'  (alpha_t = S - B1', daily)")
    line("=")
    print(f"  alpha'      = {a_ann * 100:+.2f}%/yr   95% CI "
          f"[{lo * 100:+.2f}%, {hi * 100:+.2f}%]   t-ind={t5:+.2f}   n={len(alpha1)}")
    print()

    s2, _ = book(daily, carry, cost_mult=2.0)
    b12, _ = book(daily, carry, side="long", cost_mult=2.0)
    b12p = (b12.reindex(k.index) * k).dropna()
    alpha2 = (s2.reindex(common) - b12p.reindex(common)).dropna()
    a2_ann = float(alpha2.mean() * PERIODS_D)
    lo2, hi2 = stats.block_bootstrap_mean_ci(alpha2, block=21, draws=4000, seed=7)
    t5_2 = t_ind(alpha2, 5)
    line("=")
    print("3. COST SENSITIVITY (2x spread on both arms, same k series)")
    line("=")
    print(f"  alpha'(2x)  = {a2_ann * 100:+.2f}%/yr   95% CI "
          f"[{lo2 * 100:+.2f}%, {hi2 * 100:+.2f}%]   t-ind={t5_2:+.2f}")
    print()

    line("=")
    print("4. ERA SPLIT (alpha' vs B1', %/yr)")
    line("=")
    eras = [("2000-2008", 2000, 2009), ("2009-2016", 2009, 2017), ("2017-end", 2017, 2100)]
    era_vals = []
    for name, lo_y, hi_y in eras:
        v, n = era_alpha(alpha1, lo_y, hi_y)
        era_vals.append(v)
        print(f"  {name:<10} alpha'={v * 100:>+6.2f}%/yr   n={n}")
    print()

    line("=")
    print("5. PBO over the same 12-cell grid (unchanged by the benchmark)")
    line("=")
    cols = {}
    for lb in (20, 60, 120, 250):
        for tg in (0.08, 0.10, 0.15):
            r, _ = book(daily, carry, lookback=lb, target=tg)
            cols[f"L{lb}_T{int(tg * 100)}"] = r
    grid = pd.DataFrame(cols).dropna()
    pbo, logit = stats.pbo_cscv(grid.values, n_blocks=14, periods=PERIODS_D)
    print(f"  PBO={pbo:.2f} | mean logit={logit:+.2f} | grid {grid.shape[0]}x{grid.shape[1]}")
    print()

    line("=")
    print("6. DECISION (SPECS_W18b.md - same seven conditions, harder benchmark)")
    line("=")
    mdd_s = stats.max_dd(s1.reindex(common))
    flag("1. alpha' > 0, CI excludes 0", a_ann > 0 and lo > 0,
         f"alpha'={a_ann * 100:+.2f}%/yr CI[{lo * 100:+.2f},{hi * 100:+.2f}]")
    flag("2. alpha'(2x) > 0, CI excludes 0", a2_ann > 0 and lo2 > 0,
         f"alpha'(2x)={a2_ann * 100:+.2f}%/yr CI[{lo2 * 100:+.2f},{hi2 * 100:+.2f}]")
    flag("3. t-ind(5d) > 2.0", t5 > 2.0, f"t-ind={t5:+.2f}")
    pos_eras = sum(1 for v in era_vals if np.isfinite(v) and v > 0)
    flag("4. positive in >=2 of 3 eras", pos_eras >= 2, f"{pos_eras}/3 positive")
    flag("5. DSR > 0.90 at N=80", s1d["dsr"] > 0.90, f"DSR(N=80)={s1d['dsr']:.2f}")
    flag("6. PBO < 0.50", pbo < 0.50, f"PBO={pbo:.2f}")
    flag("7. MDD within -25%", mdd_s > -0.25, f"MDD={mdd_s * 100:.1f}%")
    print()

    passed = all(ok for _, ok, _ in PASS_FLAGS)
    line("=")
    if passed:
        print("VERDICT: W18b PASSES - trend beats an equally-risky long basket.")
        print("Deployable path: 4 weeks shadow (D10), then demo at 0.25x. Nothing trades today.")
    else:
        fails = [n for n, ok, _ in PASS_FLAGS if not ok]
        print("VERDICT: W18b FAILS - the frozen pass was beta at lower risk. Family closed.")
        print(f"Failing conditions: {'; '.join(fails)}")
        print("No W18c. Move to P3 (Thu).")
    line("=")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
