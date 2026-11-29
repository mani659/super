"""poststop.py (research/w13_st_probe3) READ-ONLY.
Question: after a stop-out, does price come back and reach the original TP (premature stop),
or does it keep going against (entry dead on arrival)?  Uses M1 from probe2 raw.pkl. Times UTC.
"""
import sys, os, csv, pickle, calendar, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
raw = pickle.load(open(os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl"), "rb"))
trades = list(csv.DictReader(open(os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv"), encoding="utf-8")))
def e(s): return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())
def F(x):
    try: return float(x)
    except: return 0.0

M1 = {}
for s in set(r["symbol"] for r in trades):
    a = raw["rates"][(s, "M1")]
    M1[s] = (a["time"].astype(np.int64), a["high"].astype(float), a["low"].astype(float))

WINDOWS = {"1h": 3600, "4h": 4*3600, "24h": 24*3600, "48h": 48*3600}

recs = []
for r in trades:
    s = r["symbol"]; t, hi, lo = M1[s]
    ent = F(r["entry_px"]); risk = abs(ent - F(r["risk_sl"])) or 1e-9
    tp = F(r["tp"]); d = 1.0 if r["side"] == "BUY" else -1.0
    stop_t = e(r["close_utc"]); open_t = e(r["open_utc"])
    was_stopped = 1 if (r["exit_reason"] == "" or F(r["net_pnl"]) <= 0) else 0
    i0 = int(np.searchsorted(t, stop_t))
    rec = dict(symbol=s, stopped=was_stopped, tp_dist_r=abs(tp - ent)/risk,
               net=F(r["net_pnl"]), hold=F(r["hold_h"]))
    # post-stop forward
    for name, w in WINDOWS.items():
        j = int(np.searchsorted(t, stop_t + w))
        seg_hi = hi[i0:j]; seg_lo = lo[i0:j]
        if len(seg_hi) == 0:
            rec["tp_" + name] = None; rec["entry_" + name] = None; rec["mfe_" + name] = None; rec["mae_" + name] = None
            continue
        if d > 0:
            rec["tp_" + name] = int((seg_hi >= tp).any())
            rec["entry_" + name] = int((seg_lo <= ent).any())
            rec["mfe_" + name] = (seg_hi.max() - ent)/risk
            rec["mae_" + name] = (ent - seg_lo.min())/risk
        else:
            rec["tp_" + name] = int((seg_lo <= tp).any())
            rec["entry_" + name] = int((seg_hi >= ent).any())
            rec["mfe_" + name] = (ent - seg_lo.min())/risk
            rec["mae_" + name] = (seg_hi.max() - ent)/risk
    # from entry, no-stop: did price EVER reach TP, and max adverse
    ient = int(np.searchsorted(t, open_t)); seg_hi = hi[ient:]; seg_lo = lo[ient:]
    if d > 0:
        ever_tp = int((seg_hi >= tp).any()) if len(seg_hi) else None
        rec["nostop_ever_tp"] = ever_tp
        rec["nostop_max_mae"] = ((ent - seg_lo.min())/risk) if len(seg_lo) else None
    else:
        ever_tp = int((seg_lo <= tp).any()) if len(seg_lo) else None
        rec["nostop_ever_tp"] = ever_tp
        rec["nostop_max_mae"] = ((seg_hi.max() - ent)/risk) if len(seg_hi) else None
    recs.append(rec)

stopped = [x for x in recs if x["stopped"] == 1]
print("="*110)
print("POST-STOP RECOVERY ANALYSIS  |  stopped/losing trades = %d of %d  |  M1 forward-replay  |  times UTC" % (len(stopped), len(recs)))
print("="*110)
print("(TP is broker take-profit, typically ~%.1fR away - median tp_dist_r = %.2f)" % (
    np.median([x["tp_dist_r"] for x in recs]), np.median([x["tp_dist_r"] for x in recs])))
print()

def pct(col, name):
    v = [x[col] for x in stopped if x.get(col) is not None]
    return 100.0*sum(v)/len(v) if v else float("nan")

print("### Did price reach the ORIGINAL TP after the stop-out (recovery)?")
print("%-8s %14s %14s %14s %14s %14s" % ("horizon", "reached TP %", "returned to entry %", "median MFE_R", "median MAE_R", "kept falling <0.2R %"))
for name in list(WINDOWS) + []:
    rt = pct("tp_" + name, name); re_ = pct("entry_" + name, name)
    mfe = np.median([x["mfe_" + name] for x in stopped if x.get("mfe_" + name) is not None])
    mae = np.median([x["mae_" + name] for x in stopped if x.get("mae_" + name) is not None])
    dead = 100.0*sum(1 for x in stopped if x.get("mfe_" + name) is not None and x["mfe_" + name] < 0.2)/len([x for x in stopped if x.get("mfe_" + name) is not None])
    print("%-8s %13.1f%% %13.1f%% %14.2f %14.2f %16.0f%%" % (name, rt, re_, mfe, mae, dead))

ever = [x["nostop_ever_tp"] for x in stopped if x["nostop_ever_tp"] is not None]
print()
print("### From ENTRY ignoring the stop (no-stop): reached TP at ANY later time = %.1f%% of stopped trades" % (100.0*sum(ever)/len(ever)))
print("    (i.e. had we removed the stop and waited indefinitely, %.1f%% would eventually have tagged the ~%.1fR target;"
      % (100.0*sum(ever)/len(ever), np.median([x["tp_dist_r"] for x in recs])))
print("     but %.1f%% would first have run to worse than -2R adverse in the meantime)" % (
    100.0*sum(1 for x in stopped if x["nostop_max_mae"] is not None and x["nostop_max_mae"] > 2.0)/len([x for x in stopped if x["nostop_max_mae"] is not None])))

# per pair recovery within 24h
print()
print("### Per pair — post-stop recovery within 24h")
print("%-9s %6s %12s %12s %12s %12s" % ("pair", "stop_n", "TP24h%", "entry24h%", "med MFE_R", "dead<0.2R%"))
for s in sorted(set(x["symbol"] for x in stopped)):
    sel = [x for x in stopped if x["symbol"] == s]
    v = [x for x in sel if x.get("tp_24h") is not None]
    if not v: continue
    tp = 100.0*sum(x["tp_24h"] for x in v)/len(v)
    en = 100.0*sum(x["entry_24h"] for x in v)/len(v)
    mfe = np.median([x["mfe_24h"] for x in v])
    dead = 100.0*sum(1 for x in v if x["mfe_24h"] < 0.2)/len(v)
    print("%-9s %6d %11.1f%% %11.1f%% %12.2f %11.0f%%" % (s, len(sel), tp, en, mfe, dead))

# split stopped into whipsaw (returned to entry in 24h) vs dead
print()
print("### Interpretation split (stopped trades)")
wh = [x for x in stopped if x.get("entry_24h") and x["entry_24h"] == 1]
dead = [x for x in stopped if x.get("mfe_24h") is not None and x["mfe_24h"] < 0.2]
print("  returned to entry within 24h (stop was 'noise'): %d / %d = %.1f%%" % (len(wh), len(stopped), 100.0*len(wh)/len(stopped)))
print("  never moved even +0.2R after stop (dead on arrival): %d / %d = %.1f%%" % (len(dead), len(stopped), 100.0*len(dead)/len(stopped)))
print()

# ---- race: from ENTRY, does TP get tagged BEFORE price runs -2R adverse? ----
print("### RACE from entry (ignore the actual stop): TP vs adverse levels")
print("%-10s %14s %16s %16s" % ("level", "TP-first %", "adverse-first %", "neither %"))
for lvl in (1.0, 1.5, 2.0, 3.0):
    tpf = advf = neither = 0
    for r in trades:
        s = r["symbol"]; t, hi, lo = M1[s]
        ent = F(r["entry_px"]); risk = abs(ent - F(r["risk_sl"])) or 1e-9
        tp = F(r["tp"]); d = 1.0 if r["side"] == "BUY" else -1.0
        i0 = int(np.searchsorted(t, e(r["open_utc"])))
        seg_hi = hi[i0:]; seg_lo = lo[i0:]
        if len(seg_hi) == 0: neither += 1; continue
        if d > 0:
            tp_hit = seg_hi >= tp; adv_hit = seg_lo <= (ent - lvl*risk)
        else:
            tp_hit = seg_lo <= tp; adv_hit = seg_hi >= (ent + lvl*risk)
        itp = int(np.argmax(tp_hit)) if tp_hit.any() else 10**9
        iad = int(np.argmax(adv_hit)) if adv_hit.any() else 10**9
        if itp == 10**9 and iad == 10**9: neither += 1
        elif itp < iad: tpf += 1
        else: advf += 1
    n = len(trades)
    print("%-10s %13.1f%% %15.1f%% %15.1f%%" % ("-%.1fR" % lvl, 100.0*tpf/n, 100.0*advf/n, 100.0*neither/n))
print("(TP-first = target tagged before the adverse level -> entry thesis alive; adverse-first = entry wrong)")
print()

