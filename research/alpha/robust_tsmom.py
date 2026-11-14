"""Is the TSMOM result an edge, or is it long-crypto beta wearing a costume?

Four decompositions, all on the same 60-day / 10%-target configuration:

  1. ex-crypto        remove BTC/ETH, does the edge survive?
  2. per class        where does the P&L actually come from?
  3. long vs short    is the short leg additive or is it drag?
  4. beta / alpha     regress on SPX: is any of it equity beta?
  5. 3-year blocks    is the SR stable or is one era carrying it?
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import stats  # noqa: E402
from screen_tsmom import PERIODS_D, portfolio, tsmom  # noqa: E402


def show(label, rets, n_trials=12):
    d = stats.summarise(label, rets, PERIODS_D, n_trials=n_trials)
    print(f"{d['name']:<32} n={d['n']:>5} SR={d['sr']:>+5.2f} "
          f"[{d['lo']:>+5.2f},{d['hi']:>+5.2f}] t={d['t']:>+5.2f} "
          f"vol={d['vol_ann'] * 100:>4.1f}% mdd={d['mdd'] * 100:>6.1f}% DSR={d['dsr']:>4.2f}")
    return d


def main():
    daily = data.daily_panel()
    LB, TGT = 60, 0.10

    print("=" * 112)
    print("1. EX-CRYPTO — is it just BTC/ETH beta?")
    print("=" * 112)
    net_all, _, _ = tsmom(daily, LB, TGT)
    show("all 22 assets", portfolio(net_all))
    noc = [c for c in daily.columns if c not in ("BTC-USD", "ETH-USD")]
    net_nc, _, _ = tsmom(daily[noc], LB, TGT, universe=data.UNIVERSE)
    show("ex-crypto (20 assets)", portfolio(net_nc))
    only_c = ["BTC-USD", "ETH-USD"]
    net_c, _, _ = tsmom(daily[only_c], LB, TGT, universe=data.UNIVERSE)
    show("crypto only", portfolio(net_c))

    print("\n" + "=" * 112)
    print("2. PER ASSET CLASS — contribution of each sleeve")
    print("=" * 112)
    classes = {}
    for c in daily.columns:
        classes.setdefault(data.UNIVERSE.get(c, "fx"), []).append(c)
    contrib = {}
    for klass, cols in sorted(classes.items()):
        n_k, _, _ = tsmom(daily[cols], LB, TGT, universe=data.UNIVERSE)
        contrib[klass] = n_k.mean(axis=1, skipna=True)
        show(f"{klass:<8} ({len(cols)} assets)", contrib[klass].dropna())
    print("\nshare of total P&L by class:")
    tot = sum(v.fillna(0.0) for v in contrib.values())
    shares = {k: float(v.fillna(0.0).sum() / tot.sum()) for k, v in contrib.items()}
    for k, s in sorted(shares.items(), key=lambda x: -x[1]):
        print(f"  {k:<8} {s * 100:>6.1f}%")

    print("\n" + "=" * 112)
    print("3. LONG vs SHORT LEG — is the short side additive?")
    print("=" * 112)
    px = daily
    rets = px.pct_change()
    vol = rets.rolling(60).std() * np.sqrt(PERIODS_D)
    sig = np.sign(px.shift(1) / px.shift(1 + LB) - 1.0)
    w = (sig * (TGT / vol).clip(upper=2.0)).shift(1)
    gross = w * rets
    bruto = pd.DataFrame(np.tile(np.array([data.COST_BPS[data.UNIVERSE.get(c, "fx")] / 1e4
                                          for c in px.columns]), (len(px), 1)),
                         index=px.index, columns=px.columns)
    net = gross - (w - w.shift(1)).abs().fillna(0.0) * bruto
    show("long leg only", net.where(w > 0).mean(axis=1, skipna=True).dropna())
    show("short leg only", net.where(w < 0).mean(axis=1, skipna=True).dropna())

    print("\n" + "=" * 112)
    print("4. BETA TO EQUITIES — is it equity beta? (OLS on ^GSPC daily)")
    print("=" * 112)
    p = portfolio(net_all).dropna()
    spx = daily["^GSPC"].pct_change().reindex(p.index).fillna(0.0)
    X = np.column_stack([np.ones(len(spx)), spx.values])
    sol, *_ = np.linalg.lstsq(X, p.values, rcond=None)
    alpha_d, beta = float(sol[0]), float(sol[1])
    resid = p.values - X @ sol
    se_a = np.sqrt(np.sum(resid ** 2) / (len(p) - 2) * np.linalg.inv(X.T @ X)[0, 0])
    print(f"beta={beta:+.3f}  alpha={alpha_d * PERIODS_D * 100:+.2f}%/yr  "
          f"alpha t={alpha_d / se_a:+.2f}  corr={np.corrcoef(p.values, spx.values)[0, 1]:+.2f}")

    print("\n" + "=" * 112)
    print("5. STABILITY — Sharpe by 3-year block")
    print("=" * 112)
    for a in range(2002, 2026, 3):
        seg = p[(p.index.year >= a) & (p.index.year < a + 3)]
        if len(seg) > 200:
            print(f"  {a}-{a + 2}: SR={stats.sharpe(seg, PERIODS_D):>+5.2f}  "
                  f"ret={seg.mean() * PERIODS_D * 100:>+6.2f}%/yr  n={len(seg)}")

    print("\n" + "=" * 112)
    print("6. THE HONEST HEADLINE — 2x costs, ex-crypto, both halves")
    print("=" * 112)
    net2, _, _ = tsmom(daily[noc], LB, TGT, universe=data.UNIVERSE, cost_mult=2.0)
    p2 = portfolio(net2)
    show("ex-crypto, 2x costs", p2)
    mid = p2.index[len(p2) // 2]
    show(f"  first half  -> {mid.year}", p2[p2.index < mid])
    show(f"  second half -> {mid.year + 1}", p2[p2.index >= mid])


if __name__ == "__main__":
    main()
