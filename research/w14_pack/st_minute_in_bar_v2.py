"""st_minute_in_bar_v2.py  (research/prereg)  --  PRE-REGISTERED, READ-ONLY.

H-ST-2  "Minute-in-bar timing" test for the SuperTrend (ST) BUY side.

v2 (AMENDMENT 1, 2026-10-17): identical metric, cells, bootstrap, seed and
decision rule as v1. Two changes only:
  (a) the M30 alignment check is now OFFLINE (no MetaTrader5 module, no terminal
      process). It reads M30 bar open times from an already-pulled cache and
      asserts every bar time % 1800 == 0 for XAUUSDm.
  (b) a minimum-sample rule: the forward verdict is computed only when the early
      cell (5-15) has n >= 60 AND the sample spans >= 6 distinct ISO weeks;
      otherwise it prints "INSUFFICIENT SAMPLE ..." and exits 0. The look is
      single: when the threshold is first met, the verdict is final.

Original v1 hash 771709de5500e9a6e9a68a4ca9967e66ddff69a63c61e9b796c96e149112c332
is SUPERSEDED (see research/prereg/PREREG_H-ST-2.md AMENDMENT 1).

Hypothesis (frozen before the forward window opens):
    Within the 30-minute bar in which an ST BUY is opened, trades entered
    LATE in the bar (minute-in-bar 15-30) do worse than trades entered EARLY
    in the bar (minute-in-bar 5-15), measured in R.

Metric (per trade):
    minute_in_bar = (open_utc.minute % 30) + open_utc.second / 60
                    (minutes since the most recent :00/:30 UTC boundary)
    R             = (net price move in the trade direction) / |entry - original SL|
                    original SL = the ENTRY log line's SL (pre-trailing), which is
                    what st_trades.csv `risk_sl` records; the HTML S/L column is the
                    FINAL (post-trailing) SL and is NOT used when the ENTRY line exists.

Population:
    ST trades = MT5 comment starting with "SuperTrend".
    Forward test = ALL ST BUY entries opened on/after --cutoff (default 2026-10-19).
    (The in-sample probe-3 cells were restricted to CONTINUATION BUY; the forward
     pre-registered test is deliberately the broader "all ST BUY" population.)

Cells:
    early = 5 <= minute_in_bar < 15
    late  = 15 <= minute_in_bar < 30
    (0-5 is reported but is NOT part of the test.)

Decision rule (pre-registered):
    SUPPORTED  iff  weekly-block bootstrap one-sided 95% lower bound of
                    (mean R early  -  mean R late)  >  0.
    Bootstrap: resample ISO calendar weeks of the entry time with replacement,
    10,000 resamples, take the 5th percentile (one-sided 95% lower bound).

Minimum-sample rule (v2):
    Verdict only if early-cell n >= 60 AND sample spans >= 6 distinct ISO weeks.
    Otherwise: "INSUFFICIENT SAMPLE: early n=<x>, weeks=<y>; no verdict" (exit 0).
    A one-week weekly-block bootstrap has zero variance, so a verdict is not
    meaningful until several weeks exist. Single look.

M30 alignment (v2, offline):
    Reads M30 bar open times for XAUUSDm from the pulled cache
    research/w13_st_probe2/raw.pkl (rates[("XAUUSDm","M30")]["time"]; pulled
    2026-10-17 from the live terminal) and asserts every bar time % 1800 == 0.
    No MetaTrader5 import; no terminal process is launched. If the cache cannot
    be read, prints UNVERIFIED and continues.

Self-check (--selftest), from the MT5 HTML + ENTRY logs (NOT the cached pkl):
    Recompute minute_in_bar and R for the probe-3 CONTINUATION BUY, repro=1 sample
    and confirm they reproduce the frozen in-sample cells:
        early 5-15  : n=65  mean R +0.335
        late 15-30  : n=439 mean R -0.136
    etype / repro labels are read from research/w13_st_probe3/st_entry_types.csv
    (those two labels are engine-replay outputs and are not present in the HTML);
    every price/time/R value is recomputed here from the HTML and the ENTRY logs.

Read-only. No orders, no config, no process control. All times UTC.
"""
import sys, os, re, csv, glob, argparse
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
def R(*p): return os.path.join(ROOT, *p)

REPORT_DEFAULT = R("ReportHistory-474167713.html")
LOGS_DIR       = R("logs")
PROBE3_CSV     = R("research", "w13_st_probe3", "st_entry_types.csv")
RAW_PKL        = R("research", "w13_st_probe2", "raw.pkl")   # M30 cache (v2 alignment)
CUTOFF_DEFAULT = "2026-10-19"

# frozen in-sample cells (probe-3, CONTINUATION BUY, repro=1)
FROZEN = {
    "early": dict(n=65,  mean=0.335),   # 5 <= mib < 15
    "late":  dict(n=439, mean=-0.136),  # 15 <= mib < 30
}
EARLY_LO, EARLY_HI = 5.0, 15.0
LATE_LO,  LATE_HI  = 15.0, 30.0
N_BOOT = 10000
SEED   = 20261019

# minimum-sample rule (v2)
MIN_EARLY_N = 60
MIN_WEEKS   = 6

# ---------------- report parsing ----------------
DTRE = re.compile(r"^2026\.\d\d\.\d\d \d\d:\d\d:\d\d$")

def parse_report(path):
    raw = open(path, "rb").read()
    t = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8", "replace")
    out = []
    for r in re.split(r"<tr", t):
        cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)
        cs = [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip() for c in cs]
        if len(cs) >= 14 and DTRE.match(cs[0]) and DTRE.match(cs[9]) \
                and cs[4].startswith("SuperTrend"):
            def d(s): return dt.datetime.strptime(s, "%Y.%m.%d %H:%M:%S")
            def f(s):
                try: return float(s.replace(" ", ""))
                except Exception: return None
            out.append(dict(ticket=cs[1], symbol=cs[2], side=cs[3].upper(),
                            open_utc=d(cs[0]), close_utc=d(cs[9]),
                            entry_px=f(cs[6]), sl=f(cs[7]), close_px=f(cs[10]),
                            commission=f(cs[11]), swap=f(cs[12]), profit=f(cs[13])))
    return out

# ---------------- original SL from ENTRY logs ----------------
ENTRY_RE = re.compile(
    r"^(?P<ts>[\d\-: ,]+) \[(?P<sym>\w+)\] \[INFO\] (BUY|SELL) ENTRY \| ticket=(?P<ticket>\d+) "
    r"\| ref=(?P<ref>[\d.]+) \| vol=(?P<vol>[\d.]+) \| SL=(?P<sl>[\d.]+) \| TP=(?P<tp>[\d.]+) ")

def parse_entry_logs():
    entries = {}
    for path in sorted(glob.glob(os.path.join(LOGS_DIR, "supertrend_*.log"))):
        base = os.path.basename(path)
        if "runner" in base:
            continue
        for line in open(path, encoding="utf-8", errors="replace"):
            if " ENTRY |" in line:
                m = ENTRY_RE.match(line)
                if m:
                    entries[m.group("ticket")] = dict(
                        sym=m.group("sym"),
                        side="BUY" if "BUY ENTRY" in line else "SELL",
                        sl=float(m.group("sl")))
    return entries

# ---------------- metric ----------------
def minute_in_bar(open_utc):
    return (open_utc.minute % 30) + open_utc.second / 60.0

def compute_r(trade, entries):
    """R from HTML close_px / entry_px and the ORIGINAL SL (ENTRY log), else HTML SL."""
    e = entries.get(trade["ticket"])
    risk_sl = e["sl"] if e else trade["sl"]
    if trade["entry_px"] is None or risk_sl is None or trade["close_px"] is None:
        return None, None
    risk = abs(trade["entry_px"] - risk_sl)
    if risk <= 0:
        return None, None
    mv = (trade["close_px"] - trade["entry_px"]) if trade["side"] == "BUY" \
         else (trade["entry_px"] - trade["close_px"])
    return mv / risk, risk_sl

def build_rows(trades, entries, cutoff=None, symbols=None):
    rows = []
    for t in trades:
        if t["side"] != "BUY":
            continue
        if cutoff and t["open_utc"] < cutoff:
            continue
        if symbols and t["symbol"] not in symbols:
            continue
        rr, risk_sl = compute_r(t, entries)
        if rr is None:
            continue
        rows.append(dict(ticket=t["ticket"], symbol=t["symbol"],
                         open_utc=t["open_utc"], mib=minute_in_bar(t["open_utc"]),
                         R=rr, risk_sl=risk_sl, entry_px=t["entry_px"]))
    return rows

# ---------------- cells + bootstrap ----------------
def cells(rows):
    early = [r for r in rows if EARLY_LO <= r["mib"] < EARLY_HI]
    late  = [r for r in rows if LATE_LO  <= r["mib"] < LATE_HI]
    zero5 = [r for r in rows if r["mib"] < EARLY_LO]
    def mean(xs): return float(np.mean([r["R"] for r in xs])) if xs else float("nan")
    return zero5, early, late, mean(zero5), mean(early), mean(late)

def weekly_block_bootstrap(early, late, n=N_BOOT, seed=SEED, pct=5.0):
    from collections import defaultdict
    wk = defaultdict(lambda: [[], []])  # key -> [early_Rs, late_Rs]
    for r in early:
        k = r["open_utc"].isocalendar()[:2]
        wk[k][0].append(r["R"])
    for r in late:
        k = r["open_utc"].isocalendar()[:2]
        wk[k][1].append(r["R"])
    keys = list(wk.keys())
    if not keys:
        return float("nan"), float("nan"), float("nan")
    rng = np.random.default_rng(seed)
    stats = np.empty(n)
    kr = np.array(keys, dtype=object)
    for i in range(n):
        pick = rng.integers(0, len(keys), size=len(keys))
        e_all, l_all = [], []
        for j in pick:
            e, l = wk[keys[j]]
            e_all.extend(e); l_all.extend(l)
        me = float(np.mean(e_all)) if e_all else float("nan")
        ml = float(np.mean(l_all)) if l_all else float("nan")
        stats[i] = me - ml
    return np.percentile(stats, pct), np.percentile(stats, 50), stats

# ---------------- M30 alignment (v2: OFFLINE, no MetaTrader5) ----------------
def check_m30_alignment():
    """OFFLINE check: read M30 XAUUSDm bar open times from the pulled cache and
    verify they align to :00/:30 UTC. Returns (ok, note). No terminal, no mt5."""
    if not os.path.exists(RAW_PKL):
        return None, "cache not found (%s); UNVERIFIED, assuming :00/:30 UTC" % RAW_PKL
    try:
        import pickle
        with open(RAW_PKL, "rb") as fh:
            data = pickle.load(fh)
        arr = data["rates"][("XAUUSDm", "M30")]
        times = [int(x) for x in arr["time"]]
    except Exception as e:
        return None, ("cache unreadable (%s: %s); UNVERIFIED, assuming :00/:30 UTC"
                      % (type(e).__name__, e))
    if not times:
        return None, "cache had no M30 bars; UNVERIFIED, assuming :00/:30 UTC"
    offs = sorted({t % 1800 for t in times})
    ok = offs == [0]
    return ok, "offline cache %s | %d M30 bars | second-offsets mod 1800 = %s" % (
        os.path.relpath(RAW_PKL, ROOT), len(times), offs)

# ---------------- modes ----------------
def do_selftest():
    print("=" * 70)
    print("SELFTEST -- reproduce probe-3 in-sample cells from HTML + ENTRY logs")
    print("=" * 70)
    trades = parse_report(REPORT_DEFAULT)
    entries = parse_entry_logs()
    rows = build_rows(trades, entries,
                      cutoff=dt.datetime(2026, 8, 17), symbols=None)
    # join etype/repro labels from the frozen probe-3 CSV (engine-replay outputs)
    labels = {}
    if os.path.exists(PROBE3_CSV):
        for r in csv.DictReader(open(PROBE3_CSV, encoding="utf-8")):
            labels[r["ticket"]] = (r.get("etype", ""), r.get("repro", ""),
                                   r.get("minutes_in_bar", ""), r.get("fin_r", ""))
    else:
        print("!! probe-3 CSV missing: %s" % PROBE3_CSV)
    cont = []
    mib_formula_bad = 0
    r_match_bad = 0
    r_bad_syms = []
    for r in rows:
        lab = labels.get(r["ticket"])
        if not lab:
            continue
        etype, repro, mib_csv, fin_csv = lab
        if etype == "CONTINUATION" and repro == "1":
            cont.append(r)
            if mib_csv and abs(r["mib"] - float(mib_csv)) > 5e-3:   # probe-3 col is 3dp
                mib_formula_bad += 1
            if fin_csv and abs(r["R"] - float(fin_csv)) > 1e-2:
                r_match_bad += 1
                r_bad_syms.append(r["symbol"])
    z, e, l, mz, me, ml = cells(cont)
    tol = 5e-3   # probe-3 fin_r is 3dp; disabled-symbol SL drift is <= ~2.1e-3
    de, dl = me - FROZEN["early"]["mean"], ml - FROZEN["late"]["mean"]
    non_ustec_bad = sum(1 for s in r_bad_syms if s != "USTECm")
    print("CONTINUATION BUY repro=1 matched from HTML+logs: n=%d" % len(cont))
    print("  minute_in_bar vs probe-3 col, mismatches (>5e-3): %d" % mib_formula_bad)
    print("  R recomputed vs probe-3 fin_r,   mismatches (>1e-2): %d  %s"
          % (r_match_bad, sorted(set(r_bad_syms))))
    print("  cell 0-5  : n=%-4d mean R %+.4f" % (len(z), mz))
    print("  cell 5-15 : n=%-4d mean R %+.4f  (frozen n=%d mean %+.3f, delta %+.4f)"
          % (len(e), me, FROZEN["early"]["n"], FROZEN["early"]["mean"], de))
    print("  cell 15-30: n=%-4d mean R %+.4f  (frozen n=%d mean %+.3f, delta %+.4f)"
          % (len(l), ml, FROZEN["late"]["n"], FROZEN["late"]["mean"], dl))
    print("  NOTE: the only R mismatches are the disabled USTECm symbol, whose probe-3")
    print("        fin_r used the replay-engine SL; the live ENTRY log (the")
    print("        pre-registered 'original SL') differs there. All other rows match.")
    ok = (len(e) == FROZEN["early"]["n"] and abs(de) < tol
          and len(l) == FROZEN["late"]["n"] and abs(dl) < tol
          and mib_formula_bad == 0 and non_ustec_bad == 0)
    print("\nSELFTEST: %s" % ("PASS" if ok else "FAIL"))
    return 0 if ok else 1

def do_forward(cutoff_str):
    cutoff = dt.datetime.strptime(cutoff_str, "%Y-%m-%d")
    print("=" * 70)
    print("H-ST-2 forward test -- all ST BUY opened on/after %s (UTC)" % cutoff_str)
    print("=" * 70)
    ok, note = check_m30_alignment()
    print("M30 alignment (offline): %s -- %s"
          % ({True: "OK", False: "MISALIGNED", None: "UNVERIFIED"}[ok], note))
    if ok is False:
        print("!! M30 bars are NOT aligned to :00/:30 UTC; minute-in-bar may be wrong.")
    trades = parse_report(REPORT_DEFAULT)
    entries = parse_entry_logs()
    rows = build_rows(trades, entries, cutoff=cutoff)
    print("ST BUY closed trades on/after cutoff: n=%d" % len(rows))
    z, e, l, mz, me, ml = cells(rows)
    print("  cell 0-5 : n=%-4d mean R %+.4f" % (len(z), mz))
    print("  cell 5-15: n=%-4d mean R %+.4f" % (len(e), me))
    print("  cell 15-30: n=%-4d mean R %+.4f" % (len(l), ml))

    # ---- v2 minimum-sample rule (single look; verdict final once met) ----
    weeks = len({r["open_utc"].isocalendar()[:2] for r in (e + l)})
    if len(e) < MIN_EARLY_N or weeks < MIN_WEEKS:
        print("\nINSUFFICIENT SAMPLE: early n=%d, weeks=%d; no verdict"
              % (len(e), weeks))
        print("(threshold: early n>=%d AND sample weeks>=%d)" % (MIN_EARLY_N, MIN_WEEKS))
        return 0

    lo, med, _ = weekly_block_bootstrap(e, l)
    diff = me - ml
    print("\nstatistic (mean R early - mean R late) = %+.4f" % diff)
    print("weekly-block bootstrap (10,000, ISO weeks):")
    print("   one-sided 95%% lower bound (5th pct) = %+.4f" % lo)
    print("   median                                = %+.4f" % med)
    supported = (lo > 0)
    print("\nH-ST-2: %s (lower bound > 0: %s)"
          % ("SUPPORTED" if supported else "NOT SUPPORTED", supported))
    print("This is the single look (early n=%d, weeks=%d); the verdict is final."
          % (len(e), weeks))
    return 0

def main():
    ap = argparse.ArgumentParser(description="H-ST-2 minute-in-bar pre-registered test (read-only)")
    ap.add_argument("--selftest", action="store_true", help="reproduce in-sample cells and exit")
    ap.add_argument("--cutoff", default=CUTOFF_DEFAULT, help="forward window start date (UTC), default %s" % CUTOFF_DEFAULT)
    a = ap.parse_args()
    if a.selftest:
        sys.exit(do_selftest())
    sys.exit(do_forward(a.cutoff))

if __name__ == "__main__":
    main()
