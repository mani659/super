"""run3_counterfactual.py (research/w13_st_probe2) READ-ONLY.
Step 3 counterfactual replay (a)-(d) as SIMULATION -> st_counterfactual.md
"""
import sys, os, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from common import load, arr, t2e, iso_week

HERE = os.path.dirname(os.path.abspath(__file__))
raw, trades = load()
info = raw["info"]

# per-symbol numpy arrays
M1 = {}; M30 = {}
for s in set(r["symbol"] for r in trades):
    a = arr(s, "M1", raw)
    if a is not None:
        M1[s] = (a["time"].astype(np.int64), a["open"].astype(float), a["high"].astype(float),
                 a["low"].astype(float), a["close"].astype(float))
    b = arr(s, "M30", raw)
    if b is not None:
        M30[s] = (b["time"].astype(np.int64), b["close"].astype(float))

def dollar_R(r):
    ti = info[r["symbol"]]; ts = ti["trade_tick_size"] or ti["point"]
    risk = abs(float(r["entry_px"]) - float(r["risk_sl"]))
    return (risk / ts) * ti["trade_tick_value"] * float(r["volume"])

def dirn(r): return 1.0 if r["side"] == "BUY" else -1.0

recs = []
for r in trades:
    s = r["symbol"]; o = t2e(r["open_utc"]); c = t2e(r["close_utc"])
    o_m = o - (o % 60)
    e = float(r["entry_px"]); risk = abs(e - float(r["risk_sl"])); d = dirn(r)
    rec = dict(r, o=o, c=c, e=e, risk=risk, d=d, dollar_R=dollar_R(r))
    rec["R_actual"] = (float(r["close_px"]) - e) * d / risk
    T, O, H, Lo, C = M1[s]
    # fidelity: R from M1 close of bar containing close time
    j = np.searchsorted(T, c, side="right") - 1
    rec["R_sim_actual"] = (C[j] - e) * d / risk if j >= 0 else np.nan
    # ---- (a) old D1 decaying: M30 bar with close in [o+60, o+72] ----
    T3, C3 = M30[s]; cl3 = T3 + 1800
    wa = np.where((cl3 >= o + 3600) & (cl3 <= o + 4320))[0]
    if len(wa):
        ia = wa[np.argmin(np.abs(cl3[wa] - (o + 3960)))]
        ta = cl3[ia]
        rec["a_app"] = c > ta
        rec["a_R"] = (C3[ia] - e) * d / risk
    else:
        rec["a_app"] = False; rec["a_R"] = np.nan
    # ---- (b) M30 bar 2.5h after entry ----
    wb = np.where(cl3 >= o + 9000)[0]
    if len(wb):
        ib = wb[0]; tb = cl3[ib]
        rec["b_app"] = c > tb
        rec["b_R"] = (C3[ib] - e) * d / risk
    else:
        rec["b_app"] = False; rec["b_R"] = np.nan
    # ---- (c) SL/TP only, M1 forward, cap 7 days ----
    sl = float(r["risk_sl"]); tp = float(r["tp"])
    i0 = np.searchsorted(T, o_m, side="left")
    cap = o + 7 * 86400
    i1 = np.searchsorted(T, cap, side="right")
    seg = slice(i0, i1)
    if i0 < len(T):
        if d > 0:
            sl_idx = np.argmax(Lo[seg] <= sl) if (Lo[seg] <= sl).any() else 10**9
            tp_idx = np.argmax(H[seg] >= tp) if (H[seg] >= tp).any() else 10**9
            slp, tpp = sl, tp
        else:
            sl_idx = np.argmax(H[seg] >= sl) if (H[seg] >= sl).any() else 10**9
            tp_idx = np.argmax(Lo[seg] <= tp) if (Lo[seg] <= tp).any() else 10**9
            slp, tpp = sl, tp
        if sl_idx <= tp_idx and sl_idx < 10**9:
            rec["c_R"] = (slp - e) * d / risk; rec["c_res"] = "SL"
        elif tp_idx < 10**9:
            rec["c_R"] = (tpp - e) * d / risk; rec["c_res"] = "TP"
        else:
            rec["c_R"] = (C[i1 - 1] - e) * d / risk; rec["c_res"] = "UNRESOLVED"
    else:
        rec["c_R"] = np.nan; rec["c_res"] = "NOBAR"
    recs.append(rec)

# ---- fidelity ----
fid = [x for x in recs if not np.isnan(x["R_sim_actual"])]
fid_sh = np.mean([abs(x["R_sim_actual"] - x["R_actual"]) <= 0.25 for x in fid])
RELIABLE = fid_sh >= 0.80

def boot_mean(deltas, weeks, n=2000, seed=7):
    rng = np.random.default_rng(seed)
    wk = np.array(weeks); d = np.array(deltas)
    uniq = np.unique(wk); means = []
    for _ in range(n):
        pick = rng.choice(uniq, size=len(uniq), replace=True)
        idx = np.concatenate([np.where(wk == w)[0] for w in pick])
        means.append(d[idx].mean() if len(idx) else 0.0)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))

L = []
L.append("Basis: times UTC. SIMULATION (no orders sent; terminal read-only). Uses original risk_sl as R denominator.")
L.append("ST = MT5 comment 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026.")
L.append("")
L.append("# Step 3 - counterfactual replay")
L.append("")
L.append("Variants: (a) M30 close in open+60..72min [old D1 decaying]; (b) M30 close >= open+2.5h [new bar-gated];")
L.append("(c) original SL/TP only, M1 forward, cap 7d; (d) actual. A trade whose real close precedes the simulated")
L.append("exit time is NOT re-timed (delta 0 by construction) and is excluded from that variant's delta stats.")
L.append("")
L.append("## Fidelity check")
L.append("")
L.append("- trades: %d; R_sim_actual (M1 close of the bar containing the report close) within +/-0.25R of real R: **%.1f%%**" % (len(fid), 100*fid_sh))
L.append("- **Counterfactual reliability: %s** (threshold 80%%)" % ("RELIABLE" if RELIABLE else "UNRELIABLE"))
if not RELIABLE:
    L.append("- All deltas below are labelled **UNRELIABLE** as instructed (fidelity < 80%).")
L.append("")

eras = ["pre_Sep23", "Sep23_Oct3", "Oct4plus"]
def stat_line(tag, sel):
    if not sel:
        return "| %s | 0 | - | - | - | - | - | - |" % tag
    dR = [x["dtR"] for x in sel]; dD = [x["dtD"] for x in sel]
    wk = [iso_week(x["open_utc"]) for x in sel]
    loR, hiR = boot_mean(dR, wk); loD, hiD = boot_mean(dD, wk)
    return "| %s | %d | %+.3f | [%+.3f, %+.3f] | %+.2f | [%+.2f, %+.2f] | %d |" % (
        tag, len(sel), np.mean(dR), loR, hiR, np.mean(dD), loD, hiD, len(np.unique(wk)))

for v, appk, rk in (("a", "a_app", "a_R"), ("b", "b_app", "b_R")):
    L.append("## Variant (%s)" % v)
    L.append("")
    L.append("| scope | n | mean dR | 95% CI R | mean d$ | 95% CI $ | weeks |")
    L.append("|---|---|---|---|---|---|---|")
    sel = []
    for x in recs:
        if x[appk] and not np.isnan(x[rk]):
            x["dtR"] = x[rk] - x["R_actual"]; x["dtD"] = x["dtR"] * x["dollar_R"]; sel.append(x)
    L.append(stat_line("ALL", sel))
    for era in eras:
        L.append(stat_line(era, [x for x in sel if x["era"] == era]))
    L.append("")

L.append("## Variant (c) SL/TP only")
L.append("")
L.append("| scope | n | mean dR | 95% CI R | mean d$ | 95% CI $ | weeks |")
L.append("|---|---|---|---|---|---|---|")
selc = []
for x in recs:
    if not np.isnan(x["c_R"]):
        x["dtR"] = x["c_R"] - x["R_actual"]; x["dtD"] = x["dtR"] * x["dollar_R"]; selc.append(x)
L.append(stat_line("ALL", selc))
for era in eras:
    L.append(stat_line(era, [x for x in selc if x["era"] == era]))
L.append("")
from collections import Counter
L.append("Resolution of (c): " + str(dict(Counter(x["c_res"] for x in recs))))
L.append("")
L.append("## Variant (d) actual")
L.append("")
L.append("| scope | n | mean R | sum $ |")
L.append("|---|---|---|---|")
for tag in ["ALL"] + eras:
    sel = recs if tag == "ALL" else [x for x in recs if x["era"] == tag]
    L.append("| %s | %d | %+.3f | %+.2f |" % (tag, len(sel), np.mean([x["R_actual"] for x in sel]), sum(float(x["net_pnl"]) for x in sel)))
L.append("")
if not RELIABLE:
    L.append("**Overall verdict: UNRELIABLE** - bar reconstruction does not match broker fills closely enough; treat all above deltas as indicative only.")
L.append("")
L.append("Note: bootstrap = weekly-block resampling (ISO week of entry), 2000 resamples, percentile 2.5/97.5.")
open(os.path.join(HERE, "st_counterfactual.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("st_counterfactual.md written; fidelity=%.3f reliable=%s" % (fid_sh, RELIABLE))

