"""First honest test of the two edges that survive decades of out-of-sample
work everywhere they have been studied: time-series momentum (trend) and
cross-sectional momentum, both with volatility targeting.

This is not a search for a magic parameter. It is a calibration exercise: if
these families show nothing on 25 years and 22 assets, the prior for
"a retail H4 pattern on 4 symbols" should be very low, and we stop looking
there. If they do show something, that becomes the base of the book and the
work moves to execution and portfolio construction.

Costs are charged on turnover, per asset class (see data.COST_BPS).
Every result is reported with a deflated Sharpe (N trials) and a PBO, so the
best cell cannot masquerade as an edge.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import stats  # noqa: E402

LOOKBACKS = [20, 60, 120, 250]
VOL_TARGETS = [0.08, 0.10, 0.15]
VOL_WIN = 60
CAP = 2.0
PERIODS_D = 252
PERIODS_4H = 6 * 365


def cost_vector(cols, universe):
    return np.array([data.COST_BPS[universe.get(c, "fx")] for c in cols])


def tsmom(panel, lookback, target=0.10, vol_win=VOL_WIN, cap=CAP,
          vol_target=True, universe=data.UNIVERSE, periods=PERIODS_D,
          start=None, end=None, cost_mult=1.0):
    """Volatility-targeted time-series momentum. Returns (net, gross, turnover)."""
    px = panel
    if start:
        px = px.loc[start:]
    if end:
        px = px.loc[:end]
    rets = px.pct_change()
    vol = rets.rolling(vol_win).std() * np.sqrt(periods)
    sig = np.sign(px.shift(1) / px.shift(1 + lookback) - 1.0)

    if vol_target:
        size = (target / vol).clip(upper=cap)
    else:
        size = pd.DataFrame(0.05, index=px.index, columns=px.columns)
    w = (sig * size).shift(1)                      # decided on t-1, held over t
    gross = w * rets
    turn = (w - w.shift(1)).abs().fillna(0.0)
    cp = pd.DataFrame(np.tile(cost_mult * cost_vector(px.columns, universe) / 1e4,
                              (len(px), 1)), index=px.index, columns=px.columns)
    net = gross - turn * cp
    return net, gross, turn


def portfolio(net):
    """Equal weight across the assets available on each date."""
    p = net.mean(axis=1, skipna=True)
    return p.dropna()


def csmom(panel, lookback=60, rebal="W-FRI", target=0.10, vol_win=VOL_WIN,
          periods=PERIODS_D, universe=data.UNIVERSE):
    rets = panel.pct_change()
    vol = rets.rolling(vol_win).std() * np.sqrt(periods)
    score = panel.shift(1) / panel.shift(1 + lookback) - 1.0
    rank = score.rank(axis=1, pct=True)
    sig = pd.Series(0.0, index=panel.index)
    raw = pd.DataFrame(np.nan, index=panel.index, columns=panel.columns)
    raw = raw.mask(rank >= 2 / 3, 1.0).mask(rank <= 1 / 3, -1.0).fillna(0.0)
    # hold each cross-sectional position until the next rebalance date
    marks = pd.Series(False, index=panel.index)
    rebal_dates = panel.resample(rebal).last().index.intersection(panel.index)
    marks.loc[rebal_dates] = True
    holds = raw.where(marks).ffill().fillna(0.0)
    w = (holds * (target / vol).clip(upper=CAP)).shift(1)
    gross = w * rets
    turn = (w - w.shift(1)).abs().fillna(0.0)
    cp = pd.DataFrame(np.tile(cost_vector(panel.columns, universe) / 1e4,
                              (len(panel), 1)), index=panel.index, columns=panel.columns)
    net = gross - turn * cp
    return net.mean(axis=1, skipna=True).dropna(), gross.mean(axis=1, skipna=True).dropna()


def fmt(d, extra=""):
    return (f"{d['name']:<34} n={d['n']:>5} SR={d['sr']:>+5.2f} "
            f"[{d['lo']:>+5.2f},{d['hi']:>+5.2f}] t={d['t']:>+5.2f} "
            f"vol={d['vol_ann'] * 100:>4.1f}% mdd={d['mdd'] * 100:>6.1f}% "
            f"DSR={d['dsr']:>4.2f} {extra}")


def main():
    print("loading panels...")
    daily = data.daily_panel()
    crypto = data.crypto_panel("4h")

    # ── 1. daily cross-asset TSMOM, grid of 12 ────────────────────────────
    print("\n" + "=" * 118)
    print("DAILY CROSS-ASSET TIME-SERIES MOMENTUM, 22 assets, 2002-2026 "
          "(costs on turnover)")
    print("=" * 118)
    rows, nets, net_map = [], {}, {}
    for lb in LOOKBACKS:
        for tgt in VOL_TARGETS:
            net, gross, turn = tsmom(daily, lb, tgt)
            p = portfolio(net)
            nets[(lb, tgt, "vt")] = p
            d = stats.summarise(f"TSMOM L={lb:>3}d target={tgt:.0%}", p,
                                periods=PERIODS_D, n_trials=12)
            rows.append(d)
            print(fmt(d, f"turn={turn.mean().mean() * 100:>4.1f}%/d"))
    # un-vol-targeted control at the same lookbacks
    for lb in LOOKBACKS:
        net, gross, turn = tsmom(daily, lb, vol_target=False)
        p = portfolio(net)
        d = stats.summarise(f"TSMOM L={lb}d no-voltarget", p, periods=PERIODS_D,
                            n_trials=16)
        print(fmt(d, f"turn={turn.mean().mean() * 100:>4.1f}%/d"))

    # PBO across the 12 vol-targeted configs
    M = pd.concat(nets, axis=1).dropna()
    pbo, logit = stats.pbo_cscv(M.values, n_blocks=14, periods=PERIODS_D)
    best = max(rows, key=lambda r: r["sr"])
    print(f"\nPBO across the 12 configs: {pbo:.0%}  (0.5 = no information, "
          f">0.5 = IS winner is usually a loser OOS)")
    print(f"best config: {best['name']}  SR={best['sr']:.2f}  "
          f"deflated Sharpe (N=12)={best['dsr']:.2f}")

    # cost sensitivity on the chosen config: gross, base, 2x, 4x
    print("\ncost sensitivity, TSMOM L=60d target=10%:")
    for mult, tag in ((0.0, "gross"), (1.0, "base costs"), (2.0, "2x"), (4.0, "4x")):
        net, gross, turn = tsmom(daily, 60, 0.10, cost_mult=mult)
        p = portfolio(net)
        d = stats.summarise(f"  {tag}", p, PERIODS_D, n_trials=12)
        print(fmt(d))

    # ── 2. subsample stability ────────────────────────────────────────────
    print("\n" + "=" * 118)
    print("STABILITY: the best 4 configurations, split into two halves")
    print("=" * 118)
    for lb in (60, 120, 250):
        for tgt in (0.10,):
            p = nets[(lb, tgt, "vt")]
            mid = p.index[len(p) // 2]
            a = stats.summarise(f"L={lb} {tgt:.0%} 2002-{mid.year}", p[p.index < mid],
                                PERIODS_D, n_trials=12)
            b = stats.summarise(f"L={lb} {tgt:.0%} {mid.year}-2026", p[p.index >= mid],
                                PERIODS_D, n_trials=12)
            print(fmt(a))
            print(fmt(b))

    # ── 3. cross-sectional momentum ───────────────────────────────────────
    print("\n" + "=" * 118)
    print("CROSS-SECTIONAL MOMENTUM, daily, weekly rebalance, long top third / "
          "short bottom third")
    print("=" * 118)
    for lb in (20, 60, 120, 250):
        n, g = csmom(daily, lb)
        d = stats.summarise(f"CSMOM L={lb}d", n, PERIODS_D, n_trials=20)
        print(fmt(d, f"gross SR={stats.sharpe(g, PERIODS_D):>+5.2f}"))

    # ── 4. benchmarks ─────────────────────────────────────────────────────
    print("\n" + "=" * 118)
    print("BENCHMARKS")
    print("=" * 118)
    for sym in ("^GSPC", "BTC-USD", "GC=F"):
        r = daily[sym].pct_change().dropna()
        print(fmt(stats.summarise(f"buy&hold {sym}", r, PERIODS_D)))

    # ── 5. crypto 4h ──────────────────────────────────────────────────────
    print("\n" + "=" * 118)
    print("CRYPTO 4h TIME-SERIES MOMENTUM, 10 pairs, 2018-2026, 10bp/side")
    print("=" * 118)
    for lb in (6, 42, 180, 720):
        net, gross, turn = tsmom(crypto, lb, 0.10, vol_win=42,
                                 universe={c: "crypto" for c in crypto.columns},
                                 periods=PERIODS_4H)
        p = portfolio(net)
        d = stats.summarise(f"4h TSMOM L={lb} bars ({lb * 4}h)", p,
                            periods=PERIODS_4H, n_trials=24)
        print(fmt(d, f"turn={turn.mean().mean() * 100:>4.1f}%/bar"))


if __name__ == "__main__":
    main()
