"""Tail-dependence check on the tightest-stop arm (highest t-stat in the grid)."""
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


g = pd.read_csv("logs/v2_risk_guard.csv")
FR = (g[g.stop_dist_price > 0].groupby("symbol").cost_pct_of_stop.median() / 100.0).to_dict()
DATA = {s: prep(s) for s in SYMS}


def run(mult=1.0, max_hold=240, window=None):
    rows = []
    for sym in SYMS:
        h4 = DATA[sym]
        if window:
            h4 = h4.loc[window[0]:window[1]]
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
            rows.append({"sym": sym, "side": side, "bars": jend - i,
                         "r": side * (px - entry) / risk - FR.get(sym, 0.0)})
            i = jend + 1
    return pd.DataFrame(rows)


def show(label, d):
    r = d.r
    w = r[r > 0].sum()
    l = -r[r <= 0].sum()
    t = r.mean() / (r.std(ddof=1) / np.sqrt(len(r))) if len(r) > 1 else 0
    print(f"{label:<30} n={len(d):>4} mean {r.mean():+.3f}R  t={t:+5.1f}  "
          f"WR {(r > 0).mean() * 100:4.1f}%  PF {(w / l if l > 0 else float('inf')):5.2f}  "
          f"hold {d.bars.median():>3.0f}b  total {r.sum():>6.0f}R")


print("=== ATR x1.0, no discretionary close, max 240 bars ===")
base = run()
show("baseline", base)
for k in (0.01, 0.02, 0.05, 0.10):
    show(f"drop best {k:.0%}", base.sort_values("r").iloc[:-max(1, int(len(base) * k))])
print("\nper symbol:")
for s in SYMS:
    show("  " + s, base[base.sym == s])
print("\nlive window Nov2-13:")
show("ATR x1.0 live window", run(window=("2026-11-02", "2026-11-14")))
print("\n~25 configurations were tested in this replay session.")
print("Under the null, the expected max |t| across 25 tests is ~2.5, so a single")
print("t=2.4 arm is what noise produces: no arm here is statistically established.")
