"""w14_placebo.py -- READ-ONLY placebo / ablation study of SuperTrend entries.

Pre-registered in research/w14_placebo/PREREG.md (hashes printed before the run).
No MetaTrader5 import. No terminal process. Cached inputs only.
Reads: research/w13_st_probe/st_trades.csv, research/w13_st_probe2/raw.pkl,
       research/w13_st_probe3/st_engine.py.
"""
import sys, os, csv, json, pickle, calendar, datetime as dt, time
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np
import talib
from sklearn.cluster import KMeans

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
RAW = os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl")
STCSV = os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv")
sys.path.insert(0, os.path.join(ROOT, "research", "w13_st_probe3"))
from st_engine import Config, Engine, build_df          # noqa: E402

OUT = os.path.join(HERE, "raw")
os.makedirs(OUT, exist_ok=True)
SEED = 20261026
SMOKE = "--smoke" in sys.argv
NSETS = 3 if SMOKE else 2000
NBOOT = 50 if SMOKE else 5000
SILENT = False
T0 = time.time()
LOG = []


def P(*a):
    s = " ".join(str(x) for x in a)
    if not SILENT:
        print(s)
    LOG.append(s)


def t2e(s):
    return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())


def iso_week(ts):
    return dt.datetime.utcfromtimestamp(ts).isocalendar()[1]


# ---------------------------------------------------------------- load
raw = pickle.load(open(RAW, "rb"))
INFO = raw["info"]
trades_all = list(csv.DictReader(open(STCSV, encoding="utf-8")))
for r in trades_all:
    r["o"] = t2e(r["open_utc"]); r["c"] = t2e(r["close_utc"])
    r["e"] = float(r["entry_px"]); r["d"] = 1.0 if r["side"] == "BUY" else -1.0
    r["hold"] = r["c"] - r["o"]
BUY = [r for r in trades_all if r["side"] == "BUY"]
SYMS = sorted({r["symbol"] for r in trades_all})
BUY_BY_SYM = {s: [r for r in BUY if r["symbol"] == s] for s in SYMS}

M1, A15, A30 = {}, {}, {}
for s in SYMS:
    a = raw["rates"][(s, "M1")]
    M1[s] = dict(T=a["time"].astype(np.int64), O=a["open"].astype(float),
                 H=a["high"].astype(float), L=a["low"].astype(float),
                 C=a["close"].astype(float))
    m15 = raw["rates"][(s, "M15")]
    A15[s] = dict(T=m15["time"].astype(np.int64),
                  A=talib.ATR(m15["high"].astype(float), m15["low"].astype(float),
                              m15["close"].astype(float), timeperiod=14))
    m30 = raw["rates"][(s, "M30")]
    A30[s] = dict(T=m30["time"].astype(np.int64),
                  A=talib.ATR(m30["high"].astype(float), m30["low"].astype(float),
                              m30["close"].astype(float), timeperiod=14))

cfg = Config()          # effective live defaults (probe3 INPUTS.txt)
eng = Engine(cfg)


def atr_at(sym, tf, t):
    """ATR of the last bar FULLY CLOSED at or before t (tf in seconds)."""
    d = A15[sym] if tf == 900 else A30[sym]
    i = int(np.searchsorted(d["T"], t - tf, side="right")) - 1
    return float(d["A"][i]) if i >= 0 else np.nan


def geom(sym, t):
    """(SLdist, TPdist): 2 x ATR(M15), 5 x ATR(M30) at the entry minute."""
    return 2.0 * atr_at(sym, 900, t), 5.0 * atr_at(sym, 1800, t)


def usd_per_r(sym, sld):
    ti = INFO[sym]
    ts = ti["trade_tick_size"] or ti["point"]
    return (sld / ts) * ti["trade_tick_value"] * 0.01     # $ per 1R at 0.01 lot


# ---------------------------------------------------------------- simulator
def sim_buy(sym, t, entry, sld, tpd, cap_days=7):
    """SL/TP-only forward sim on M1 bid. Returns (R, outcome). SL-first tie-break."""
    m = M1[sym]
    T, H, L, C = m["T"], m["H"], m["L"], m["C"]
    sl, tp = entry - sld, entry + tpd
    i0 = int(np.searchsorted(T, t, side="left"))
    i_end = int(np.searchsorted(T, t + cap_days * 86400, side="right"))
    if i0 >= len(T) or i0 >= i_end:
        return np.nan, "NOBAR"
    j, chunk = i0, 240
    while j < i_end:
        k = min(j + chunk, i_end)
        a = L[j:k] <= sl
        b = H[j:k] >= tp
        ja, jb = a.any(), b.any()
        if ja or jb:
            ia = int(np.argmax(a)) if ja else 10 ** 9
            ib = int(np.argmax(b)) if jb else 10 ** 9
            if ia <= ib:
                return -1.0, "SL"
            return (tp - entry) / sld, "TP"
        j = k
        chunk = min(chunk * 4, 2016)
    jn = min(i_end, len(T)) - 1
    return (C[jn] - entry) / sld, "UNRES"


# ================================================================ STEP 0
P("=" * 96)
P("STEP 0 - FIDELITY GATES (must pass before any variant runs)")
P("=" * 96)

d2, unres = [], 0
for r in trades_all:
    m = M1[r["symbol"]]
    T, H, L, C = m["T"], m["H"], m["L"], m["C"]
    d, e = r["d"], r["e"]
    risk = abs(e - float(r["risk_sl"]))
    sl, tp = float(r["risk_sl"]), float(r["tp"])
    om = r["o"] - (r["o"] % 60)
    i0 = int(np.searchsorted(T, om, side="left"))
    i1 = int(np.searchsorted(T, r["o"] + 7 * 86400, side="right"))
    if i0 >= len(T):
        unres += 1
        continue
    lo, hi = L[i0:i1], H[i0:i1]
    if d > 0:
        si = int(np.argmax(lo <= sl)) if (lo <= sl).any() else 10 ** 9
        ti = int(np.argmax(hi >= tp)) if (hi >= tp).any() else 10 ** 9
    else:
        si = int(np.argmax(hi >= sl)) if (hi >= sl).any() else 10 ** 9
        ti = int(np.argmax(lo <= tp)) if (lo <= tp).any() else 10 ** 9
    if si <= ti and si < 10 ** 9:
        R = (sl - e) * d / risk
    elif ti < 10 ** 9:
        R = (tp - e) * d / risk
    else:
        R = (C[i1 - 1] - e) * d / risk
        unres += 1
    d2.append(R - (float(r["close_px"]) - e) * d / risk)
m2 = float(np.mean(d2))
ok2 = abs(m2 + 0.10) <= 0.02
P("0a probe2 variant (c) reproduction : n=%d  mean dR=%+.4f  unresolved=%d  -> %s"
  % (len(d2), m2, unres, "PASS" if ok2 else "FAIL"))


def forming_override(sym, bar_open, upto):
    m = M1[sym]
    sel = (m["T"] >= bar_open) & (m["T"] <= upto)
    if not sel.any():
        return None
    tv = raw["rates"][(sym, "M1")]["tick_volume"].astype(np.int64)[sel]
    return dict(open=float(m["O"][sel][0]), high=float(m["H"][sel].max()),
                low=float(m["L"][sel].min()), close=float(m["C"][sel][-1]),
                tick_volume=int(tv.sum()))


def replay_one(sym, bar_open, upto):
    a = raw["rates"][(sym, "M30")]
    t = a["time"].astype(np.int64)
    idx = int(np.searchsorted(t, bar_open))
    if idx >= len(t) or t[idx] != bar_open or idx < 250:
        return None
    win = a[max(0, idx - 999):idx + 1]
    ov = forming_override(sym, bar_open, upto)
    if ov is None:
        return None
    full = build_df(win, ov, cfg)
    if len(full) < 200:
        return None
    first = forming_override(sym, bar_open, bar_open + 30) or ov
    sts = eng.calculate_supertrends(build_df(win, first, cfg))
    of, _ = eng.perform_clustering(sts)
    sig, stage, info = eng.generate_signal(full, sts, of)
    return dict(sig=sig, of=of, stage=stage)


rep = 0
for r in trades_all:
    o = r["o"]
    res = replay_one(r["symbol"], o - (o % 1800), o - (o % 60))
    if res is not None and res["sig"] == (1 if r["side"] == "BUY" else -1):
        rep += 1
rate = rep / len(trades_all)
ok3 = abs(rate - 0.866) <= 0.02
P("0b probe3 variant-A fidelity        : %d/%d = %.1f%%  -> %s"
  % (rep, len(trades_all), 100 * rate, "PASS" if ok3 else "FAIL"))
if not (ok2 and ok3):
    P("ABORT: fidelity gate failed; no variant run (PREREG step 0 / note 11).")
    open(os.path.join(OUT, "step0_fidelity.txt"), "w", encoding="utf-8").write("\n".join(LOG) + "\n")
    sys.exit(1)
P("gates passed at %.1f s" % (time.time() - T0))

# ================================================================ A. REAL
P("")
P("=" * 96)
P("A. REAL BUY entries through the uniform simulator (SL 2xATR(M15), TP 5xATR(M30))")
P("=" * 96)
A, ABUY = [], []
for r in BUY:
    sld, tpd = geom(r["symbol"], r["o"])
    if not (np.isfinite(sld) and sld > 0) or not np.isfinite(tpd):
        continue
    R, oc = sim_buy(r["symbol"], r["o"], r["e"], sld, tpd)
    if not np.isfinite(R):
        continue
    A.append(dict(ticket=r["ticket"], symbol=r["symbol"], o=r["o"], era=r["era"], R=R,
                  out=oc, sld=sld, tpd=tpd, usd=usd_per_r(r["symbol"], sld)))
    ABUY.append(r)
Ra = np.array([x["R"] for x in A])
P("n=%d of %d BUY  mean R=%+.4f  median %+.4f  WR=%.1f%%  sd %.3f  sum $@0.01lot %+.2f"
  % (len(A), len(BUY), Ra.mean(), np.median(Ra), 100 * (Ra > 0).mean(),
     Ra.std(ddof=1), sum(x["R"] * x["usd"] for x in A)))
P("outcomes: SL %d | TP %d | UNRES %d"
  % (sum(1 for x in A if x["out"] == "SL"), sum(1 for x in A if x["out"] == "TP"),
     sum(1 for x in A if x["out"] == "UNRES")))
_dp = [abs(r["e"] - float(M1[r["symbol"]]["O"][int(np.searchsorted(
    M1[r["symbol"]]["T"], r["o"] - (r["o"] % 60), side="left"))])) / x["sld"]
       for r, x in zip(ABUY, A)]
P("entry-price check: median |fill - M1 open| = %.4f R (A uses the fill; B/C use the open)"
  % float(np.median(_dp)))

# ================================================================ trend series
win_lo = min(r["o"] for r in trades_all)
win_hi = max(r["o"] for r in trades_all)
ent_by_sym = {s: np.sort(np.array([r["o"] for r in trades_all if r["symbol"] == s])) for s in SYMS}


def trend_series(sym):
    """Per M30 bar: optimal-factor trend (default K-means) + the df used for signalling."""
    a = raw["rates"][(sym, "M30")]
    df = build_df(a, None, cfg)
    keys = sorted(eng.calculate_supertrends(df))
    sts = eng.calculate_supertrends(df)
    vap = np.stack([np.asarray(sts[k]["vol_adj_perf"], float) for k in keys])
    tr = np.stack([np.asarray(sts[k]["trend"]) for k in keys])
    n = len(df)
    # unit-safe epoch seconds (this pandas yields datetime64[s], not [ns])
    times = df.index.values.astype("datetime64[s]").astype(np.int64)
    tv = df["tick_volume"].to_numpy(float)
    vma = df["volume_ma"].to_numpy(float)
    gate = tv > vma * cfg.volume_multiplier
    opt = np.full(n, np.nan)
    for i in range(n):
        if not gate[i]:
            continue
        lo = max(0, i - 99)
        perf = vap[:, lo:i + 1].mean(axis=1)
        if len(set(perf.tolist())) < 3:
            opt[i] = keys[int(np.argmax(perf))]
            continue
        km = KMeans(n_clusters=3, random_state=42, n_init=10).fit(perf.reshape(-1, 1))
        target = np.argsort(km.cluster_centers_.flatten())[2]      # "Best"
        facs = [keys[k] for k, lab in enumerate(km.labels_) if lab == target]
        opt[i] = float(np.mean(facs)) if facs else keys[int(np.argmax(perf))]
    trend_opt = np.full(n, -1, int)
    for i in range(n):
        if np.isfinite(opt[i]):
            k = min(range(len(keys)), key=lambda j: abs(keys[j] - opt[i]))
            trend_opt[i] = int(tr[k, i])
    return dict(times=times, trend=trend_opt, df=df, sts=sts, keys=keys, gate=gate)


P("")
P("building per-symbol replayed trend series (default K-means config) ...")
TS = {s: trend_series(s) for s in SYMS}
P("  done at %.1f s" % (time.time() - T0))


def build_pools(sym, trend_only):
    m = M1[sym]
    T = m["T"]
    sel = (T >= win_lo) & (T <= win_hi)
    T = T[sel]
    hours = ((T % 86400) // 3600).astype(int)
    keep = np.ones(len(T), bool)
    ent = ent_by_sym[sym]
    j = np.searchsorted(ent, T)
    for off in (-1, 0):
        jj = np.clip(j + off, 0, len(ent) - 1)
        keep &= np.abs(T - ent[jj]) > 1800
    if trend_only:
        ts = TS[sym]
        bi = np.searchsorted(ts["times"], T - 1800, side="right") - 1
        up = np.zeros(len(T), bool)
        ok = bi >= 0
        up[ok] = ts["trend"][bi[ok]] == 1
        keep &= up
    return {h: T[(hours == h) & keep] for h in range(24)}


def run_placebo(trend_only, label):
    pools = {s: build_pools(s, trend_only) for s in SYMS}
    plan = [(r, pools[r["symbol"]][(r["o"] % 86400) // 3600]) for r in ABUY]
    empty = sum(1 for _, p in plan if len(p) == 0)
    idxs = [rng.integers(0, len(p), size=NSETS) if len(p) else None for _, p in plan]
    P("%s: %d scored trades, %d empty hour pools (dropped), sets=%d"
      % (label, len(plan), empty, NSETS))
    sets = []
    for si in range(NSETS):
        vals, syms_, eras_ = [], [], []
        for k, (r, pool) in enumerate(plan):
            if idxs[k] is None:
                continue
            t = int(pool[idxs[k][si]])
            m = M1[r["symbol"]]
            j = int(np.searchsorted(m["T"], t, side="left"))
            if j >= len(m["T"]) or m["T"][j] != t:
                continue
            sld, tpd = geom(r["symbol"], t)
            if not (np.isfinite(sld) and sld > 0) or not np.isfinite(tpd):
                continue
            R, oc = sim_buy(r["symbol"], t, float(m["O"][j]), sld, tpd)
            if not np.isfinite(R):
                continue
            vals.append(R); syms_.append(r["symbol"]); eras_.append(r["era"])
        sets.append(dict(vals=np.array(vals), syms=syms_, eras=eras_))
    means = np.array([s["vals"].mean() for s in sets])
    return dict(sets=sets, means=means, empty=empty)


rng = np.random.default_rng(SEED)

P("")
P("=" * 96)
P("B. PLACEBO-1 (random time, matched symbol + UTC hour, >30 min from any real ST entry)")
P("=" * 96)
Bp = run_placebo(False, "PLACEBO-1")
P("set means: mean %+.4f sd %.4f min %+.4f p5 %+.4f p50 %+.4f p95 %+.4f max %+.4f"
  % (Bp["means"].mean(), Bp["means"].std(ddof=1), Bp["means"].min(),
     np.percentile(Bp["means"], 5), np.percentile(Bp["means"], 50),
     np.percentile(Bp["means"], 95), Bp["means"].max()))
p95b = float(np.percentile(Bp["means"], 95))
P("REAL %+.4f vs PLACEBO-1 p95 %+.4f -> %s"
  % (Ra.mean(), p95b, "ABOVE" if Ra.mean() > p95b else "NOT above"))

P("")
P("=" * 96)
P("C. PLACEBO-2 (random time, trend-up only; real entry condition NOT required)")
P("=" * 96)
Cp = run_placebo(True, "PLACEBO-2")
P("set means: mean %+.4f sd %.4f min %+.4f p5 %+.4f p50 %+.4f p95 %+.4f max %+.4f"
  % (Cp["means"].mean(), Cp["means"].std(ddof=1), Cp["means"].min(),
     np.percentile(Cp["means"], 5), np.percentile(Cp["means"], 50),
     np.percentile(Cp["means"], 95), Cp["means"].max()))
p95c = float(np.percentile(Cp["means"], 95))
P("REAL %+.4f vs PLACEBO-2 p95 %+.4f -> %s"
  % (Ra.mean(), p95c, "ABOVE" if Ra.mean() > p95c else "NOT above"))

# ================================================================ E. BASELINE
P("")
P("=" * 96)
P("E. BASELINE (fixed hold = real duration, no stops; per-symbol buy & hold)")
P("=" * 96)
fh = []
for r in ABUY:
    m = M1[r["symbol"]]
    j = int(np.searchsorted(m["T"], r["c"], side="right")) - 1
    if j < 0:
        continue
    sld, _ = geom(r["symbol"], r["o"])
    fh.append(dict(R=(m["C"][j] - r["e"]) / sld, usd=usd_per_r(r["symbol"], sld)))
Rfh = np.array([x["R"] for x in fh])
P("fixed hold (same duration): n=%d mean R=%+.4f median %+.4f WR=%.1f%% sum $@0.01lot %+.2f"
  % (len(fh), Rfh.mean(), np.median(Rfh), 100 * (Rfh > 0).mean(),
     sum(x["R"] * x["usd"] for x in fh)))
P("")
P("per-symbol buy & hold (first -> last M1 close in the window):")
P("  %-9s %5s %9s %10s %9s %10s" % ("symbol", "n_tr", "move%", "$@0.01", "R-equiv", "medSL"))
bh = {}
for s in SYMS:
    m = M1[s]
    sel = (m["T"] >= win_lo) & (m["T"] <= win_hi)
    c0, c1 = float(m["C"][sel][0]), float(m["C"][sel][-1])
    slds = [geom(r["symbol"], r["o"])[0] for r in BUY_BY_SYM[s]]
    med = float(np.median(slds)) if slds else np.nan
    req = (c1 - c0) / med if (med and np.isfinite(med)) else np.nan
    ti = INFO[s]
    usd = (c1 - c0) / (ti["trade_tick_size"] or ti["point"]) * ti["trade_tick_value"] * 0.01
    bh[s] = dict(move=c1 / c0 - 1, usd=usd, req=req, medsl=med)
    P("  %-9s %5d %+8.2f%% %+10.2f %+9.2f %10.5f"
      % (s, len(BUY_BY_SYM[s]), 100 * (c1 / c0 - 1), usd, req, med))

# ================================================================ D. ABLATION
P("")
P("=" * 96)
P("D. ABLATION (bar-level replay, entry at bar close, fixed multipliers vs K-means)")
P("=" * 96)


def scan_config(sym, fixed_factor):
    ts = TS[sym]
    df, keys, times, sts, gate = ts["df"], ts["keys"], ts["times"], ts["sts"], ts["gate"]
    n = len(df)
    hi = df["high"].to_numpy(float)
    cl = df["close"].to_numpy(float)
    tr = np.stack([np.asarray(sts[k]["trend"]) for k in keys])
    agree = (tr == 1).sum(axis=0)
    min_agree = max(3, len(keys) // 3)
    if fixed_factor is None:
        opt = ts["trend"]
    else:
        k = min(range(len(keys)), key=lambda j: abs(keys[j] - fixed_factor))
        opt = tr[k]
    sig = np.zeros(n, int)
    lo_i = max(200, int(np.searchsorted(times, win_lo)))
    hi_i = min(n, int(np.searchsorted(times, win_hi)))
    for i in range(lo_i, hi_i):
        if not gate[i]:
            continue
        cur, prev = int(opt[i]), int(opt[i - 1])
        if cur > prev:
            sig[i] = 1
        elif cur < prev:
            sig[i] = -1
        elif cur == 1 and agree[i] >= min_agree and cl[i] > hi[i - 3:i].max():
            sig[i] = 1
    return sig, times, cl


P("  %-13s %7s %7s %14s %9s %6s %7s" % ("config", "sig+1", "sig-1", "real-bar hit", "meanR", "n_R", "WR"))
D = {}
for name, ff in (("i_kmeans", None), ("ii_fixed3.0", 3.0),
                 ("iii_fixed2.0", 2.0), ("iv_fixed4.0", 4.0)):
    sp = sn = okm = 0
    vals, rows = [], []
    for s in SYMS:
        sig, times, cl = scan_config(s, ff)
        sp += int((sig == 1).sum()); sn += int((sig == -1).sum())
        for r in BUY_BY_SYM[s]:
            bo = r["o"] - (r["o"] % 1800)
            j = int(np.searchsorted(times, bo))
            if j < len(times) and times[j] == bo and sig[j] == 1:
                okm += 1
        for i in np.where(sig == 1)[0]:
            t = int(times[i]) + 1800
            sld, tpd = geom(s, t)
            if not (np.isfinite(sld) and sld > 0) or not np.isfinite(tpd):
                continue
            R, oc = sim_buy(s, t, float(cl[i]), sld, tpd)
            if np.isfinite(R):
                vals.append(R); rows.append(dict(t=t, R=R, week=iso_week(t), sym=s))
    v = np.array(vals)
    D[name] = dict(sig_p=sp, sig_n=sn, match=okm, means=v, rows=rows)
    P("  %-13s %7d %7d %10d/%-3d %+9.4f %6d %6.1f%%"
      % (name, sp, sn, okm, len(BUY), v.mean(), len(v), 100 * (v > 0).mean()))

best = max([k for k in D if k != "i_kmeans"], key=lambda k: D[k]["means"].mean())
va, vb = D["i_kmeans"]["means"], D[best]["means"]
wa = np.array([r["week"] for r in D["i_kmeans"]["rows"]])
wb = np.array([r["week"] for r in D[best]["rows"]])
weeks = np.unique(np.concatenate([wa, wb]))
bs = []
for _ in range(NBOOT):
    pick = rng.choice(weeks, size=len(weeks), replace=True)
    ia = np.concatenate([np.where(wa == w)[0] for w in pick if (wa == w).any()]) if len(wa) else np.array([], int)
    ib = np.concatenate([np.where(wb == w)[0] for w in pick if (wb == w).any()]) if len(wb) else np.array([], int)
    if len(ia) and len(ib):
        bs.append(va[ia].mean() - vb[ib].mean())
if not bs:
    P("D: no resolvable signals in one arm - decision not computable")
    bs = np.array([0.0])
bs = np.array(bs)
half = float((np.percentile(bs, 97.5) - np.percentile(bs, 2.5)) / 2)
diff = float(va.mean() - vb.mean()) if (len(va) and len(vb)) else float("nan")
P("")
P("D decision: (i) %+.4f vs best fixed %s %+.4f -> diff %+.4f ; CI half-width %.4f -> %s"
  % (va.mean(), best, vb.mean(), diff, half,
     "K-MEANS ADDS VALUE" if diff > half else "K-means does NOT add value"))

# ================================================================ required splits
P("")
P("=" * 96)
P("REQUIRED SPLITS")
P("=" * 96)


def boot_ci(vals, weeks, n=None):
    v = np.asarray(vals); w = np.asarray(weeks)
    u = np.unique(w); out = []
    for _ in range(n or NBOOT):
        pick = rng.choice(u, size=len(u), replace=True)
        idx = np.concatenate([np.where(w == p)[0] for p in pick])
        if len(idx):
            out.append(v[idx].mean())
    out = np.array(out)
    return float(np.percentile(out, 2.5)), float(np.percentile(out, 97.5))


wa_all = np.array([iso_week(x["o"]) for x in A])
lo, hi = boot_ci(Ra, wa_all)
P("A weekly-block bootstrap: mean %+.4f 95%% CI [%+.4f, %+.4f] weeks=%d"
  % (Ra.mean(), lo, hi, len(np.unique(wa_all))))
P("A - PLACEBO-1 ref %+.4f = %+.4f   (CI on A shifted by the fixed placebo reference)"
  % (Bp["means"].mean(), Ra.mean() - Bp["means"].mean()))
P("A - PLACEBO-2 ref %+.4f = %+.4f" % (Cp["means"].mean(), Ra.mean() - Cp["means"].mean()))


def summarise(tag, vals, weeks):
    vals = np.asarray(vals)
    if len(vals) < 2:
        P("  %-16s n=%d THIN" % (tag, len(vals)))
        return
    l, h = boot_ci(vals, weeks)
    P("  %-16s n=%3d mean %+.4f 95%% CI [%+.4f, %+.4f]" % (tag, len(vals), vals.mean(), l, h))


P("")
P("A restricted:")
summarise("all", Ra, wa_all)
exi = [i for i, x in enumerate(A) if x["symbol"] != "XAUUSDm"]
summarise("ex-XAUUSDm", Ra[exi], wa_all[exi])
keep = np.ones(len(A), bool)
keep[np.argsort(-Ra)[:3]] = False
summarise("ex-top-3", Ra[keep], wa_all[keep])
P("A by era:")
for era in ("pre_Sep23", "Sep23_Oct3", "Oct4plus"):
    idx = [i for i, x in enumerate(A) if x["era"] == era]
    summarise(era, Ra[idx], wa_all[idx])

P("")
P("per-symbol (n>=10, else flagged THIN):")
P("  %-9s %4s %9s %7s %9s %11s" % ("symbol", "n", "meanR", "WR", "medR", "plc-ref"))
for s in SYMS:
    sel = [x["R"] for x in A if x["symbol"] == s]
    ref = []
    for sei in Bp["sets"]:
        m = [v for v, ss in zip(sei["vals"], sei["syms"]) if ss == s]
        if m:
            ref.append(np.mean(m))
    P("  %-9s %4d %+9.4f %6.1f%% %+9.4f %+11.4f%s"
      % (s, len(sel), np.mean(sel) if sel else np.nan,
         100 * np.mean([x > 0 for x in sel]) if sel else np.nan,
         np.median(sel) if sel else np.nan,
         np.mean(ref) if ref else np.nan, "" if len(sel) >= 10 else "  THIN"))

# ================================================================ write
if SMOKE:
    print("SMOKE OK %.1fs (no outputs written, no results shown)" % (time.time() - T0))
    sys.exit(0)

res = dict(seed=SEED, n_buy=len(BUY), n_A=len(A),
           fidelity=dict(probe2_dR=m2, probe3_repro=rate),
           A=dict(mean=float(Ra.mean()), median=float(np.median(Ra)),
                  wr=float((Ra > 0).mean()), sd=float(Ra.std(ddof=1)),
                  usd=float(sum(x["R"] * x["usd"] for x in A))),
           B=dict(means=[float(x) for x in Bp["means"]], p95=p95b, empty=Bp["empty"]),
           C=dict(means=[float(x) for x in Cp["means"]], p95=p95c, empty=Cp["empty"]),
           D={k: dict(sig_p=D[k]["sig_p"], sig_n=D[k]["sig_n"], match=D[k]["match"],
                      mean=float(D[k]["means"].mean()), n=int(len(D[k]["means"])))
              for k in D},
           D_best=best, D_diff=float(diff), D_half=float(half),
           E=dict(fixed_hold_mean=float(Rfh.mean()), bh=bh))
json.dump(res, open(os.path.join(OUT, "results.json"), "w"), indent=1, default=float)
with open(os.path.join(OUT, "A_real_rows.csv"), "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=["ticket", "symbol", "o", "era", "R", "out", "sld", "tpd", "usd"])
    w.writeheader()
    for x in A:
        w.writerow({k: x[k] for k in w.fieldnames})
open(os.path.join(OUT, "run.log"), "w", encoding="utf-8").write("\n".join(LOG) + "\n")
P("")
P("done at %.1f s" % (time.time() - T0))
