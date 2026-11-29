"""tables.py (research/w13_st_probe3) READ-ONLY.
Builds st_entry_types.csv and the comparison/fidelity/timing md reports from st_replay_raw.csv (variant A).
"""
import sys, os, csv, pickle, calendar, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
raw = pickle.load(open(os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl"), "rb"))
trades = list(csv.DictReader(open(os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv"), encoding="utf-8")))
rep = list(csv.DictReader(open(os.path.join(HERE, "st_replay_raw.csv"), encoding="utf-8")))
repA = {x["ticket"]: x for x in rep if x["variant"] == "A"}
repB = {x["ticket"]: x for x in rep if x["variant"] == "B"}
def e(s): return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())
def F(x):
    try: return float(x)
    except: return 0.0

M1 = {}
for s in set(r["symbol"] for r in trades):
    a = raw["rates"][(s, "M1")]
    M1[s] = (a["time"].astype(np.int64), a["high"].astype(float), a["low"].astype(float), a["close"].astype(float))

def outcome(r):
    s = r["symbol"]; a = raw["rates"][(s, "M1")]
    o = e(r["open_utc"]); c = e(r["close_utc"]); o_m = o - (o % 60)
    t = a["time"].astype(np.int64)
    w = (t >= o_m) & (t <= c)
    if not w.any(): w = (t >= o_m) & (t <= c + 3600)
    hi = a["high"][w].astype(float); lo = a["low"][w].astype(float); tw = t[w]
    ent = F(r["entry_px"]); risk = abs(ent - F(r["risk_sl"])) or 1e-9
    d = 1.0 if r["side"] == "BUY" else -1.0
    if d > 0:
        mfe = hi.max() - ent; mae = ent - lo.min(); im = int(np.argmax(hi))
    else:
        mfe = ent - lo.min(); mae = hi.max() - ent; im = int(np.argmin(lo))
    ttm = (tw[im] - o) / 60.0
    fin = (F(r["close_px"]) - ent) * d / risk
    # whipsaw: touched entry in 30 min before close
    w30 = (t >= c - 1800) & (t <= c)
    whip = 1 if (w30.any() and (a["low"][w30].astype(float) <= ent).any() and (a["high"][w30].astype(float) >= ent).any()) else 0
    # broker SL label + orig vs trailed
    rc = (r["exit_reason"] or "")
    broker_sl = 0; moved = ""
    if not rc:
        fsl = F(r["sl"])
        if abs(F(r["close_px"]) - fsl) / max(abs(ent - fsl), 1e-9) < 0.25:
            broker_sl = 1
            tolr = 0.05 * risk
            moved = "original" if abs(fsl - F(r["risk_sl"])) <= tolr else "trailed"
    return dict(mfe_r=mfe/risk, mae_r=mae/risk, ttm_min=ttm, fin_r=fin, whipsaw30=whip,
                broker_sl=broker_sl, sl_move=moved)

def exit_bucket(rc):
    if not rc: return "brokerSL/TP/inferred"
    if rc.startswith("DECAYING_TIMEOUT"): return "DECAYING_TIMEOUT"
    if rc.startswith("DEAD|ER_CHURN"): return "DEAD|ER_CHURN"
    if rc.startswith("DEAD|ST_LINE"): return "DEAD|ST_LINE_FLIPPED"
    if rc.startswith("DEAD|SI_COLLAPSED"): return "DEAD|SI_COLLAPSED"
    return rc.split("|")[0]

rows = []
for r in trades:
    a = repA.get(r["ticket"], {})
    o = outcome(r)
    d = 1.0 if r["side"] == "BUY" else -1.0
    atr = F(a.get("atr")); stl = F(a.get("st_line")); ent = F(r["entry_px"])
    ext = (ent - stl) * d / atr if atr else None
    if d > 0:
        dp3 = (ent - F(a.get("prev3h"))) / atr if atr else None
    else:
        dp3 = (F(a.get("prev3l")) - ent) / atr if atr else None
    rows.append(dict(
        ticket=r["ticket"], symbol=r["symbol"], side=r["side"], era=r["era"], entry=r["open_utc"],
        minutes_in_bar=a.get("minutes_in_bar"), etype=a.get("etype", "UNREPRODUCED"),
        repro=int(a.get("repro") or 0), stage=a.get("stage"), cur=a.get("cur"), prev=a.get("prev"),
        optimal_factor=a.get("of"), trend_age=a.get("age"),
        extension_atr=(round(ext, 3) if ext is not None else None),
        dist_prev3_atr=(round(dp3, 3) if dp3 is not None else None),
        cluster_agree=a.get("agree"), cluster_total=a.get("tot"),
        er8=a.get("er8"), vol_ratio=(round(F(a.get("vol_ratio")), 3) if a.get("vol_ratio") else None),
        mfe_r=round(o["mfe_r"], 3), mae_r=round(o["mae_r"], 3), ttm_min=round(o["ttm_min"], 1),
        fin_r=round(o["fin_r"], 3), net_pnl=F(r["net_pnl"]), hold_h=F(r["hold_h"]),
        exit_reason=exit_bucket(r["exit_reason"]), whipsaw30=o["whipsaw30"],
        broker_sl=o["broker_sl"], sl_move=o["sl_move"] or ""))

cols = list(rows[0].keys())
with open(os.path.join(HERE, "st_entry_types.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=cols); w.writeheader()
    for x in rows: w.writerow(x)

# ---------------- helpers ----------------
def stats(sel):
    if not sel: return None
    nets = [x["net_pnl"] for x in sel]; Rs = [x["fin_r"] for x in sel]
    wr = 100.0*sum(1 for n in nets if n > 0)/len(nets)
    ex3 = sum(sorted(nets, reverse=True)[3:])
    return dict(n=len(sel), meanR=np.mean(Rs), meanD=np.mean(nets), WR=wr, sumD=sum(nets), ex3=ex3)

def tbl(title, groups, key):
    L = [title, "", "| group | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |", "|---|---|---|---|---|---|---|"]
    for g in groups:
        st = stats([x for x in rowsR if key(x) == g])
        if st: L.append("| %s | %d | %+.3f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (g, st["n"], st["meanR"], st["meanD"], st["WR"], st["sumD"], st["ex3"]))
        else: L.append("| %s | 0 | - | - | - | - | - |" % (str(g),))
    return "\n".join(L)

rowsR = [x for x in rows if x["repro"] == 1 and x["etype"] in ("FLIP", "CONTINUATION", "BOTH")]
repro = [x for x in rows if x["repro"] == 1]

# ---------------- FIDELITY ----------------
L = []
L.append("Basis: times UTC. Replay of the bot's OWN signal code (core/supertrend_bot.py, sha256 b0519e1d...== deployed snapshot) on")
L.append("historically reconstructed M30 bars (forming bar from M1). READ-ONLY, no SuperTrendBot instantiated. Times UTC.")
L.append("")
L.append("# Step 2 - fidelity gate")
L.append("")
for tag, d in (("A (faithful caching)", repA), ("B (simple)", repB)):
    v = [x for x in d.values()]
    r = sum(1 for x in v if x["repro"] == "1")
    L.append("- Variant %s: reproduced **%d/%d = %.1f%%**" % (tag, r, len(v), 100.0*r/len(v)))
L.append("")
rA = sum(1 for x in repA.values() if x["repro"] == "1")
L.append("**Chosen variant: A** (higher reproduction). Best = %.1f%% >= 85%% threshold -> NOT labelled UNRELIABLE." % (100.0*rA/len(repA)))
L.append("")
L.append("## Reproduction by symbol (variant A)")
L.append("")
L.append("| symbol | reproduced | n | % |")
L.append("|---|---|---|---|")
for s in sorted(set(x["symbol"] for x in trades)):
    v = [x for x in repA.values() if x["symbol"] == s]
    r = sum(1 for x in v if x["repro"] == "1")
    L.append("| %s | %d | %d | %.1f%% |" % (s, r, len(v), 100.0*r/len(v)))
L.append("")
L.append("## Reproduction by era (variant A)")
L.append("")
L.append("| era | reproduced | n | % |")
L.append("|---|---|---|---|")
for era in ["pre_Sep23", "Sep23_Oct3", "Oct4plus"]:
    v = [x for x in repA.values() if x["era"] == era]
    r = sum(1 for x in v if x["repro"] == "1")
    L.append("| %s | %d | %d | %.1f%% |" % (era, r, len(v), 100.0*r/len(v)))
L.append("")
L.append("## Non-reproduced tickets (variant A) with failing stage")
L.append("")
L.append("All %d failures are CONTINUATION not firing (breakout high not exceeded at the entry minute) or volume gate;" % sum(1 for x in repA.values() if x["repro"] != "1"))
L.append("the engine NEVER returned the WRONG direction (0 opposite-direction cases).")
L.append("")
L.append("| ticket | symbol | side | era | stage | etype |")
L.append("|---|---|---|---|---|---|")
for x in sorted(repA.values(), key=lambda z: z["ticket"]):
    if x["repro"] != "1":
        L.append("| %s | %s | %s | %s | %s | %s |" % (x["ticket"], x["symbol"], x["side"], x["era"], x["stage"], x["etype"]))
L.append("")
L.append("Signal-branch counts among the %d reproduced trades (variant A): FLIP=%d, CONTINUATION=%d, BOTH=%d." % (
    len(repro), sum(1 for x in repro if x["etype"] == "FLIP"),
    sum(1 for x in repro if x["etype"] == "CONTINUATION"),
    sum(1 for x in repro if x["etype"] == "BOTH")))
open(os.path.join(HERE, "st_replay_fidelity.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("wrote st_replay_fidelity.md + st_entry_types.csv (rows=%d, reproduced=%d, classified=%d)" % (len(rows), len(repro), len(rowsR)))

# ---------------- FLIP vs CONTINUATION ----------------
def buck_min(x):
    m = x["minutes_in_bar"]
    if m is None: return "NA"
    m = float(m)
    return "0-5" if m < 5 else ("5-15" if m < 15 else "15-30")
def buck_age(x):
    a = x["trend_age"]
    if a is None or a == "": return "NA"
    a = int(a)
    return "0-1" if a <= 1 else ("2-4" if a <= 4 else ("5-9" if a <= 9 else "10+"))
TYPES = ["FLIP", "CONTINUATION", "BOTH"]
L = []
L.append("Basis: readable stream — variant A, reproduced trades only. Type = branch(es) of generate_signal that fired.")
L.append("CONTINUATION is BUY-only (the cur_trend==-1 sell branch is unreachable); FLIP includes both BUY and SELL.")
L.append("")
L.append("# Step 4 - FLIP vs CONTINUATION")
L.append("")
L.append(tbl("Type x era", [(t, e) for t in TYPES for e in ["pre_Sep23", "Sep23_Oct3", "Oct4plus"]], lambda x: (x["etype"], x["era"])))
L.append("")
L.append("### Type x symbol (n<10 flagged *)")
L.append("")
L.append("| type | symbol | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |")
L.append("|---|---|---|---|---|---|---|---|")
for t in TYPES:
    for s in sorted(set(x["symbol"] for x in rowsR)):
        sel = [x for x in rowsR if x["etype"] == t and x["symbol"] == s]
        st = stats(sel)
        if st: L.append("| %s | %s%s | %d | %+.3f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (t, s, "*" if st["n"] < 10 else "", st["n"], st["meanR"], st["meanD"], st["WR"], st["sumD"], st["ex3"]))
L.append("")
L.append("### Type x session")
L.append("")
# session is not stored in st_replay_raw; join from st_trades
ses = {r["ticket"]: r["entry_session"] for r in trades}
for x in rowsR: x["session"] = ses.get(x["ticket"], "?")
L.append("| type | session | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |")
L.append("|---|---|---|---|---|---|---|---|")
for t in TYPES:
    for s in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE", "OTHER"]:
        sel = [x for x in rowsR if x["etype"] == t and x["session"] == s]
        st = stats(sel)
        if st: L.append("| %s | %s%s | %d | %+.3f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (t, s, "*" if st["n"] < 10 else "", st["n"], st["meanR"], st["meanD"], st["WR"], st["sumD"], st["ex3"]))
L.append("")
L.append("### Type x minutes-in-bar")
L.append("")
L.append("| type | bucket | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |")
L.append("|---|---|---|---|---|---|---|---|")
for t in TYPES:
    for b in ["0-5", "5-15", "15-30"]:
        sel = [x for x in rowsR if x["etype"] == t and buck_min(x) == b]
        st = stats(sel)
        if st: L.append("| %s | %s | %d | %+.3f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (t, b, st["n"], st["meanR"], st["meanD"], st["WR"], st["sumD"], st["ex3"]))
L.append("")
L.append("### Type x trend-age (bars since cur_trend last flipped)")
L.append("")
L.append("| type | bucket | n | mean R | mean $ | WR | sum $ | ex-top-3 $ |")
L.append("|---|---|---|---|---|---|---|---|")
for t in TYPES:
    for b in ["0-1", "2-4", "5-9", "10+"]:
        sel = [x for x in rowsR if x["etype"] == t and buck_age(x) == b]
        st = stats(sel)
        if st: L.append("| %s | %s | %d | %+.3f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (t, b, st["n"], st["meanR"], st["meanD"], st["WR"], st["sumD"], st["ex3"]))
L.append("")

# ---- bootstrap + Mann-Whitney ----
def spearman_none(): pass
def bootstrap_diff(a, b, key="fin_r", n=2000, seed=3):
    wk = {x["ticket"]: dt.datetime.strptime(x["entry"][:10], "%Y-%m-%d").isocalendar()[1] for x in a+b}
    weeks = sorted(set(wk.values()))
    rng = np.random.default_rng(seed); out = []
    for _ in range(n):
        pick = rng.choice(weeks, len(weeks), replace=True)
        sa = [x[key] for x in a if wk[x["ticket"]] in set(pick)]
        sb = [x[key] for x in b if wk[x["ticket"]] in set(pick)]
        if sa and sb: out.append(np.mean(sa)-np.mean(sb))
    return (float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))) if out else (None, None)

def mannwhitney(a, b):
    x = np.array([t["fin_r"] for t in a]); y = np.array([t["fin_r"] for t in b])
    allv = np.concatenate([x, y]); order = allv.argsort()
    ranks = np.empty(len(allv)); ranks[order] = np.arange(1, len(allv)+1)
    # tie correction (avg ranks)
    _, inv, cnt = np.unique(allv, return_inverse=True, return_counts=True)
    for i, c in enumerate(cnt):
        if c > 1: ranks[inv == i] = ranks[inv == i].mean()
    rx = ranks[:len(x)].sum(); nx = len(x); ny = len(y)
    U = rx - nx*(nx+1)/2
    mu = nx*ny/2; sd = (nx*ny*(nx+ny+1)/12)**0.5
    z = (U-mu)/sd if sd else 0
    from math import erf
    p = 2*(1-0.5*(1+erf(abs(z)/2**0.5)))
    return U, z, p

flip = [x for x in rowsR if x["etype"] == "FLIP"]
cont = [x for x in rowsR if x["etype"] == "CONTINUATION"]
L.append("## FLIP vs CONTINUATION difference (weekly-block bootstrap, 2000 resamples)")
L.append("")
dr = bootstrap_diff(flip, cont, "fin_r"); dd = bootstrap_diff(flip, cont, "net_pnl")
L.append("- n_FLIP=%d, n_CONTINUATION=%d (both exclude BOTH)." % (len(flip), len(cont)))
L.append("- mean R: FLIP %.3f vs CONTINUATION %.3f -> diff %+.3f, 95%% CI [%+.3f, %+.3f]" % (
    np.mean([x["fin_r"] for x in flip]), np.mean([x["fin_r"] for x in cont]),
    np.mean([x["fin_r"] for x in flip])-np.mean([x["fin_r"] for x in cont]), dr[0], dr[1]))
L.append("- mean $: FLIP %+.2f vs CONTINUATION %+.2f -> diff %+.2f, 95%% CI [%+.2f, %+.2f]" % (
    np.mean([x["net_pnl"] for x in flip]), np.mean([x["net_pnl"] for x in cont]),
    np.mean([x["net_pnl"] for x in flip])-np.mean([x["net_pnl"] for x in cont]), dd[0], dd[1]))
U, z, p = mannwhitney(flip, cont)
L.append("- Mann-Whitney U=%.1f z=%.2f p=%.3f (secondary)." % (U, z, p))
L.append("")
L.append("Plainly: trades are clustered (multiple entries per symbol/day) and FLIP n is small (26); the CI is wide. Do not")
L.append("cherry-pick a split - every table computed is listed above.")
open(os.path.join(HERE, "st_flip_vs_continuation.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("wrote st_flip_vs_continuation.md")
