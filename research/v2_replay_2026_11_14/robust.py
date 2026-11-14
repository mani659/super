"""Robustness grid for the only profitable arm: wide stop + no discretionary close."""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hcc import load, to_h4

SYMS = ["EURUSDm", "GBPUSDm", "USDJPYm", "EURGBPm", "AUDNZDm", "ETHUSDm",
        "XAUUSDm", "XAGUSDm", "USOILm", "BTCUSDm"]
ATR_LEN = 14


def prep(sym):
    h4 = to_h4(load(sym))
    tr = pd.concat([h4["high"] - h4["low"],
                    (h4["high"] - h4["close"].shift()).abs(),
                    (h4["low"] - h4["close"].shift()).abs()], axis=1).max(axis=1)
    h4["atr"] = tr.rolling(ATR_LEN).mean()
    h4["bear"] = h4["close"] < h4["open"]
    h4["bull"] = h4["close"] > h4["open"]
    h4["inv_bull"] = h4["bear"].shift(1) & h4["bull"]
    h4["inv_bear"] = h4["bull"].shift(1) & h4["bear"]
    return h4


def friction_map():
    g = pd.read_csv("logs/v2_risk_guard.csv")
    g = g[g.stop_dist_price > 0]
    return (g.groupby("symbol").cost_pct_of_stop.median() / 100.0).to_dict()


FR = friction_map()
DATA = {s: prep(s) for s in SYMS}


def run(mult, max_hold, use_fric=True, exclude_top=0.0, side_filter=0):
    rows = []
    for sym in SYMS:
        h4 = DATA[sym]
        o, c, hi, lo = h4["open"].values, h4["close"].values, h4["high"].values, h4["low"].values
        invb, invs, atr = h4["inv_bull"].values, h4["inv_bear"].values, h4["atr"].values
        n = len(h4)
        i = ATR_LEN + 2
        while i < n - 1:
            side = 1 if invb[i - 1] else (-1 if invs[i - 1] else 0)
            if side == 0 or not np.isfinite(atr[i - 1]):
                i += 1
                continue
            risk = mult * atr[i - 1]
            entry = o[i]
            sl = entry - side * risk
            px, jend = c[min(n - 1, i + max_hold - 1)], min(n - 1, i + max_hold - 1)
            for j in range(i, min(n, i + max_hold)):
                if (side == 1 and lo[j] <= sl) or (side == -1 and hi[j] >= sl):
                    px, jend = sl, j
                    break
            r = side * (px - entry) / risk
            if use_fric:
                r -= FR.get(sym, 0.0)
            if not side_filter or side == side_filter:
                rows.append({"sym": sym, "side": side, "r": r, "bars": jend - i})
            i = jend + 1
    d = pd.DataFrame(rows)
    if exclude_top:
        k = int(len(d) * exclude_top)
        d = d.sort_values("r").iloc[:-k] if k else d
    return d


def show(label, d):
    r = d.r
    w = r[r > 0].sum()
    l = -r[r <= 0].sum()
    t = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 1 else 0
    print(f"{label:<34} n={len(d):>4} mean {r.mean():+.3f}R  t={t:+5.1f}  "
          f"WR {(r > 0).mean() * 100:4.1f}%  PF {(w / l if l > 0 else float('inf')):4.2f}  "
          f"hold {d.bars.median():>3.0f}b  total {r.sum():>7.0f}R")


print("=== stop width (no discretionary close, max 240 bars) ===")
for mult in (1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.5):
    show(f"ATR x{mult}", run(mult, 240))

print("\n=== holding cap at ATR x2.5 ===")
for mh in (6, 12, 24, 42, 84, 168, 240, 480):
    show(f"max_hold {mh} bars ({mh * 4}h)", run(2.5, mh))

print("\n=== robustness of ATR x2.5 / 240 bars ===")
base = run(2.5, 240)
show("baseline", base)
show("gross (no friction)", run(2.5, 240, use_fric=False))
show("friction x2", run(2.5, 240, use_fric=False).assign(
    r=lambda x: run(2.5, 240, use_fric=False).r.values - 2 * np.array([FR.get(s, 0) for s in run(2.5, 240, use_fric=False).sym])))
show("drop best 1%", run(2.5, 240, exclude_top=0.01))
show("drop best 5%", run(2.5, 240, exclude_top=0.05))
show("LONG only", run(2.5, 240, side_filter=1))
show("SHORT only", run(2.5, 240, side_filter=-1))

print("\n=== per symbol (ATR x2.5 / 240 bars, friction-adjusted) ===")
for s in SYMS:
    show(s, base[base.sym == s])
