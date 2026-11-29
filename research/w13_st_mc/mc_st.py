"""
mc_st.py (research/w13_st_mc) -- READ-ONLY Monte Carlo of two ST counterfactuals.

Hypotheses tested (both = "fade ST", i.e. trade the OPPOSITE side of the SuperTrend signal):
  V1 INVERT-AT-SIGNAL : enter opposite ST at the ST entry time/price.
  V2 FADE-AFTER-STOP  : enter opposite ST after a LOSING ST trade closes (its stop time/price).

Rule under test: fixed-R bracket. R = ST's original stop distance = |entry_px - risk_sl|.
  target = entry +/- T*R ; stop = entry -/+ S*R. First M1 touch wins; else mark-to-market at cap.

Monte Carlo:
  (a) per-config point estimates (mean R, win rate, sum R, sum $ via per-trade $ risk)
  (b) weekly-block bootstrap 95% CI of mean R (ISO week of entry)
  (c) circular time-shift NULL: shift every trade's entry time by a per-symbol random offset
      (preserves symbol mix, trade count, direction, clustering; destroys only *timing*),
      N_ITER draws -> empirical null band of mean R + one-sided p-value.
  (d) weekly-block bootstrap of the equity path -> total-$ and max-drawdown distribution.

READ-ONLY: loads existing probe artifacts only; never touches MT5 or live logs. Times UTC.
Cost model: demo shows $0 commission/swap, so a live "spread" sensitivity is reported
(cost_R = one full spread / R, subtracted once per trade).
"""
import os, sys, csv, pickle, calendar, datetime as dt, argparse
sys.stdout.reconfigure(encoding="utf-8")
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
TRADES_CSV = os.path.join(ROOT, "research", "w13_st_probe", "st_trades.csv")
RAW_PKL    = os.path.join(ROOT, "research", "w13_st_probe2", "raw.pkl")
OUT_MD     = os.path.join(HERE, "mc_report.md")
OUT_CSV    = os.path.join(HERE, "mc_trades.csv")

CONFIGS = [(0.5, 1.0), (1.0, 1.0), (1.5, 1.0), (2.0, 1.0), (3.4, 1.0), (1.0, 1.5), (1.0, 2.0)]
CAP_DAYS = 5
NULL_CONFIGS = [(1.0, 1.0), (2.0, 1.0), (3.4, 1.0)]
N_ITER = 300
N_BOOT = 5000
SEED = 20261019


def F(x):
    try:
        return float(x)
    except Exception:
        return 0.0


def ep(s):
    return calendar.timegm(dt.datetime.strptime(s, "%Y-%m-%d %H:%M:%S").timetuple())


def iso_week(s_open_utc):
    d = dt.datetime.strptime(s_open_utc, "%Y-%m-%d %H:%M:%S")
    y, w, _ = d.isocalendar()
    return "%d-%02d" % (y, w)


# ---------------------------------------------------------------- load data
raw = pickle.load(open(RAW_PKL, "rb"))
info = raw["info"]
trades = list(csv.DictReader(open(TRADES_CSV, encoding="utf-8")))

SYMS = sorted(set(r["symbol"] for r in trades))
M1 = {}
for s in SYMS:
    a = raw["rates"][(s, "M1")]
    M1[s] = dict(t=a["time"].astype(np.int64),
                 o=a["open"].astype(float),
                 h=a["high"].astype(float),
                 l=a["low"].astype(float),
                 c=a["close"].astype(float))
    M1[s]["spread_px"] = float(info[s].get("spread", 0)) * float(info[s]["point"])
SYMIDX = {s: i for i, s in enumerate(SYMS)}


def simulate(sym, i0, entry_px, d, Rp, T, S, cost_R=0.0):
    """First-touch fixed-R bracket on M1. Returns realized R (net of cost_R) or None."""
    m = M1[sym]
    t = m["t"]
    n = len(t)
    j = min(i0 + CAP_DAYS * 1440, n)
    if j <= i0:
        return None
    hi = m["h"][i0:j]
    lo = m["l"][i0:j]
    if d > 0:
        tph = hi >= (entry_px + T * Rp)
        slh = lo <= (entry_px - S * Rp)
    else:
        tph = lo <= (entry_px - T * Rp)
        slh = hi >= (entry_px + S * Rp)
    itp = int(tph.argmax()) if tph.any() else 1 << 30
    isl = int(slh.argmax()) if slh.any() else 1 << 30
    if isl <= itp and isl < (1 << 30):
        base = -S
    elif itp < isl and itp < (1 << 30):
        base = +T
    else:
        base = d * (m["c"][j - 1] - entry_px) / Rp
    return base - cost_R


# ---------------------------------------------------------------- build trade sets
def build(variant):
    """Return list of dicts with everything the sim needs for the given variant."""
    out = []
    for r in trades:
        s = r["symbol"]
        entry_px = F(r["entry_px"])
        Rp = abs(entry_px - F(r["risk_sl"]))
        if Rp <= 0 or F(r["R_multiple"]) == 0:
            continue
        st_sign = 1.0 if r["side"] == "BUY" else -1.0
        d = -st_sign  # fade = opposite of ST
        risk_usd = F(r["net_pnl"]) / F(r["R_multiple"])  # $ per 1R for this trade
        if variant == "V1":
            start = ep(r["open_utc"]); px = entry_px
        else:  # V2: only after a LOSING (stopped) ST trade
            if F(r["net_pnl"]) > 0:
                continue
            start = ep(r["close_utc"]); px = F(r["close_px"])
        m = M1[s]
        i0 = int(np.searchsorted(m["t"], start))
        if i0 >= len(m["t"]):
            continue
        cost_R = m["spread_px"] / Rp
        out.append(dict(ticket=r["ticket"], symbol=s, i0=i0, px=px, d=d, Rp=Rp,
                        risk_usd=risk_usd, week=iso_week(r["open_utc"]),
                        cost_R=cost_R, st_sign=st_sign))
    return out


def run_config(trs, T, S, cost=False):
    Rs, usd = [], []
    for x in trs:
        rr = simulate(x["symbol"], x["i0"], x["px"], x["d"], x["Rp"], T, S,
                      cost_R=(x["cost_R"] if cost else 0.0))
        if rr is None:
            continue
        Rs.append(rr)
        usd.append(rr * x["risk_usd"])
    return np.array(Rs), np.array(usd)


# ---------------------------------------------------------------- statistics
def weekly_bootstrap_meanR(Rs, weeks, n_boot=N_BOOT, seed=SEED):
    rng = np.random.default_rng(seed)
    Rs = np.asarray(Rs); weeks = np.asarray(weeks)
    uniq = np.unique(weeks)
    groups = [Rs[weeks == w] for w in uniq]
    k = len(groups)
    out = np.empty(n_boot)
    for b in range(n_boot):
        pick = rng.integers(0, k, k)
        out[b] = np.concatenate([groups[i] for i in pick]).mean()
    return np.percentile(out, 2.5), np.percentile(out, 97.5)


def weekly_bootstrap_equity(usd, weeks, n_boot=N_BOOT, seed=SEED):
    rng = np.random.default_rng(seed + 7)
    usd = np.asarray(usd); weeks = np.asarray(weeks)
    uniq = np.unique(weeks)
    groups = [usd[weeks == w] for w in uniq]
    k = len(groups)
    total = np.empty(n_boot); mdd = np.empty(n_boot)
    for b in range(n_boot):
        seq = np.concatenate([groups[i] for i in rng.integers(0, k, k)])
        rng.shuffle(seq)
        eq = np.cumsum(seq)
        peak = np.maximum.accumulate(eq)
        total[b] = eq[-1]
        mdd[b] = (eq - peak).min()
    return total, mdd


def time_shift_null(trs, T, S, n_iter=N_ITER, seed=SEED):
    rng = np.random.default_rng(seed)
    by_sym = {}
    for x in trs:
        by_sym.setdefault(x["symbol"], []).append(x)
    caps = {}
    for s in by_sym:
        n = len(M1[s]["t"])
        caps[s] = max(1, n - CAP_DAYS * 1440 - 2)
    means = np.empty(n_iter)
    for it in range(n_iter):
        Rs = []
        for s, xs in by_sym.items():
            m = M1[s]
            off = int(rng.integers(0, caps[s]))
            for x in xs:
                i0 = (x["i0"] + off) % caps[s]
                px = m["o"][i0]
                rr = simulate(s, i0, px, x["d"], x["Rp"], T, S)
                if rr is not None:
                    Rs.append(rr)
        means[it] = np.mean(Rs) if Rs else np.nan
    return means


# ---------------------------------------------------------------- run
ap = argparse.ArgumentParser()
ap.add_argument("--null-iter", type=int, default=N_ITER)
ap.add_argument("--boot", type=int, default=N_BOOT)
ap.add_argument("--quick", action="store_true", help="small null for a smoke run")
args = ap.parse_args()
if args.quick:
    args.null_iter = 20

V = {"V1": build("V1"), "V2": build("V2")}
print("V1 invert-at-signal trades: %d   V2 fade-after-stop trades: %d" % (len(V["V1"]), len(V["V2"])))
t0 = dt.datetime.utcnow()
lines = []
lines.append("# Monte Carlo - fade SuperTrend (READ-ONLY)")
lines.append("")
lines.append("Basis: times UTC. Window Aug 17 - Oct 16 2026. M1 first-touch replay, cap %d days." % CAP_DAYS)
lines.append("R = ST original stop distance |entry-risk_sl|. Entry: V1 = ST entry px/time; "
             "V2 = ST close px/time after a losing ST trade. Direction = opposite ST.")
lines.append("Cost model: demo commission/swap = $0; a live 'spread' column subtracts one full spread/R per trade.")
lines.append("Bootstrap = weekly-block (ISO week of entry), %d resamples. "
             "Null = circular time-shift of entry times within each symbol, %d draws." % (args.boot, args.null_iter))
lines.append("")
lines.append("Variant sizes: V1 n=%d, V2 n=%d." % (len(V["V1"]), len(V["V2"])))
lines.append("")

# ---- baseline: ST as-run
st_net = sum(F(r["net_pnl"]) for r in trades)
st_R = np.array([F(r["R_multiple"]) for r in trades if F(r["R_multiple"]) != 0])
lines.append("Reference: ST as-run net = %+.2f USD, mean R = %+.4f (n=%d)." % (st_net, st_R.mean(), len(st_R)))
lines.append("")

header = ("| variant | T | S | n | meanR | win%% | sumR | sum$ | sum$ (live cost) | "
          "boot 95%% CI R | null medR | null 95%% band | one-sided p |")
sep = "|---|---|---|---|---|---|---|---|---|---|---|---|---|"
lines.append("## Point estimates, bootstrap CI, time-shift null")
lines.append("")
lines.append(header)
lines.append(sep)

csv_rows = []
null_cache = {}
for vname in ("V1", "V2"):
    trs = V[vname]
    weeks = np.array([x["week"] for x in trs])
    for (T, S) in CONFIGS:
        Rs, usd = run_config(trs, T, S, cost=False)
        Rs_c, usd_c = run_config(trs, T, S, cost=True)
        if len(Rs) == 0:
            continue
        meanR = Rs.mean(); win = 100.0 * (Rs > 0).mean()
        sumR = Rs.sum(); sum_usd = usd.sum(); sum_usd_c = usd_c.sum()
        lo, hi = weekly_bootstrap_meanR(Rs, weeks, n_boot=args.boot)
        if (T, S) in NULL_CONFIGS:
            key = (vname, T, S)
            if key not in null_cache:
                null_cache[key] = time_shift_null(trs, T, S, n_iter=args.null_iter)
            nm = null_cache[key]
            nmed = np.nanmedian(nm)
            nlo, nhi = np.nanpercentile(nm, [2.5, 97.5])
            p = float(np.mean(nm >= meanR))  # H0: fade has no edge (>=obs means obs not special)
            pstr = "%.3f" % p
            nband = "[%+.3f, %+.3f]" % (nlo, nhi)
            nmed_s = "%+.3f" % nmed
        else:
            pstr = "-"; nband = "-"; nmed_s = "-"
        lines.append("| %s | %.1f | %.1f | %d | %+.4f | %.1f | %+.1f | %+.2f | %+.2f | "
                     "[%+.3f, %+.3f] | %s | %s | %s |" % (
                         vname, T, S, len(Rs), meanR, win, sumR, sum_usd, sum_usd_c,
                         lo, hi, nmed_s, nband, pstr))
        for i, x in enumerate(trs):
            csv_rows.append([vname, x["ticket"], x["symbol"], T, S, "%.4f" % Rs[i]])
        print("  %s T=%.1f S=%.1f n=%d meanR=%+.4f p=%s" % (vname, T, S, len(Rs), meanR, pstr))

lines.append("")
lines.append("Cols: sum$ = sum(fade_R * per-trade $risk) using each ST trade's implied $/R. "
             "live-cost sum$ subtracts one spread/R. one-sided p = P(null meanR >= observed) "
             "(signal-shuffle; small p => the ST timing adds information).")
lines.append("")

# ---- equity / drawdown MC on the primary config (1,1)
lines.append("## Equity-path Monte Carlo (weekly-block resample), primary config T=1,S=1")
lines.append("")
lines.append("| variant | median total $ | 5%% total $ | 95%% total $ | median maxDD $ | 5%% maxDD $ |")
lines.append("|---|---|---|---|---|---|")
for vname in ("V1", "V2"):
    trs = V[vname]
    weeks = np.array([x["week"] for x in trs])
    Rs, usd = run_config(trs, 1.0, 1.0, cost=True)
    tot, mdd = weekly_bootstrap_equity(usd, weeks, n_boot=args.boot)
    lines.append("| %s | %+.2f | %+.2f | %+.2f | %+.2f | %+.2f |" % (
        vname, np.median(tot), np.percentile(tot, 5), np.percentile(tot, 95),
        np.median(mdd), np.percentile(mdd, 5)))
lines.append("")

open(OUT_MD, "w", encoding="utf-8").write("\n".join(lines))
with open(OUT_CSV, "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["variant", "ticket", "symbol", "T", "S", "fade_R"]); w.writerows(csv_rows)

print("wrote %s (%d bytes) and %s (%d rows) in %.1fs" % (
    OUT_MD, os.path.getsize(OUT_MD), OUT_CSV, len(csv_rows), (dt.datetime.utcnow() - t0).total_seconds()))
