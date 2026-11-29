"""timing_ext.py (research/w13_st_probe3) READ-ONLY -> st_entry_timing_extension.md"""
import sys, os, csv
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from collections import Counter, defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
rows = list(csv.DictReader(open(os.path.join(HERE, "st_entry_types.csv"), encoding="utf-8")))
for x in rows:
    for k in ("minutes_in_bar", "trend_age", "extension_atr", "dist_prev3_atr", "mfe_r", "mae_r",
              "ttm_min", "fin_r", "net_pnl", "er8", "vol_ratio", "whipsaw30", "broker_sl", "repro"):
        try: x[k] = float(x[k])
        except: x[k] = None

R = [x for x in rows if x["repro"] == 1 and x["etype"] in ("FLIP", "CONTINUATION", "BOTH")]
TYPES = ["FLIP", "CONTINUATION", "BOTH"]

def f(vals): 
    v = [x for x in vals if x is not None]
    return np.mean(v) if v else float("nan")

L = []
L.append("Basis: variant A (defaults config), reproduced trades. Times UTC. extension = (entry - ST line)*dir / ATR(M30).")
L.append("")
L.append("# Entry timing & extension")
L.append("")
L.append("## Minutes into the M30 bar at entry, by type")
L.append("")
L.append("| type | n | mean min | median min | share 0-5 | 5-15 | 15-30 |")
L.append("|---|---|---|---|---|---|---|")
for t in TYPES:
    sel = [x for x in R if x["etype"] == t]
    m = [x["minutes_in_bar"] for x in sel if x["minutes_in_bar"] is not None]
    if not m: continue
    L.append("| %s | %d | %.1f | %.1f | %.0f%% | %.0f%% | %.0f%% |" % (
        t, len(m), np.mean(m), np.median(m),
        100*np.mean([1 if v < 5 else 0 for v in m]), 100*np.mean([1 if 5 <= v < 15 else 0 for v in m]),
        100*np.mean([1 if v >= 15 else 0 for v in m])))
L.append("")

def quart(sel, key):
    v = [x[key] for x in sel if x[key] is not None]
    if len(v) < 4: return None
    q = np.percentile(v, [25, 50, 75])
    out = {f"Q1": [], "Q2": [], "Q3": [], "Q4": []}
    for x in sel:
        if x[key] is None: continue
        out["Q1" if x[key] <= q[0] else "Q2" if x[key] <= q[1] else "Q3" if x[key] <= q[2] else "Q4"].append(x)
    return q, out

L.append("## Extension at entry (ATR units) - quartiles x type")
L.append("")
L.append("| type | quartile | ext range | n | mean R | mean $ | WR |")
L.append("|---|---|---|---|---|---|---|")
for t in TYPES:
    sel = [x for x in R if x["etype"] == t]
    qr = quart(sel, "extension_atr")
    if not qr: continue
    q, out = qr
    rng = {"Q1": "<%.2f" % q[0], "Q2": "%.2f..%.2f" % (q[0], q[1]), "Q3": "%.2f..%.2f" % (q[1], q[2]), "Q4": ">%.2f" % q[2]}
    for b in ("Q1", "Q2", "Q3", "Q4"):
        s = out[b]
        if not s: continue
        nets = [x["net_pnl"] for x in s]
        L.append("| %s | %s | %s | %d | %+.3f | %+.2f | %.0f%% |" % (t, b, rng[b], len(s),
                 np.mean([x["fin_r"] for x in s]), np.mean(nets), 100*np.mean([1 if n > 0 else 0 for n in nets])))
L.append("")
L.append("## Distance above the previous 3-bar extreme at entry (ATR units) - quartiles, pooled")
L.append("")
qr = quart(R, "dist_prev3_atr")
if qr:
    q, out = qr
    rng = {"Q1": "<%.2f" % q[0], "Q2": "%.2f..%.2f" % (q[0], q[1]), "Q3": "%.2f..%.2f" % (q[1], q[2]), "Q4": ">%.2f" % q[2]}
    L.append("| quartile | range | n | mean R | mean $ | WR |")
    L.append("|---|---|---|---|---|---|")
    for b in ("Q1", "Q2", "Q3", "Q4"):
        s = out[b]
        if not s: continue
        nets = [x["net_pnl"] for x in s]
        L.append("| %s | %s | %d | %+.3f | %+.2f | %.0f%% |" % (b, rng[b], len(s),
                 np.mean([x["fin_r"] for x in s]), np.mean(nets), 100*np.mean([1 if n > 0 else 0 for n in nets])))
L.append("")

L.append("## Outcome shape by type (reuses st_trades + M1)")
L.append("")
L.append("| type | n | MFE_R mean | MAE_R mean | ttm med(min) | losers>=+0.5R | losers>=+1.0R | whipsaw30 | brokerSL | sl original/trailed |")
L.append("|---|---|---|---|---|---|---|---|---|---|")
for t in TYPES:
    sel = [x for x in R if x["etype"] == t]
    los = [x for x in sel if x["fin_r"] <= 0]
    bs = [x for x in sel if x["broker_sl"] == 1]
    orig = sum(1 for x in bs if x["sl_move"] == "original"); tr = sum(1 for x in bs if x["sl_move"] == "trailed")
    l5 = sum(1 for x in los if x["mfe_r"] is not None and x["mfe_r"] >= 0.5)
    l10 = sum(1 for x in los if x["mfe_r"] is not None and x["mfe_r"] >= 1.0)
    ttm = [x["ttm_min"] for x in sel if x["ttm_min"] is not None]
    L.append("| %s | %d | %.2f | %.2f | %.0f | %d (%.0f%%) | %d (%.0f%%) | %.0f%% | %d | %d/%d |" % (
        t, len(sel), f([x["mfe_r"] for x in sel]), f([x["mae_r"] for x in sel]),
        np.median(ttm) if ttm else 0, l5, 100.0*l5/len(los) if los else 0, l10, 100.0*l10/len(los) if los else 0,
        100.0*np.mean([x["whipsaw30"] for x in sel]) if sel else 0, len(bs), orig, tr))
L.append("")
L.append("## Exit reason mix by type")
L.append("")
reasons = ["DECAYING_TIMEOUT", "DEAD|ER_CHURN", "DEAD|ST_LINE_FLIPPED", "DEAD|SI_COLLAPSED", "brokerSL/TP/inferred"]
L.append("| type | " + " | ".join(reasons) + " |")
L.append("|---"*(len(reasons)+1)+"|")
for t in TYPES:
    sel = [x for x in R if x["etype"] == t]
    c = Counter(x["exit_reason"] for x in sel)
    L.append("| %s | " % t + " | ".join(str(c.get(r, 0)) for r in reasons) + " |")
L.append("")
L.append("## ER(8) and volume ratio at entry by type (descriptive)")
L.append("")
L.append("| type | mean ER(8) | mean vol_ratio | mean ext | mean dist_prev3 |")
L.append("|---|---|---|---|---|")
for t in TYPES:
    sel = [x for x in R if x["etype"] == t]
    L.append("| %s | %.3f | %.2f | %.2f | %.2f |" % (t, f([x["er8"] for x in sel]),
             f([x["vol_ratio"] for x in sel]), f([x["extension_atr"] for x in sel]), f([x["dist_prev3_atr"] for x in sel])))
open(os.path.join(HERE, "st_entry_timing_extension.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("wrote st_entry_timing_extension.md")
