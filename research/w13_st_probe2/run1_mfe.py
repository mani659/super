"""run1_mfe.py (research/w13_st_probe2) READ-ONLY.
Step 1 (M1 coverage) + Step 2 (MFE_R/MAE_R with true point size) -> st_mfe_mae.md
"""
import sys, os
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from common import load, arr, t2e

HERE = os.path.dirname(os.path.abspath(__file__))
raw, trades = load()

def dollar_per_R(r, info):
    ti = info[r["symbol"]]
    ts = ti["trade_tick_size"] or ti["point"]
    risk = abs(float(r["entry_px"]) - float(r["risk_sl"]))
    return (risk / ts) * ti["trade_tick_value"] * float(r["volume"])

rows = []
cov = {}
nobars = []
for r in trades:
    sym = r["symbol"]; a = arr(sym, "M1", raw)
    o = t2e(r["open_utc"]); c = t2e(r["close_utc"])
    o_m = o - (o % 60)  # floor minute of entry
    if a is None:
        nobars.append((r["ticket"], sym)); cov.setdefault(sym, [0, 0]); cov[sym][1] += 1; continue
    t = a["time"]
    # coverage window: entry-minute .. close+60min
    m = (t >= o_m) & (t <= c + 3600)
    cov.setdefault(sym, [0, 0]); cov[sym][1] += 1
    if not m.any():
        nobars.append((r["ticket"], sym)); continue
    cov[sym][0] += 1
    # intra-trade bars: entry-minute .. close
    w = (t >= o_m) & (t <= c)
    if not w.any():
        w = (t >= o_m) & (t <= c + 3600)
    hi = a["high"][w]; lo = a["low"][w]; tw = t[w]
    e = float(r["entry_px"]); risk = abs(e - float(r["risk_sl"]))
    d = 1.0 if r["side"] == "BUY" else -1.0
    if d > 0:
        mfe = hi.max() - e; mae = e - lo.min(); i_mfe = int(np.argmax(hi))
    else:
        mfe = e - lo.min(); mae = hi.max() - e; i_mfe = int(np.argmin(lo))
    mfe_r = mfe / risk; mae_r = mae / risk
    ttm = (tw[i_mfe] - o) / 60.0
    fin = (float(r["close_px"]) - e) * d / risk
    rows.append(dict(r, mfe_r=mfe_r, mae_r=mae_r, ttm_min=ttm, fin_r=fin,
                     dollar_R=dollar_per_R(r, raw["info"])))

# ---- write ----
L = []
L.append("Basis: times UTC. MT5 terminal 474167713 live; M1 pulled read-only. Math basis: true point/tick from symbol_info.")
L.append("ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026. risk price = |entry - risk_sl (original SL)|.")
L.append("")
L.append("# Step 1 - M1 coverage (entry-minute .. close+60min), per symbol")
L.append("")
L.append("| symbol | trades | with M1 bars | coverage |")
L.append("|---|---|---|---|")
tot_w = tot_t = 0
for s in sorted(cov):
    w, t = cov[s]; tot_w += w; tot_t += t
    L.append("| %s | %d | %d | %.1f%% |" % (s, t, w, 100.0*w/t if t else 0))
L.append("| **ALL** | %d | %d | %.1f%% |" % (tot_t, tot_w, 100.0*tot_w/tot_t if tot_t else 0))
L.append("")
if nobars:
    L.append("### Trades with NO M1 bars in window (%d)" % len(nobars))
    L.append("")
    L.append("```")
    for tk, s in nobars: L.append("%s %s" % (tk, s))
    L.append("```")
else:
    L.append("No trades lacked M1 bars.")
L.append("")
L.append("NOTE: terminal M1 history begins ~2026-08-16 22:01 UTC, which covers all ST trades (earliest open Aug 17).")
L.append("")

win = [x for x in rows if x["fin_r"] > 0]
los = [x for x in rows if x["fin_r"] <= 0]
def mean(v): return float(np.mean(v)) if v else 0.0
def med(v): return float(np.median(v)) if v else 0.0
L.append("# Step 2 - MFE_R / MAE_R (M1 intra-trade, true point size)")
L.append("")
L.append("Computed for %d of %d trades. Winners=%d losers=%d (final R>0 / <=0)." % (len(rows), len(trades), len(win), len(los)))
L.append("")
L.append("| group | n | MFE_R mean | MFE_R med | MAE_R mean | MAE_R med | time-to-MFE med (min) | final R mean |")
L.append("|---|---|---|---|---|---|---|---|")
for g, nm in ((win, "winners"), (los, "losers")):
    L.append("| %s | %d | %.2f | %.2f | %.2f | %.2f | %.0f | %.2f |" % (
        nm, len(g), mean([x["mfe_r"] for x in g]), med([x["mfe_r"] for x in g]),
        mean([x["mae_r"] for x in g]), med([x["mae_r"] for x in g]),
        med([x["ttm_min"] for x in g]), mean([x["fin_r"] for x in g])))
L.append("")
los05 = sum(1 for x in los if x["mfe_r"] >= 0.5)
los10 = sum(1 for x in los if x["mfe_r"] >= 1.0)
win10 = sum(1 for x in win if x["mfe_r"] >= 1.0)
win05 = sum(1 for x in win if x["mfe_r"] >= 0.5)
L.append("## Shares (MFE_R reached before closing)")
L.append("")
L.append("| metric | count | share |")
L.append("|---|---|---|")
L.append("| losers that reached >= +0.5R | %d | %.1f%% of %d losers |" % (los05, 100.0*los05/len(los) if los else 0, len(los)))
L.append("| losers that reached >= +1.0R | %d | %.1f%% of %d losers |" % (los10, 100.0*los10/len(los) if los else 0, len(los)))
L.append("| winners that reached >= +0.5R | %d | %.1f%% of %d winners |" % (win05, 100.0*win05/len(win) if win else 0, len(win)))
L.append("| winners that reached >= +1.0R | %d | %.1f%% of %d winners |" % (win10, 100.0*win10/len(win) if win else 0, len(win)))
L.append("")
L.append("Caveat: the entry M1 bar is included, so MFE can include up to 1 min of pre-entry price. Report close/entry prices are broker fills; M1 uses bid OHLC.")
open(os.path.join(HERE, "st_mfe_mae.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("st_mfe_mae.md written; rows=%d no-bars=%d" % (len(rows), len(nobars)))
