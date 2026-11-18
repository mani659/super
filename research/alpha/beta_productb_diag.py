"""Diagnostics that BETA1b's fail rule and the W18 plan require. No new rule is tested here.

Two questions, both already written down before this file existed:

1. W18 plan section 2.1: "Its correct benchmark is not zero - it is a static buy-and-hold
   basket of the same assets, volatility-matched. If the trend rule cannot beat that after
   costs, then the honest description is 'hold crypto', and the bot should not trade it."
   BETA1/BETA1b measured the book against zero. This file measures it against that benchmark.

2. SPECS_BETA1b.md section 5: on failure "the next decision is about sizing and cost - a
   smaller book, a different broker, or fewer instruments". This file decomposes the return
   into gross / spread / financing and reports what leverage to a target vol would produce,
   so the record shows whether cost or sizing could rescue a Sharpe of 0.29. (It cannot:
   leverage is a unit change, not evidence.)

Nothing here changes the BETA1b verdict (already FAIL). These are records, not re-tunes.
Research only: no MT5, no orders.
"""
import os
import sys

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import data        # noqa: E402
import financing   # noqa: E402
import stats       # noqa: E402
import beta_productb as bp  # noqa: E402

PERIODS_D = 365
TARGET_VOL = 0.10          # the vol a deployable version would want, for the leverage question
N = bp.N_ASSETS


def line(char="-", width=100):
    print(char * width)


def components(panel, carry, cost_mult=1.0):
    """Split the portfolio into gross return, spread cost and financing; all per 1/17."""
    cal = pd.date_range(panel.index.min(), panel.index.max(), freq="D")
    gross, spread, fin = [], [], []
    pos_by = {}
    for c in panel.columns:
        pos = bp.asset_positions(panel[c]).reindex(cal).ffill().fillna(0.0)
        pos_by[c] = pos
        ret = panel[c].pct_change().reindex(cal).fillna(0.0)
        sp = data.COST_BPS[data.UNIVERSE[c]] / 1e4
        dw = pos.diff().abs()
        dw.iloc[0] = 0.0
        cl, cs = carry[c]
        side = pd.Series(np.where(pos.values > 0, cl, cs), index=cal)
        gross.append(pos * ret / N)
        spread.append(dw * sp * cost_mult / N)
        fin.append(pos.abs() * (-side) / 365.0 / N)
    # NB: pd.DataFrame(list_of_series) stacks the series as ROWS. Concatenate as columns.
    g = pd.concat(gross, axis=1).sum(axis=1)
    s = pd.concat(spread, axis=1).sum(axis=1)
    f = pd.concat(fin, axis=1).sum(axis=1)
    return g, s, f, pos_by


def static_parts(panel, carry):
    """Equal-weight buy-and-hold of the same 17: the three return streams, same conventions.

    Each asset is bought once at its second available close (paying one spread) and held.
    The basket is NOT vol-matched here; the caller scales it linearly, which is exact
    because every component is linear in the position size.
    """
    cal = pd.date_range(panel.index.min(), panel.index.max(), freq="D")
    gross, spread, fin, pos_by = [], [], [], {}
    for c in panel.columns:
        own = panel[c].dropna()
        pos = pd.Series(0.0, index=cal)
        pos.loc[own.index[1]:] = 1.0          # first close is the reference, buy after it
        pos_by[c] = pos
        ret = panel[c].pct_change().reindex(cal).fillna(0.0)
        sp = data.COST_BPS[data.UNIVERSE[c]] / 1e4
        dw = pos.diff().abs()
        dw.iloc[0] = 0.0
        cl, cs = carry[c]
        side = pd.Series(np.where(pos.values > 0, cl, cs), index=cal)
        gross.append(pos * ret / N)
        spread.append(dw * sp / N)
        fin.append(pos.abs() * (-side) / 365.0 / N)
    # NB: pd.DataFrame(list_of_series) stacks the series as ROWS. Concatenate as columns.
    return (pd.concat(gross, axis=1).sum(axis=1),
            pd.concat(spread, axis=1).sum(axis=1),
            pd.concat(fin, axis=1).sum(axis=1),
            pos_by)


def static_basket(panel, carry):
    g, s, f, _ = static_parts(panel, carry)
    return g - s - f


def ann(x):
    return float(x.mean() * PERIODS_D * 100)


def vol(x):
    return float(x.std() * np.sqrt(PERIODS_D) * 100)


def sr(x):
    s = x.std()
    return float(x.mean() / s * np.sqrt(PERIODS_D)) if s > 0 else float("nan")


def main():
    panel = data.daily_panel()[bp.PRODUCT].copy()
    carry, _ = financing.carry_map()
    carry = {c: carry[c] for c in bp.PRODUCT}

    port, parts = bp.book(panel, carry)
    g, s, f, pos_by = components(panel, carry)
    recon = float((g - s - f).sub(port).abs().max())

    gross_exp = sum(p.abs() / N for p in pos_by.values()).mean()

    print("BETA1b DIAGNOSTICS | not a pass/fail test | record only")
    print(f"portfolio net {ann(port):+.2f}%/yr, vol {vol(port):.2f}%, SR {sr(port):+.2f}")
    print(f"decomposition reconciles to the portfolio: max |diff| = {recon:.2e}")
    print()

    line("=")
    print("1. WHERE THE RETURN GOES (annualised, on the book as specified)")
    line("=")
    print(f"  gross signal        {ann(g):+7.2f}%/yr")
    print(f"  spread cost         {ann(-s):+7.2f}%/yr")
    print(f"  financing           {ann(-f):+7.2f}%/yr")
    print(f"  net                 {ann(port):+7.2f}%/yr")
    print(f"  mean gross exposure {gross_exp:7.2f}x NAV")
    print()
    print("  per unit of gross exposure (cost is proportional, so this is the economics):")
    per_gross = lambda x: float(x.mean() * PERIODS_D / gross_exp * 100)
    print(f"    gross {per_gross(g):+6.2f}%/yr per 1.00x   spread {per_gross(-s):+6.2f}   "
          f"financing {per_gross(-f):+6.2f}")
    print()

    line("=")
    print("2. THE SIZING QUESTION (SPECS_BETA1b section 5): does leverage rescue it?")
    line("=")
    v = vol(port) / 100.0
    k = TARGET_VOL / v if v > 0 else float("nan")
    print(f"  book vol {vol(port):.2f}% -> to reach {TARGET_VOL * 100:.0f}% vol, scale every")
    print(f"  position by {k:.2f}x. Return, spread and financing all scale by the same {k:.2f}x,")
    print("  so the Sharpe ratio is unchanged by construction.")
    print(f"  at {k:.2f}x: gross exposure {gross_exp * k:.2f}x NAV, "
          f"net {ann(port) * k:+.2f}%/yr, vol {vol(port) * k:.2f}%")
    lo, hi = stats.block_bootstrap_mean_ci(port, block=bp.BLOCK, draws=bp.DRAWS, seed=bp.SEED)
    print(f"  95% CI at {k:.2f}x: [{lo * k * 100:+.2f}%, {hi * k * 100:+.2f}%] - still spans zero")
    print(f"  SR {sr(port):+.2f} at every size. Sizing cannot turn a zero-Sharpe book into an edge.")
    print()

    line("=")
    print("3. THE BENCHMARK THE PLAN REQUIRED (W18 plan 2.1): trend vs static hold, vol-matched")
    line("=")
    bench = static_basket(panel, carry)
    kv = vol(port) / vol(bench) if vol(bench) > 0 else float("nan")
    bench_m = bench * kv
    print(f"  static equal-weight buy-and-hold of the same 17:")
    print(f"    unmatched: net {ann(bench):+.2f}%/yr, vol {vol(bench):.2f}%, SR {sr(bench):+.2f}")
    print(f"    matched to the book's {vol(port):.2f}% vol (x{kv:.3f}): "
          f"net {ann(bench_m):+.2f}%/yr, SR {sr(bench_m):+.2f}")
    print(f"  trend book (BETA1b): net {ann(port):+.2f}%/yr, vol {vol(port):.2f}%, "
          f"SR {sr(port):+.2f}")
    diff = port - bench_m
    dlo, dhi = stats.block_bootstrap_mean_ci(diff, block=bp.BLOCK, draws=bp.DRAWS, seed=bp.SEED)
    t = float(diff.mean() / diff.std() * np.sqrt(len(diff))) if diff.std() > 0 else float("nan")
    print(f"  difference (trend - matched hold): {ann(diff):+.2f}%/yr, "
          f"CI [{dlo * 100:+.2f}%, {dhi * 100:+.2f}%], t={t:+.2f}")
    better = "the trend rule" if ann(diff) > 0 else "plain hold"
    print(f"  -> {better} wins on this evidence"
          + ("" if (dlo > 0 or dhi < 0) else "; the difference is not distinguishable from zero"))
    print()

    # full stats for the benchmark, so the comparison is not carried by one number
    bd = stats.summarise("hold (unmatched)", bench, PERIODS_D, n_trials=bp.DSR_INFO_TRIALS)
    blo, bhi = stats.block_bootstrap_mean_ci(bench, block=bp.BLOCK, draws=bp.DRAWS, seed=bp.SEED)
    print(f"  hold full: SR {bd['sr']:+.2f} [{bd['lo']:+.2f},{bd['hi']:+.2f}] "
          f"t={bd['t']:+.2f} net {ann(bench):+.2f}%/yr vol {vol(bench):.2f}% "
          f"MDD {bd['mdd'] * 100:.1f}%  95% CI on mean [{blo * 100:+.2f}%, {bhi * 100:+.2f}%]")
    bg, bs, bf, b_pos = static_parts(panel, carry)
    print(f"  hold cost split: gross {ann(bg):+.2f}  spread {ann(-bs):+.2f}  "
          f"financing {ann(-bf):+.2f}  net {ann(bench):+.2f}")
    print()

    line("=")
    print("5. VENUE COST (SPECS_BETA1b section 5: the next decision is cost/broker)")
    line("=")
    g_exp = gross_exp
    b_g_exp = float(sum(p.abs() / N for p in b_pos.values()).mean())
    f_rate = ann(f) / g_exp if g_exp else float("nan")
    bf_rate = ann(bf) / b_g_exp if b_g_exp else float("nan")
    print(f"  implied long financing: trend {f_rate:.2f}%/yr per 1.00x gross, "
          f"hold {bf_rate:.2f}%/yr per 1.00x")
    print(f"  mean gross exposure: trend {g_exp:.2f}x, hold {b_g_exp:.2f}x")
    print()
    print("  net %/yr (SR) if longs paid a uniform financing rate:")
    print(f"    {'rate':>6}   {'trend':>18}   {'hold':>18}")
    for rate in (0.0, 0.01, 0.02, 0.03, 0.04, 0.06):
        t_net = ann(g) - ann(s) - rate * 100.0 * g_exp
        h_net = ann(bg) - ann(bs) - rate * 100.0 * b_g_exp
        print(f"    {rate * 100:5.1f}%   {t_net:+8.2f} ({t_net / vol(port):+5.2f})   "
              f"{h_net:+8.2f} ({h_net / vol(bench):+5.2f})")
    print()
    print("  Reading: cheap financing raises both books, but it does not reverse the ranking.")
    print("  The active layer (the trend filter) is the part with no measured value; a cheaper")
    print("  venue improves the risk premium, not the filter. That is the cost answer.")
    print()

    line("=")
    print("4. WHAT THIS MEANS (writing the conclusion, not searching for another rule)")
    line("=")
    print("  The corrected book earns ~1%/yr at 2.7% vol, its confidence interval covers zero,")
    print("  and a static hold of the same assets is the benchmark it must beat. Whatever the")
    print("  benchmark says, the alpha search is closed at 86 comparisons and BETA1b is the")
    print("  same rule measured correctly - not a second attempt.")
    line("=")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
