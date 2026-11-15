"""What does the broker's real financing do to the trend book?

The screen in screen_tsmom.py charged spread but NOT swap. On this account the
swap structure is one-sided: every long in the trending assets pays 4-9%/year
of notional, while the short side pays zero. At a 10% vol target the book runs
~0.6x gross, so that is a 3-6%/yr drag against a gross expectancy of ~4%/yr.

This script re-runs the same book with the broker's measured carry attached
and reports the difference. Symbols without a broker equivalent get zero carry,
which flatters the result - the real drag is larger, not smaller.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data  # noqa: E402
import stats  # noqa: E402

BROKER_CSV = os.path.join(os.path.dirname(os.path.abspath(__file__)), "broker_symbols.csv")

# panel asset -> broker symbol (Exness Standard)
MAP = {
    "BTC-USD": "BTCUSDm", "ETH-USD": "ETHUSDm",
    "GC=F": "XAUUSDm", "SI=F": "XAGUSDm", "HG=F": "XCUUSDm",
    "CL=F": "USOILm", "NG=F": "XNGUSDm",
    "^GSPC": "US500m", "^NDX": "USTECm", "^GDAXI": "DE30m",
    "^FTSE": "UK100m", "^N225": "JP225m",
    "EURUSD=X": "EURUSDm", "GBPUSD=X": "GBPUSDm", "USDJPY=X": "USDJPYm",
    "AUDUSD=X": "AUDUSDm", "USDCAD=X": "USDCADm", "USDCHF=X": "USDCHFm",
    "DX-Y.NYB": "DXYm",
}


def load_carry(max_abs=0.30):
    """Annual carry per panel asset. Anything beyond +/-30%/yr is treated as a
    unit/quote artefact (nat gas and oil shorts come back at -206% and -72%
    with this broker's point convention) and dropped rather than silently
    shaping the result."""
    b = pd.read_csv(BROKER_CSV).set_index("symbol")
    out, dropped = {}, []
    for panel_sym, broker_sym in MAP.items():
        if broker_sym not in b.index:
            continue
        cl = float(b.loc[broker_sym, "carry_long_ann"])
        cs = float(b.loc[broker_sym, "carry_short_ann"])
        if abs(cl) > max_abs or abs(cs) > max_abs:
            dropped.append((panel_sym, cl, cs))
            continue
        out[panel_sym] = (cl, cs)
    if dropped:
        print("dropped as implausible (unit artefact):")
        for k, cl, cs in dropped:
            print(f"  {k:<10} L={cl * 100:>+9.2f}%  S={cs * 100:>+9.2f}%")
    return out


def run(panel, carry, lookback, target=0.10, vol_win=60, cap=2.0,
        use_swap=True, cost_mult=1.0, periods=252, side="both"):
    """side: 'both' | 'long' | 'short'.

    The legs are separated because this broker taxes them differently: longs pay
    4-9%/yr on the trending assets, shorts pay zero. A book whose P&L comes from
    the long leg is not the same strategy after financing as before it.
    """
    rets = panel.pct_change()
    vol = rets.rolling(vol_win).std() * np.sqrt(periods)
    sig = np.sign(panel.shift(1) / panel.shift(1 + lookback) - 1.0)
    w = (sig * (target / vol).clip(upper=cap)).shift(1)
    if side == "long":
        w = w.clip(lower=0.0)
    elif side == "short":
        w = w.clip(upper=0.0)

    gross = w * rets
    spread = pd.Series([data.COST_BPS[data.UNIVERSE.get(c, "fx")] / 1e4
                        for c in panel.columns], index=panel.columns)
    turn = (w - w.shift(1)).abs().fillna(0.0)
    cost = turn * spread * cost_mult

    if use_swap:
        cl = pd.Series({c: (carry.get(c, (0.0, 0.0))[0]) for c in panel.columns})
        cs = pd.Series({c: (carry.get(c, (0.0, 0.0))[1]) for c in panel.columns})
        # carry is negative when it is a charge; cost = -carry on the held side
        drag = (w.clip(lower=0) * (-cl) + (-w.clip(upper=0)) * (-cs)) / 365.0
    else:
        drag = 0.0

    net = (gross - cost - drag).mean(axis=1, skipna=True).dropna()
    return net, w


def show(label, r, periods=252):
    d = stats.summarise(label, r, periods, n_trials=12)
    print(f"{d['name']:<40} SR={d['sr']:>+5.2f} [{d['lo']:>+5.2f},{d['hi']:>+5.2f}] "
          f"t={d['t']:>+5.2f} ret={d['mean_bp'] * periods / 100:>+6.2f}%/yr "
          f"vol={d['vol_ann'] * 100:>4.1f}% mdd={d['mdd'] * 100:>6.1f}% DSR={d['dsr']:>4.2f}")
    return d


def main():
    daily = data.daily_panel()
    carry = load_carry()
    print("broker carry (annual % of notional, long / short):")
    for k, (cl, cs) in sorted(carry.items(), key=lambda kv: kv[1][0]):
        print(f"  {k:<10} {cl * 100:>+7.2f}% / {cs * 100:>+7.2f}%")

    noc = [c for c in daily.columns if c not in ("BTC-USD", "ETH-USD")]

    for label, panel in (("all 22 assets", daily), ("ex-crypto (20)", daily[noc])):
        print(f"\n{'=' * 104}\n{label}, L=60d, target 10%\n{'=' * 104}")
        no_swap, _ = run(panel, carry, 60, use_swap=False)
        with_swap, w = run(panel, carry, 60, use_swap=True)
        show("  spread only (previous screen)", no_swap)
        show("  spread + real broker swap", with_swap)
        show("  spread + swap, 2x costs", run(panel, carry, 60, use_swap=True,
                                             cost_mult=2.0)[0])
        # gross exposure actually carried
        print(f"  mean gross exposure: {w.abs().mean().mean():.2f}x | "
              f"mean share of time long: {(w > 0).sum().sum() / (w.notna().sum().sum()):.0%}")

    print(f"\n{'=' * 104}\nLONG-ONLY vs SHORT-ONLY, financing charged on the side that pays it\n{'=' * 104}")
    for label, panel in (("all 22 assets", daily), ("ex-crypto (20)", daily[noc])):
        print(f"\n{label}, L=60d, target 10%")
        show("  long-only, spread only", run(panel, carry, 60, use_swap=False,
                                            side="long")[0])
        show("  long-only, + real swap", run(panel, carry, 60, side="long")[0])
        show("  long-only, + swap, 2x cost", run(panel, carry, 60, cost_mult=2.0,
                                                side="long")[0])
        show("  short-only, + real swap", run(panel, carry, 60, side="short")[0])

    print(f"\n{'=' * 104}\nCOST BUDGET at 10% target, 60d lookback (all 22)\n{'=' * 104}")
    no_swap, w = run(daily, carry, 60, use_swap=False)
    with_swap, _ = run(daily, carry, 60, use_swap=True)
    drag = (no_swap.values - with_swap.values).mean() * 252 * 100
    print(f"  gross return before swap : {no_swap.mean() * 252 * 100:+.2f}%/yr")
    print(f"  gross return after swap  : {with_swap.mean() * 252 * 100:+.2f}%/yr")
    print(f"  financing drag           : {drag:+.2f}%/yr")
    print(f"  share of gross eaten     : {drag / (no_swap.mean() * 252 * 100):.0%}")


if __name__ == "__main__":
    main()
