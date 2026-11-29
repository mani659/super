"""replay_tf.py (research/w13_st_probe3) READ-ONLY.
Controlled M30-vs-M5 comparison of the SAME SuperTrend signal logic (verbatim st_engine).
Identical risk geometry (SL = 1.5 x ATR_M30, TP = 3.4R); only the signal timeframe changes.
Forward-simulated on M1. Times UTC.  Window 2026-08-17..2026-10-16.
"""
import sys, os, csv, pickle, calendar, datetime as dt, time
sys.path.insert(0, r"C:\Users\ABRAR\AppData\Local\Temp\opencode\mplibs")
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans
from st_engine import Config, Engine, build_df

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
raw = pickle.load(open(os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl"), "rb"))
def e(s): return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())
LO, HI = e("2026-08-17 00:00:00"), e("2026-10-16 23:59:59")
SYMS = sorted(set(k[0] for k in raw["rates"] if k[1] == "M30"))
HORIZON = 48*3600
STOP_ATR = 1.5
TP_R = 3.4

M1 = {}
for s in SYMS:
    a = raw["rates"][(s, "M1")]
    M1[s] = (a["time"].astype(np.int64), a["high"].astype(float), a["low"].astype(float), a["close"].astype(float))
ATRM = {}
for s in SYMS:
    a = raw["rates"][(s, "M30")]; cfg = Config(symbol=s)
    df = build_df(a, None, cfg)
    tm = df.index.values.astype("datetime64[s]").astype(np.int64)
    ATRM[s] = (tm, df["atr"].to_numpy(float))

def atr_m30(s, ts):
    tm, av = ATRM[s]; i = int(np.searchsorted(tm, ts)) - 1
    return av[i] if 0 <= i < len(av) else np.nan

def make_tf(s, TF):
    if TF != "M5":
        return raw["rates"][(s, TF)]
    import pandas as pd
    a = raw["rates"][(s, "M1")]
    df = pd.DataFrame(dict(open=a["open"].astype(float), high=a["high"].astype(float),
                           low=a["low"].astype(float), close=a["close"].astype(float),
                           tick_volume=a["tick_volume"].astype(float)))
    df.index = pd.to_datetime(a["time"], unit="s")
    r = df.resample("5min").agg(dict(open="first", high="max", low="min", close="last", tick_volume="sum")).dropna()
    out = np.zeros(len(r), dtype=[("time", "<i8"), ("open", "<f8"), ("high", "<f8"),
                                  ("low", "<f8"), ("close", "<f8"), ("tick_volume", "<i8")])
    out["time"] = r.index.values.astype("datetime64[s]").astype(np.int64)
    out["open"] = r["open"].values; out["high"] = r["high"].values
    out["low"] = r["low"].values; out["close"] = r["close"].values
    out["tick_volume"] = r["tick_volume"].values
    return out

def race_and_heat(s, entry_ts, d, ent, sl, tp):
    t, hi, lo, cl = M1[s]
    i0 = int(np.searchsorted(t, entry_ts)); j = int(np.searchsorted(t, entry_ts + HORIZON))
    if j <= i0: return None
    sh = hi[i0:j]; sl_ = lo[i0:j]
    risk = abs(ent - sl)
    if d > 0:
        tp_hit = sh >= tp; stop_hit = sl_ <= sl
    else:
        tp_hit = sl_ <= tp; stop_hit = sh >= sl
    itp = int(np.argmax(tp_hit)) if tp_hit.any() else 10**9
    ist = int(np.argmax(stop_hit)) if stop_hit.any() else 10**9
    if itp == 10**9 and ist == 10**9:
        res = "timeout"; R = (cl[min(j, len(cl))-1] - ent) * d / risk
    elif itp < ist:
        res = "TP"; R = TP_R
    else:
        res = "SL"; R = -1.0
    # heat: adverse excursion (R) before first +1R favourable
    d1 = (hi[i0:j] - ent)/risk if d > 0 else (ent - lo[i0:j])/risk     # favourable
    a1 = (ent - lo[i0:j])/risk if d > 0 else (hi[i0:j] - ent)/risk     # adverse
    k1 = int(np.argmax(d1 >= 1.0)) if (d1 >= 1.0).any() else None
    if k1 is not None:
        heat = a1[:k1+1].max()
        nbar = k1
    else:
        heat = a1.max(); nbar = len(a1)
    return res, R, heat, nbar

def kmeans1d(x, k=3, iters=20):
    x = np.asarray(x, float); xs = np.sort(x)
    c = np.quantile(xs, [0.15, 0.5, 0.85])
    for _ in range(iters):
        lab = np.argmin(np.abs(x[:, None] - c[None, :]), axis=1)
        nc = c.copy()
        for j in range(k):
            m = lab == j
            if m.any(): nc[j] = x[m].mean()
        if np.allclose(nc, c): break
        c = nc
    return lab, c

def run_tf(s, TF):
    a = make_tf(s, TF); cfg = Config(symbol=s); eng = Engine(cfg)
    df = build_df(a, None, cfg)
    if len(df) < 260: return []
    sts = eng.calculate_supertrends(df)
    factors = sorted(sts.keys())
    trend = {f: np.asarray(sts[f]["trend"]) for f in factors}
    vap = np.array([sts[f]["vol_adj_perf"] for f in factors])          # (9, N)
    close = df["close"].to_numpy(float); high = df["high"].to_numpy(float)
    vol = df["tick_volume"].to_numpy(float); vma = df["volume_ma"].to_numpy(float)
    atr = df["atr"].to_numpy(float)
    tm = df.index.values.astype("datetime64[s]").astype(np.int64)
    rm = np.array([np.convolve(vap[k], np.ones(100)/100, mode="full")[:len(tm)] for k in range(len(factors))])
    out = []; prev_dir = None
    for i in range(250, len(tm)):
        ts = int(tm[i])
        if not (LO <= ts <= HI): continue
        scores = rm[:, i]
        lab, cen = kmeans1d(scores)
        order = np.argsort(cen); best = order[2]
        cfs = [factors[j] for j, l in enumerate(lab) if l == best]
        of = float(np.mean(cfs)) if cfs else factors[int(np.argmax(scores))]
        fk = min(factors, key=lambda x: abs(x - of))
        cur = int(trend[fk][i]); prev = int(trend[fk][i-1])
        gated = vol[i] > vma[i]*cfg.volume_multiplier
        sig = None; stage = ""
        if gated:
            if cur > prev: sig, stage = 1, "flip"
            elif cur < prev: sig, stage = -1, "flip"
            elif cur == 1:
                agree = sum(1 for g in factors if int(trend[g][i]) == 1)
                if agree >= max(3, len(factors)//3) and close[i] > high[i-3:i].max():
                    sig, stage = 1, "cont"
        if sig is not None and sig != prev_dir:
            ent = close[i]; d = 1.0*sig
            for geom, sd in (("m30atr", STOP_ATR*atr_m30(s, ts)), ("tfatr", STOP_ATR*atr[i])):
                if sd is None or np.isnan(sd) or sd <= 0: continue
                sl = ent - d*sd; tp = ent + d*TP_R*sd
                r = race_and_heat(s, ts, d, ent, sl, tp)
                if r:
                    res, R, heat, nbar = r
                    out.append(dict(symbol=s, tf=TF, geom=geom, ts=ts, dir=sig, stage=stage, of=of,
                                    res=res, R=R, heat_R=heat, bars_to_1R=nbar))
        prev_dir = sig if sig is not None else None
    return out

t0 = time.time()
ALL = {}
for TF in ("M30", "M5"):
    rows = []
    for s in SYMS:
        rows += run_tf(s, TF)
        print("  %s %s done  cumulative=%d  (%.0fs)" % (TF, s, len(rows), time.time()-t0))
    ALL[TF] = rows
    print("== %s total entries: %d" % (TF, len(rows)))

def summ(rows):
    if not rows: return None
    n = len(rows); tp = sum(1 for r in rows if r["res"] == "TP"); sl = sum(1 for r in rows if r["res"] == "SL")
    Rs = [r["R"] for r in rows]; heats = [r["heat_R"] for r in rows]
    flips = sum(1 for r in rows if r["stage"] == "flip")
    return dict(n=n, ents_per_day=n/61.0, tp=tp, sl=sl, tmo=n-tp-sl,
                TPpct=100.0*tp/n, SLpct=100.0*sl/n, WR=100.0*sum(1 for R in Rs if R > 0)/n,
                meanR=np.mean(Rs), sumR=np.sum(Rs), heat=np.median(heats), flip_pct=100.0*flips/n)

print("\n" + "="*104)
print("CONTROLLED M30 vs M5 REPLAY  (same verbatim logic; TP=3.4R; M1 forward; 48h cap)")
print("geom 'm30atr' = SL 1.5xATR_M30 for BOTH (same risk in $) | 'tfatr' = SL 1.5x own-timeframe ATR")
print("="*104)
print("%-6s %-7s %7s %9s %7s %7s %7s %7s %8s %8s %8s" % ("TF", "geom", "n", "per_day", "TP%", "SL%", "WR%", "flip%", "meanR", "sumR", "heatR"))
def summ(rows):
    if not rows: return None
    n = len(rows); tp = sum(1 for r in rows if r["res"] == "TP"); sl = sum(1 for r in rows if r["res"] == "SL")
    Rs = [r["R"] for r in rows]; heats = [r["heat_R"] for r in rows]
    flips = sum(1 for r in rows if r["stage"] == "flip")
    return dict(n=n, per_day=n/61.0, TPpct=100.0*tp/n, SLpct=100.0*sl/n, WR=100.0*sum(1 for R in Rs if R > 0)/n,
                meanR=np.mean(Rs), sumR=np.sum(Rs), heat=np.median(heats), flip_pct=100.0*flips/n)
RES = {}
for TF in ("M30", "M5"):
    for geom in ("m30atr", "tfatr"):
        rows = [r for r in ALL[TF] if r["geom"] == geom]
        s = summ(rows); RES[(TF, geom)] = s
        print("%-6s %-7s %7d %9.1f %7.1f %7.1f %7.1f %7.1f %+8.3f %+8.1f %8.2f" % (
            TF, geom, s["n"], s["per_day"], s["TPpct"], s["SLpct"], s["WR"], s["flip_pct"], s["meanR"], s["sumR"], s["heat"]))
print("\nInterpretation: compare TP% and meanR across TF *within the same geometry row-group.")
print(" - 'm30atr': same $ risk per trade -> tests entry timing alone.")
print(" - 'tfatr' : stop scaled to the entry timeframe's own noise -> tests edge per unit risk.")

pickle.dump(ALL, open(os.path.join(HERE, "replay_tf_raw.pkl"), "wb"))

# ===== CHART =====
fig, axes = plt.subplots(1, 3, figsize=(15, 4.8))
gx = np.arange(2); w = 0.38
def pairvals(key):
    return {TF: [RES[(TF, g)][key] for g in ("m30atr", "tfatr")] for TF in ("M30", "M5")}
# chart 1: TP-first %
ax = axes[0]; v = pairvals("TPpct")
ax.bar(gx - w/2, v["M30"], w, label="M30", color="#5b8ff9", edgecolor="k")
ax.bar(gx + w/2, v["M5"], w, label="M5", color="#5cb85c", edgecolor="k")
for i, g in enumerate(("m30atr", "tfatr")):
    ax.text(i-w/2, v["M30"][i]+0.4, "%.1f%%" % v["M30"][i], ha="center", fontsize=8)
    ax.text(i+w/2, v["M5"][i]+0.4, "%.1f%%" % v["M5"][i], ha="center", fontsize=8)
ax.set_xticks(gx); ax.set_xticklabels(["same $ risk\n(1.5xATR_M30)", "own-TF risk\n(1.5x own ATR)"]); ax.set_ylabel("TP-first %")
ax.set_title("Race: TP hit before SL"); ax.legend()
# chart 2: mean R
ax = axes[1]; v = pairvals("meanR")
ax.bar(gx - w/2, v["M30"], w, label="M30", color="#5b8ff9", edgecolor="k")
ax.bar(gx + w/2, v["M5"], w, label="M5", color="#5cb85c", edgecolor="k")
for i, g in enumerate(("m30atr", "tfatr")):
    ax.text(i-w/2, v["M30"][i]+(0.01 if v["M30"][i]>=0 else -0.03), "%+.3f" % v["M30"][i], ha="center", fontsize=8)
    ax.text(i+w/2, v["M5"][i]+(0.01 if v["M5"][i]>=0 else -0.03), "%+.3f" % v["M5"][i], ha="center", fontsize=8)
ax.axhline(0, color="k", lw=0.8); ax.set_xticks(gx); ax.set_xticklabels(["same $ risk", "own-TF risk"]); ax.set_title("Expectancy (mean R)"); ax.legend()
# chart 3: heat
ax = axes[2]; v = pairvals("heat")
ax.bar(gx - w/2, v["M30"], w, label="M30", color="#5b8ff9", edgecolor="k")
ax.bar(gx + w/2, v["M5"], w, label="M5", color="#5cb85c", edgecolor="k")
for i, g in enumerate(("m30atr", "tfatr")):
    ax.text(i-w/2, v["M30"][i]+0.02, "%.2f" % v["M30"][i], ha="center", fontsize=8)
    ax.text(i+w/2, v["M5"][i]+0.02, "%.2f" % v["M5"][i], ha="center", fontsize=8)
ax.set_xticks(gx); ax.set_xticklabels(["same $ risk", "own-TF risk"]); ax.set_ylabel("median heat (R)"); ax.set_title("Entry heat (lower = cleaner)"); ax.legend()
plt.suptitle("M30 vs M5 — same signal logic, two risk geometries", fontsize=12)
plt.tight_layout(); plt.savefig(os.path.join(HERE, "chart7_m30_vs_m5.png"), dpi=115); plt.close()
print("\nchart7_m30_vs_m5.png  |  replay_tf_raw.pkl")
