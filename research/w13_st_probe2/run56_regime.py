"""run56_regime.py (research/w13_st_probe2) READ-ONLY.
Step 5 (independent Wilder ADX(14) + Kaufman ER(20) on H1) + Step 6 (weekly H1 ADX>25 share)
-> st_regime_independent.md
"""
import sys, os, datetime as dt
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
from common import load, arr, t2e

HERE = os.path.dirname(os.path.abspath(__file__))
raw, trades = load()
info = raw["info"]

def wilder_adx(a, n=14):
    h = a["high"].astype(float); l = a["low"].astype(float); c = a["close"].astype(float)
    N = len(a)
    tr = np.zeros(N); pdm = np.zeros(N); ndm = np.zeros(N)
    tr[0] = h[0] - l[0]
    for i in range(1, N):
        pc = c[i-1]; ph = h[i-1]; pl = l[i-1]
        tr[i] = max(h[i]-l[i], abs(h[i]-pc), abs(l[i]-pc))
        up = h[i]-ph; dn = pl-l[i]
        pdm[i] = up if (up > dn and up > 0) else 0.0
        ndm[i] = dn if (dn > up and dn > 0) else 0.0
    atr = np.full(N, np.nan); pd_ = np.full(N, np.nan); nd_ = np.full(N, np.nan); adx = np.full(N, np.nan)
    if N < 2*n+1: return np.full(N, np.nan)
    atr[n] = tr[1:n+1].sum(); pd_[n] = pdm[1:n+1].sum(); nd_[n] = ndm[1:n+1].sum()
    for i in range(n+1, N):
        atr[i] = atr[i-1] - atr[i-1]/n + tr[i]
        pd_[i] = pd_[i-1] - pd_[i-1]/n + pdm[i]
        nd_[i] = nd_[i-1] - nd_[i-1]/n + ndm[i]
    pdi = 100*pd_/atr; ndi = 100*nd_/atr
    dx = 100*np.abs(pdi-ndi)/np.where((pdi+ndi) == 0, np.nan, pdi+ndi)
    adx[2*n-1] = np.nanmean(dx[n:2*n])
    for i in range(2*n, N):
        adx[i] = (adx[i-1]*(n-1) + dx[i]) / n
    return adx

def kaufman_er(a, n=20):
    c = a["close"].astype(float); N = len(a)
    er = np.full(N, np.nan)
    for i in range(n, N):
        change = abs(c[i]-c[i-n]); vol = np.abs(np.diff(c[i-n:i+1])).sum()
        er[i] = change/vol if vol > 0 else 0.0
    return er

ADX = {}; ER = {}
for s in set(r["symbol"] for r in trades):
    a = arr(s, "H1", raw)
    ADX[s] = (a["time"].astype(np.int64), wilder_adx(a, 14))
    ER[s] = (a["time"].astype(np.int64), kaufman_er(a, 20))

def at_entry(sym, T, entry):
    t, v = T
    i = np.searchsorted(t + 3600, entry, side="right") - 1  # last H1 bar fully closed before entry
    return v[i] if 0 <= i < len(v) else np.nan

rows = []
for r in trades:
    e = t2e(r["open_utc"])
    ad = at_entry(r["symbol"], ADX[r["symbol"]], e)
    er = at_entry(r["symbol"], ER[r["symbol"]], e)
    rows.append(dict(r, adx=ad, er=er, net=float(r["net_pnl"])))

def bucket_adx(x):
    if np.isnan(x): return "NA"
    if x < 20: return "<20"
    if x < 25: return "20-25"
    if x < 35: return "25-35"
    return ">35"

def bucket_er(x):
    if np.isnan(x): return "NA"
    if x < 0.2: return "<0.2"
    if x < 0.35: return "0.2-0.35"
    if x < 0.5: return "0.35-0.5"
    return ">0.5"

ORDER = ["<20", "20-25", "25-35", ">35"]
EORDER = ["<0.2", "0.2-0.35", "0.35-0.5", ">0.5"]

def stats(sel):
    if not sel: return (0, 0.0, 0.0, 0.0)
    nets = [x["net"] for x in sel]
    wr = 100.0*sum(1 for x in nets if x > 0)/len(nets)
    return (len(sel), sum(nets), np.mean(nets), wr)

def extop(sel, k=3):
    return sorted(sel, key=lambda x: x["net"], reverse=True)[k:]

L = []
L.append("Basis: times UTC. Independent indicators from H1 CLOSED bars per OWN symbol (MT5 read-only).")
L.append("ST = 'SuperTrend Bot v2.2'. Window Aug 17 - Oct 16 2026. ADX=Wilder(14), ER=Kaufman(20).")
L.append("")
L.append("# Step 5 - independent regime (Wilder ADX(14) on H1 at entry)")
L.append("")
L.append("## P&L by ADX bucket")
L.append("")
L.append("| bucket | n | net $ | avg $ | WR | net ex-top3 | net ex-XAUUSDm |")
L.append("|---|---|---|---|---|---|---|")
for b in ORDER:
    sel = [x for x in rows if bucket_adx(x["adx"]) == b]
    n, net, avg, wr = stats(sel)
    _, e3, _, _ = stats(extop(sel))
    _, ex, _, _ = stats([x for x in sel if x["symbol"] != "XAUUSDm"])
    L.append("| %s | %d | %+.2f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (b, n, net, avg, wr, e3, ex))
na = [x for x in rows if np.isnan(x["adx"])]
L.append("| NA | %d |" % len(na))
L.append("")
L.append("## P&L by Kaufman ER bucket (secondary)")
L.append("")
L.append("| bucket | n | net $ | avg $ | WR | net ex-top3 | net ex-XAUUSDm |")
L.append("|---|---|---|---|---|---|---|")
for b in EORDER:
    sel = [x for x in rows if bucket_er(x["er"]) == b]
    n, net, avg, wr = stats(sel)
    _, e3, _, _ = stats(extop(sel))
    _, ex, _, _ = stats([x for x in sel if x["symbol"] != "XAUUSDm"])
    L.append("| %s | %d | %+.2f | %+.2f | %.0f%% | %+.2f | %+.2f |" % (b, n, net, avg, wr, e3, ex))
L.append("")
L.append("## Reference: your prior H4-layer0 label bucketing (from w13_st_probe) vs independent ADX")
L.append("")
# cross-tab of ADX bucket vs prior regime label
ct = {}
for x in rows:
    key = (x["entry_regime"] or "NA", bucket_adx(x["adx"]))
    ct.setdefault(key, [0, 0.0]); ct[key][0] += 1; ct[key][1] += x["net"]
L.append("| ST log regime | ADX<20 | ADX20-25 | ADX25-35 | ADX>35 |")
L.append("|---|---|---|---|---|")
for reg in (["RANGING", "TRENDING", "EXHAUSTION"] if False else ["RANGING", "TRENDING", "EXHAUSTION", "NA"]):
    cells = []
    for b in ORDER:
        n, net = ct.get((reg, b), [0, 0.0])
        cells.append("%d/%+.0f" % (n, net))
    L.append("| %s | %s |" % (reg, " | ".join(cells)))
L.append("")
L.append("Note: 'ex-top3' drops the 3 largest net-$ trades WITHIN the bucket.")
L.append("")

# ---- Step 6 ----
L.append("# Step 6 - weekly trending share (H1 ADX>25, independent) vs weekly ST net $")
L.append("")
syms = sorted(set(r["symbol"] for r in trades))
weeks = sorted(set(dt.datetime.strptime(r["close_utc"][:10], "%Y-%m-%d").isocalendar()[1] for r in trades))
# weekly net per symbol
netw = {}
for r in rows:
    w = dt.datetime.strptime(r["close_utc"][:10], "%Y-%m-%d").isocalendar()[1]
    netw[(w, r["symbol"])] = netw.get((w, r["symbol"]), 0.0) + r["net"]
# weekly ADX>25 share per symbol from H1 bars
sharew = {}
for s in syms:
    t, adx = ADX[s]
    for i in range(len(t)):
        if np.isnan(adx[i]): continue
        w = dt.datetime.fromtimestamp(int(t[i])).isocalendar()[1]
        if w < 34 or w > 42: continue
        sharew.setdefault((w, s), [0, 0]); sharew[(w, s)][1] += 1
        if adx[i] > 25: sharew[(w, s)][0] += 1
L.append("## Weekly H1 ADX>25 share per symbol")
L.append("")
L.append("| wk | " + " | ".join(syms) + " |")
L.append("|---"*(len(syms)+1)+"|")
for w in weeks:
    cells = []
    for s in syms:
        c = sharew.get((w, s))
        cells.append("%.0f%%" % (100.0*c[0]/c[1]) if c and c[1] else "-")
    L.append("| %d | " % w + " | ".join(cells) + " |")
L.append("")

def spearman(xs, ys):
    def rank(v):
        idx = sorted(range(len(v)), key=lambda i: v[i]); r = [0]*len(v); i = 0
        while i < len(idx):
            j = i
            while j+1 < len(idx) and v[idx[j+1]] == v[idx[i]]: j += 1
            avg = (i+j)/2.0+1
            for k in range(i, j+1): r[idx[k]] = avg
            i = j+1
        return r
    rx = rank(xs); ry = rank(ys); n = len(xs); mx = sum(rx)/n; my = sum(ry)/n
    num = sum((rx[i]-mx)*(ry[i]-my) for i in range(n))
    den = (sum((rx[i]-mx)**2 for i in range(n))*sum((ry[i]-my)**2 for i in range(n)))**0.5
    return num/den if den else 0.0

L.append("## Spearman rho: weekly net $ vs weekly ADX>25 share")
L.append("")
L.append("| scope | n weeks | rho |")
L.append("|---|---|---|")
px = []; py = []
for s in syms:
    xs = []; ys = []
    for w in weeks:
        c = sharew.get((w, s))
        if not c or c[1] < 20: continue
        xs.append(c[0]/c[1]); ys.append(netw.get((w, s), 0.0))
    if len(xs) >= 5:
        L.append("| %s | %d | %+.2f |" % (s, len(xs), spearman(xs, ys)))
    px += xs; py += ys
L.append("| **pooled** | %d | %+.2f |" % (len(px), spearman(px, py) if len(px) > 2 else 0))
L.append("")
L.append("Plainly: n=9 weekly points per symbol (pooled ~99 symbol-weeks) is THIN. Correlation at weekly")
L.append("resolution over one 2-month window cannot establish a regime edge; treat rho as weak/indicative only.")
open(os.path.join(HERE, "st_regime_independent.md"), "w", encoding="utf-8").write("\n".join(L) + "\n")
print("st_regime_independent.md written")
