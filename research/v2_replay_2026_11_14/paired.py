"""Paired A/B: identical entries, three exit rules, friction-adjusted.

Entries are the ones the OLD (live) rule actually took, so the comparison
answers: 'with the entries this book takes, what would each exit rule have
produced?'
"""
import os
import sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from hcc import load, to_h4

ATR_MULT = {"ETHUSDm": 3.0}
DEFAULT_MULT = 2.5
ATR_LEN = 14


def prep(sym):
    h4 = to_h4(load(sym))
    tr = pd.concat([h4["high"] - h4["low"],
                    (h4["high"] - h4["close"].shift()).abs(),
                    (h4["low"] - h4["close"].shift()).abs()], axis=1).max(axis=1)
    h4["atr"] = tr.rolling(ATR_LEN).mean()
    h4["bull"] = h4["close"] > h4["open"]
    h4["bear"] = h4["close"] < h4["open"]
    h4["inv_bull"] = h4["bear"].shift(1) & h4["bull"]
    h4["inv_bear"] = h4["bull"].shift(1) & h4["bear"]
    return h4


def exit_for(h4, i, side, sl, risk, arm, max_hold=240):
    o, c, hi, lo = h4["open"].values, h4["close"].values, h4["high"].values, h4["low"].values
    bull, bear = h4["bull"].values, h4["bear"].values
    invb, invs = h4["inv_bull"].values, h4["inv_bear"].values
    n = len(h4)
    entry = o[i]
    for j in range(i, min(n, i + max_hold)):
        if side == 1 and lo[j] <= sl:
            return sl, j, "SL"
        if side == -1 and hi[j] >= sl:
            return sl, j, "SL"
        # The live bot evaluates the close rule as soon as the entry bar closes
        # (it enters at the open of bar i, then acts on bar i's close). So j == i
        # is a valid exit point: that is the 4h cluster in the statement.
        if arm == "OLD" and (invb[j] if side == -1 else invs[j]):
            return c[j], j, "REV"
        if arm == "NEW" and ((side == 1 and bear[j - 1] and bear[j]) or
                             (side == -1 and bull[j - 1] and bull[j])):
            return c[j], j, "2BAR"
    j = min(n - 1, i + max_hold - 1)
    return c[j], j, "TIME"


def entries_old(h4, hours=None, max_hold=240):
    """Entry indices produced by the live OLD rule (one position per symbol)."""
    invb, invs = h4["inv_bull"].values, h4["inv_bear"].values
    atr, o = h4["atr"].values, h4["open"].values
    idx = h4.index
    out = []
    i = ATR_LEN + 2
    n = len(h4)
    while i < n - 1:
        if hours and idx[i].hour not in hours:
            i += 1
            continue
        side = 1 if invb[i - 1] else (-1 if invs[i - 1] else 0)
        if side == 0 or not np.isfinite(atr[i - 1]):
            i += 1
            continue
        risk = ATR_MULT.get(os.environ["_SYM"], DEFAULT_MULT) * atr[i - 1]
        if risk <= 0:
            i += 1
            continue
        sl = o[i] - side * risk
        _, jend, _ = exit_for(h4, i, side, sl, risk, "OLD", max_hold)
        out.append(i)
        i = jend + 1
    return out


def friction_map(window):
    g = pd.read_csv("logs/v2_risk_guard.csv")
    g["ts"] = pd.to_datetime(g.timestamp_utc, errors="coerce")
    if window:
        g = g[(g.ts >= window[0]) & (g.ts < window[1])]
    g = g[g.stop_dist_price > 0]
    return (g.groupby("symbol").cost_pct_of_stop.median() / 100.0).to_dict()


SYMS = ["EURUSDm", "GBPUSDm", "USDJPYm", "EURGBPm", "AUDNZDm", "ETHUSDm",
        "XAUUSDm", "XAGUSDm", "USOILm", "BTCUSDm"]

for label, win, hours in (
    ("FULL-YEAR 2026 (all H4 closes)", None, None),
    ("FULL-YEAR 2026 (server 12/16/20)", None, (12, 16, 20)),
    ("LIVE Nov2-13 (all H4 closes)", ("2026-11-02", "2026-11-14"), None),
    ("LIVE Nov2-13 (server 12/16/20)", ("2026-11-02", "2026-11-14"), (12, 16, 20)),
):
    fr = friction_map(win)
    rows = []
    for sym in SYMS:
        os.environ["_SYM"] = sym
        h4 = prep(sym)
        if win:
            h4 = h4.loc[win[0]:win[1]]
        f = fr.get(sym, 0.0)
        for i in entries_old(h4, hours):
            side = 1 if h4["inv_bull"].values[i - 1] else -1
            entry = h4["open"].values[i]
            risk = ATR_MULT.get(sym, DEFAULT_MULT) * h4["atr"].values[i - 1]
            sl = entry - side * risk
            rec = {"sym": sym, "t": h4.index[i], "side": side, "fric": f}
            for arm in ("OLD", "NEW", "SL"):
                px, jend, why = exit_for(h4, i, side, sl, risk, arm)
                rec[f"r_{arm}"] = side * (px - entry) / risk
                rec[f"h_{arm}"] = jend - i
                rec[f"w_{arm}"] = why
            rows.append(rec)
    d = pd.DataFrame(rows)
    print(f"\n{'=' * 84}")
    print(f"{label}   entries={len(d)}")
    print(f"{'symbol':<9} {'n':>4} {'OLD gross':>10} {'NEW gross':>10} "
          f"{'fric':>6} {'OLD net':>8} {'NEW net':>8} {'delta':>7}")
    for sym, g in d.groupby("sym", sort=False):
        print(f"{sym:<9} {len(g):>4} {g.r_OLD.mean():>10.3f} {g.r_NEW.mean():>10.3f} "
              f"{g.fric.iloc[0]:>6.3f} {g.r_OLD.mean() - g.fric.iloc[0]:>8.3f} "
              f"{g.r_NEW.mean() - g.fric.iloc[0]:>8.3f} "
              f"{(g.r_NEW - g.r_OLD).mean():>7.3f}")
    print("-" * 84)
    rng = np.random.default_rng(7)
    for arm in ("OLD", "NEW", "SL"):
        gross = d[f"r_{arm}"].mean()
        net_s = d[f"r_{arm}"] - d.fric
        net = net_s.mean()
        w = net_s[net_s > 0]
        l = -net_s[net_s <= 0]
        pf = (w.sum() / l.sum()) if l.sum() > 0 else float("inf")
        bs = np.array([net_s.sample(len(net_s), replace=True, random_state=int(rng.integers(1e6))).mean()
                       for _ in range(400)])
        ci_lo, ci_hi = np.percentile(bs, [2.5, 97.5])
        top5 = net_s.nlargest(max(1, int(len(net_s) * 0.05))).sum()
        top1 = net_s.nlargest(max(1, int(len(net_s) * 0.01))).sum()
        share = (top5 / net_s.sum() * 100) if net_s.sum() else float("nan")
        print(f"{arm:<5} gross {gross:+.3f}R  net {net:+.3f}R  95%CI [{ci_lo:+.3f},{ci_hi:+.3f}]  "
              f"WR {(net_s > 0).mean() * 100:5.1f}%  PF {pf:.2f}  hold {d[f'h_{arm}'].median():.0f}b")
        print(f"      exit mix: {d[f'w_{arm}'].value_counts().to_dict()}  "
              f"top5% of trades = {share:.0f}% of net R  top1% = {top1:+.1f}R")
    diff = d.r_NEW - d.r_OLD
    t = diff.mean() / (diff.std(ddof=1) / np.sqrt(len(diff))) if len(diff) > 1 else 0
    print(f"paired NEW-OLD: mean {diff.mean():+.3f}R  median {diff.median():+.3f}R  "
          f"t={t:+.2f}  NEW>OLD in {(diff > 0).mean() * 100:.1f}% of trades")
