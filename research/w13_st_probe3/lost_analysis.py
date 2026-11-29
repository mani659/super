"""lost_analysis.py (research/w13_st_probe3) READ-ONLY post-trade analysis of losing trades + per-pair performance.
Source: st_entry_types.csv (632 ST trades, all fields). Times UTC.
"""
import sys, os, csv
sys.stdout.reconfigure(encoding="utf-8")
from collections import defaultdict, Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
rows = list(csv.DictReader(open(os.path.join(HERE, "st_entry_types.csv"), encoding="utf-8")))
ses = {r["ticket"]: r["entry_session"] for r in
       csv.DictReader(open(os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv"), encoding="utf-8"))}
for r in rows:
    r["session"] = ses.get(r["ticket"], "?")
for r in rows:
    for k in ("net_pnl", "fin_r", "hold_h", "mfe_r", "mae_r", "ttm_min", "whipsaw30", "broker_sl",
              "minutes_in_bar", "extension_atr", "er8", "vol_ratio"):
        try: r[k] = float(r[k])
        except: r[k] = None
    r["loser"] = 1 if (r["net_pnl"] is not None and r["net_pnl"] <= 0) else 0

def agg(rs):
    n = len(rs)
    w = [x["net_pnl"] for x in rs if x["net_pnl"] > 0]
    l = [x["net_pnl"] for x in rs if x["net_pnl"] <= 0]
    R = [x["fin_r"] for x in rs if x["fin_r"] is not None]
    H = [x["hold_h"] for x in rs if x["hold_h"] is not None]
    return dict(
        n=n, wins=len(w), losses=len(l),
        WR=100.0*len(w)/n if n else 0,
        net=sum(x["net_pnl"] for x in rs),
        gp=sum(w), gl=sum(l),
        aw=sum(w)/len(w) if w else 0, al=sum(l)/len(l) if l else 0,
        payoff=(sum(w)/len(w))/abs(sum(l)/len(l)) if w and l else 0,
        sumR=sum(R), avgR=sum(R)/len(R) if R else 0,
        hold=sum(H)/len(H) if H else 0)

def fnum(x, d=2): return ("%+." + str(d) + "f") % x

print("="*120)
print("SUPERTREND POST-TRADE ANALYSIS  |  632 trades  |  window 2026-08-17..2026-10-16  |  times UTC")
print("="*120)

# ---- TABLE 1: per pair ----
print("\n### TABLE 1 — PER-PAIR PERFORMANCE (all trades, sorted by net $)\n")
hdr = "%-9s %5s %6s %9s %9s %9s %8s %8s %7s %7s %8s %7s" % (
    "pair", "n", "WR%", "net$", "gross+$", "gross-$", "avgW$", "avgL$", "payoff", "sumR", "avgR", "hold_h")
print(hdr); print("-"*len(hdr))
pairs = sorted(set(r["symbol"] for r in rows), key=lambda s: agg([x for x in rows if x["symbol"] == s])["net"])
tot = agg(rows)
for s in pairs:
    a = agg([x for x in rows if x["symbol"] == s])
    print("%-9s %5d %5.1f %+9.2f %+9.2f %+9.2f %8.2f %8.2f %7.2f %+7.2f %+7.3f %7.2f" % (
        s, a["n"], a["WR"], a["net"], a["gp"], a["gl"], a["aw"], a["al"], a["payoff"], a["sumR"], a["avgR"], a["hold"]))
print("-"*len(hdr))
print("%-9s %5d %5.1f %+9.2f %+9.2f %+9.2f %8.2f %8.2f %7.2f %+7.2f %+7.3f %7.2f" % (
    "TOTAL", tot["n"], tot["WR"], tot["net"], tot["gp"], tot["gl"], tot["aw"], tot["al"], tot["payoff"], tot["sumR"], tot["avgR"], tot["hold"]))
be = abs(tot["al"])/(tot["aw"]+abs(tot["al"]))*100 if tot["aw"] else 0
print("break-even WR (from payoff) = %.1f%%   |   actual WR = %.1f%%" % (be, tot["WR"]))

# ---- TABLE 2: per pair losing trades ----
print("\n### TABLE 2 — PER-PAIR LOSING-TRADE BREAKDOWN (losers only)\n")
hdr = "%-9s %5s %5s %10s %8s %7s %7s %6s %8s %7s %7s %7s" % (
    "pair", "n", "los", "sum_loss$", "avgL$", "avgR", "hold_h", "brkSL%", "timeout%", "whip%", ">=.5R%", ">=1R%")
print(hdr); print("-"*len(hdr))
los_all = [x for x in rows if x["loser"]]
for s in pairs:
    los = [x for x in rows if x["symbol"] == s and x["loser"]]
    n = len([x for x in rows if x["symbol"] == s])
    if not los: continue
    R = [x["fin_r"] for x in los if x["fin_r"] is not None]
    H = [x["hold_h"] for x in los if x["hold_h"] is not None]
    brk = 100.0*sum(1 for x in los if x["broker_sl"] == 1)/len(los)
    tmo = 100.0*sum(1 for x in los if x["exit_reason"] == "DECAYING_TIMEOUT")/len(los)
    wp = 100.0*sum(1 for x in los if x["whipsaw30"] == 1)/len(los)
    l5 = 100.0*sum(1 for x in los if x["mfe_r"] is not None and x["mfe_r"] >= 0.5)/len(los)
    l10 = 100.0*sum(1 for x in los if x["mfe_r"] is not None and x["mfe_r"] >= 1.0)/len(los)
    print("%-9s %5d %5d %+10.2f %8.2f %+7.3f %7.2f %6.0f %8.0f %7.0f %7.0f %7.0f" % (
        s, n, len(los), sum(x["net_pnl"] for x in los), sum(x["net_pnl"] for x in los)/len(los),
        (sum(R)/len(R) if R else 0), (sum(H)/len(H) if H else 0), brk, tmo, wp, l5, l10))
print("-"*len(hdr))
R = [x["fin_r"] for x in los_all if x["fin_r"] is not None]
H = [x["hold_h"] for x in los_all if x["hold_h"] is not None]
print("%-9s %5d %5d %+10.2f %8.2f %+7.3f %7.2f %6.0f %8.0f %7.0f %7.0f %7.0f" % (
    "TOTAL", len(rows), len(los_all), sum(x["net_pnl"] for x in los_all), sum(x["net_pnl"] for x in los_all)/len(los_all),
    (sum(R)/len(R) if R else 0), (sum(H)/len(H) if H else 0),
    100.0*sum(1 for x in los_all if x["broker_sl"] == 1)/len(los_all),
    100.0*sum(1 for x in los_all if x["exit_reason"] == "DECAYING_TIMEOUT")/len(los_all),
    100.0*sum(1 for x in los_all if x["whipsaw30"] == 1)/len(los_all),
    100.0*sum(1 for x in los_all if x["mfe_r"] is not None and x["mfe_r"] >= 0.5)/len(los_all),
    100.0*sum(1 for x in los_all if x["mfe_r"] is not None and x["mfe_r"] >= 1.0)/len(los_all)))

# ---- TABLE 3: losing-trade anatomy ----
print("\n### TABLE 3 — LOSING-TRADE ANATOMY (all %d losers)\n" % len(los_all))
print("Exit reason mix:")
mm = defaultdict(lambda: [0, 0.0])
for x in los_all:
    mm[x["exit_reason"]][0] += 1; mm[x["exit_reason"]][1] += x["net_pnl"]
for k, (c, d) in sorted(mm.items(), key=lambda kv: kv[1][1]):
    print("   %-26s %4d  %+9.2f" % (k, c, d))
print("\nBy side:")
for side in ("BUY", "SELL"):
    a = agg([x for x in los_all if x["side"] == side])
    print("   %-5s n=%-4d sum=%+9.2f  avg=%+.2f  avgR=%+.3f" % (side, a["n"], a["net"], a["net"]/a["n"] if a["n"] else 0, a["avgR"]))
print("\nBy era:")
for era in ("pre_Sep23", "Sep23_Oct3", "Oct4plus"):
    a = agg([x for x in los_all if x["era"] == era])
    print("   %-11s n=%-4d sum=%+9.2f  avgR=%+.3f" % (era, a["n"], a["net"], a["avgR"]))
print("\nBy session:")
for s in sorted(set(x["session"] for x in los_all)):
    a = agg([x for x in los_all if x["session"] == s])
    print("   %-11s n=%-4d sum=%+9.2f  avgR=%+.3f" % (s, a["n"], a["net"], a["avgR"]))
print("\nMAE of losers (R): mean %.2f  median %.2f  |  time-hold (h): mean %.2f  median %.2f" % (
    sum(x["mae_r"] for x in los_all if x["mae_r"] is not None)/len(los_all),
    sorted([x["mae_r"] for x in los_all if x["mae_r"] is not None])[len(los_all)//2],
    sum(x["hold_h"] for x in los_all if x["hold_h"] is not None)/len(los_all),
    sorted([x["hold_h"] for x in los_all if x["hold_h"] is not None])[len(los_all)//2]))

# ---- TABLE 4: per pair x era net ----
print("\n### TABLE 4 — PER-PAIR x ERA net $ (n)\n")
eras = ["pre_Sep23", "Sep23_Oct3", "Oct4plus"]
hdr = "%-9s %18s %18s %18s %10s" % ("pair", *eras, "TOTAL")
print(hdr); print("-"*len(hdr))
for s in sorted(set(r["symbol"] for r in rows), key=lambda s: agg([x for x in rows if x["symbol"] == s])["net"]):
    cells = []
    for e in eras:
        sel = [x for x in rows if x["symbol"] == s and x["era"] == e]
        cells.append("%+9.2f(%3d)" % (sum(x["net_pnl"] for x in sel), len(sel)) if sel else "     -   (  0)")
    a = agg([x for x in rows if x["symbol"] == s])
    print("%-9s %18s %18s %18s %+10.2f" % (s, cells[0], cells[1], cells[2], a["net"]))

# ---- TABLE 5: worst trades ----
print("\n### TABLE 5 — WORST 20 TRADES\n")
hdr = "%-11s %-9s %-4s %-11s %-8s %9s %7s %7s %7s %6s" % (
    "ticket", "pair", "side", "era", "exit", "net$", "R", "MFE_R", "MAE_R", "hold_h")
print(hdr); print("-"*len(hdr))
for x in sorted(rows, key=lambda z: z["net_pnl"])[:20]:
    print("%-11s %-9s %-4s %-11s %-8s %+9.2f %+7.3f %7.2f %7.2f %6.2f" % (
        x["ticket"], x["symbol"], x["side"], x["era"], x["exit_reason"][:8], x["net_pnl"], x["fin_r"],
        x["mfe_r"], x["mae_r"], x["hold_h"]))

# ---- TABLE 6: best trades (to see where gains come from) ----
print("\n### TABLE 6 — BEST 15 TRADES\n")
print(hdr); print("-"*len(hdr))
for x in sorted(rows, key=lambda z: z["net_pnl"], reverse=True)[:15]:
    print("%-11s %-9s %-4s %-11s %-8s %+9.2f %+7.3f %7.2f %7.2f %6.2f" % (
        x["ticket"], x["symbol"], x["side"], x["era"], x["exit_reason"][:8], x["net_pnl"], x["fin_r"],
        x["mfe_r"], x["mae_r"], x["hold_h"]))
print()
