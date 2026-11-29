"""partA_checks.py (research/w13_close) -- READ-ONLY verification for W13 close-out.

Part A of the w13-closeout-docs task. Nothing here changes code/config/process.
All times UTC. MT5 report = true UTC.

A1. kpi_ledger.csv: minimum equity Oct 12-16 + daily last-row equity; R4 room.
A2. Reconcile W13 closed P&L (+$83.74) vs equity change (+$45.60): open-P&L.
A3. CAB W12 count reconcile + R3 status (CAB, ST) with 95% bootstrap.
"""
import sys, re, os, csv
sys.stdout.reconfigure(encoding="utf-8")
import datetime as dt
from collections import defaultdict, Counter
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
def R(*p): return os.path.join(ROOT, *p)

REPORT = R("ReportHistory-474167713.html")
KPI = R("logs", "kpi_ledger.csv")
OUT = os.path.join(HERE, "partA_checks.txt")
OUTL = []
def P(*a):
    s = " ".join(str(x) for x in a)
    print(s); OUTL.append(s)

DTRE = re.compile(r"^2026\.\d\d\.\d\d \d\d:\d\d:\d\d$")

def parse_report():
    raw = open(REPORT, "rb").read()
    t = raw.decode("utf-16") if raw[:2] == b"\xff\xfe" else raw.decode("utf-8", "replace")
    rows = re.split(r"<tr", t)
    out = []
    for r in rows:
        cs = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", r, re.S)
        cs = [re.sub(r"\s+", " ", c.replace("&nbsp;", " ")).strip() for c in cs]
        if len(cs) >= 14 and DTRE.match(cs[0]) and DTRE.match(cs[9]):
            def d(s): return dt.datetime.strptime(s, "%Y.%m.%d %H:%M:%S")
            def f(s):
                try: return float(s.replace(" ", ""))
                except Exception: return None
            comment = cs[4]
            if comment.startswith("cab_managed"): bot = "CAB"
            elif comment.startswith("SuperTrend"): bot = "ST"
            elif comment.startswith("SNIPER_GC"): bot = "GHOST_204"
            elif comment.startswith("SNIPER"): bot = "GHOST_202"
            else: bot = "OTHER:" + comment[:12]
            out.append(dict(ticket=cs[1], symbol=cs[2], side=cs[3].upper(), bot=bot,
                            comment=comment, vol=f(cs[5]), entry=f(cs[6]), sl=f(cs[7]),
                            tp=f(cs[8]), open=d(cs[0]), close=d(cs[9]), close_px=f(cs[10]),
                            comm=f(cs[11]) or 0.0, swap=f(cs[12]) or 0.0, profit=f(cs[13]) or 0.0))
    return out

# ---------------- A1: kpi ledger ----------------
def a1_kpi():
    P("\n" + "=" * 70)
    P("A1. kpi_ledger.csv — Oct 12-16 2026 (true UTC)")
    P("=" * 70)
    rows = []
    with open(KPI, encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            try: ts = dt.datetime.strptime(r["timestamp_utc"][:19], "%Y-%m-%d %H:%M:%S")
            except Exception: continue
            try: eq = float(r["account_equity"])
            except Exception: eq = None
            try: bal = float(r["account_balance"])
            except Exception: bal = None
            try: op = float(r["open_pnl"])
            except Exception: op = None
            rows.append((ts, eq, bal, op))
    rows.sort()
    lo = dt.datetime(2026, 10, 12); hi = dt.datetime(2026, 10, 16, 23, 59, 59)
    win = [r for r in rows if lo <= r[0] <= hi]
    P("rows in window: %d (first %s, last %s)" % (len(win), win[0][0], win[-1][0]))
    eqs = [r[1] for r in win if r[1] is not None]
    minrow = min(win, key=lambda r: (r[1] if r[1] is not None else 1e18))
    P("MIN account_equity Oct12-16 : %.2f  @ %s" % (minrow[1], minrow[0]))
    P("R4 breaker $6,000: room = $%.2f (min equity - 6000)" % (minrow[1] - 6000.0))
    P("R4 triggered? %s" % ("YES" if minrow[1] < 6000 else "NO"))
    # daily last-row equity
    byday = defaultdict(list)
    for r in win:
        byday[r[0].date()].append(r)
    P("daily last-row (utc day) equity / balance / open_pnl:")
    for d in sorted(byday):
        r = byday[d][-1]
        P("   %s  %s  equity=%s balance=%s open_pnl=%s" % (d, r[0].strftime("%H:%M:%S"), r[1], r[2], r[3]))
    return rows

# ---------------- A2: reconciliation ----------------
def a2_reconcile(positions, kpi_rows):
    P("\n" + "=" * 70)
    P("A2. Reconcile W13 closed P&L vs equity change")
    P("=" * 70)
    net = lambda p: p["profit"] + p["comm"] + p["swap"]
    lo = dt.datetime(2026, 10, 12); hi = dt.datetime(2026, 10, 16, 23, 59, 59)
    w13 = [p for p in positions if lo <= p["close"] <= hi]
    bybot = defaultdict(lambda: [0, 0.0, 0.0])  # n, profit_sum, net_sum
    for p in w13:
        b = bybot[p["bot"]]
        b[0] += 1; b[1] += p["profit"]; b[2] += net(p)
    P("W13 (Oct 12-16) closed trades by bot (close-time basis):")
    tot_p = tot_n = 0.0; tot_n_n = 0
    for k in sorted(bybot):
        n, ps, ns = bybot[k]
        P("   %-9s n=%-4d profit=%+9.2f  net(profit+comm+swap)=%+9.2f" % (k, n, ps, ns))
        tot_p += ps; tot_n += ns; tot_n_n += n
    P("   %-9s n=%-4d profit=%+9.2f  net=%+9.2f" % ("TOTAL", tot_n_n, tot_p, tot_n))
    # bridge: closes on Sat Oct 10 / Sun Oct 11 (crypto trades weekends)
    brlo = dt.datetime(2026, 10, 10); brhi = dt.datetime(2026, 10, 11, 23, 59, 59)
    bridge = [p for p in positions if brlo <= p["close"] <= brhi]
    bn = sum(net(p) for p in bridge)
    P("Oct 10-11 bridge closes (weekend; crypto): n=%d net=%+.2f" % (len(bridge), bn))
    bby = defaultdict(lambda: [0, 0.0])
    for p in bridge:
        bby[p["bot"]][0] += 1; bby[p["bot"]][1] += net(p)
    for k in sorted(bby):
        P("      %-9s n=%-3d net=%+.2f" % (k, bby[k][0], bby[k][1]))
    # equity change: documented W12 close (last kpi row on/before Fri Oct 9) -> report time
    w12close = [r for r in kpi_rows if r[0] <= dt.datetime(2026, 10, 9, 23, 59, 59)]
    eq0 = w12close[-1]
    # report snapshot: draft says equity $6,372.52 / balance $6,373.77 at Oct 17 01:26 UTC.
    # ledger has a gap Oct17 (no rows until 10:09); last row on/before 01:26 is Oct16 22:26:55.
    eq1 = [r for r in kpi_rows if r[0] <= dt.datetime(2026, 10, 17, 1, 26, 0)][-1]
    P("\nkpi_ledger boundaries (W12 close = last row Fri Oct 9; end = report snapshot):")
    P("   W12-close row   %s  equity=%.2f balance=%.2f open_pnl=%.2f" % eq0)
    P("   report-time row %s  equity=%.2f balance=%.2f open_pnl=%.2f" % eq1)
    d_eq = eq1[1] - eq0[1]
    d_bal = eq1[2] - eq0[2]
    d_op = eq1[3] - eq0[3]
    P("   delta equity   = %+.2f" % d_eq)
    P("   delta balance  = %+.2f  (= closed P&L since W12 close)" % d_bal)
    P("   delta open_pnl = %+.2f" % d_op)
    P("   check: d_eq(%+.2f) == d_bal(%+.2f) + d_op(%+.2f) = %+.2f" % (d_eq, d_bal, d_op, d_bal + d_op))
    P("\nBalance identity:  d_bal  ==  (W13 closed %+.2f) + (Oct10-11 bridge %+.2f) = %+.2f"
      % (tot_n, bn, tot_n + bn))
    P("\nReconciliation of +$83.74 (W13 closed) vs equity change:")
    P("   W13 closed net                 = %+.2f" % tot_n)
    P("   equity change (W12 close->now) = %+.2f" % d_eq)
    P("   gap                            = %+.2f" % (tot_n - d_eq))
    P("   EXPLANATION (NOT just floating P&L):")
    P("     gap = (Oct10-11 weekend closes %+.2f) + (floating open P&L change %+.2f) = %+.2f"
      % (-bn, -d_op, -bn - d_op))
    P("   The dominant part of the $38 'gap' is the Sun Oct 11 weekend crypto")
    P("   closes (%+.2f), OUTSIDE the Mon-Fri W13 window; only %+.2f is floating P&L."
      % (bn, -d_op))
    P("   NOTE: draft's suggested $38 = 'floating P&L' is INCOMPLETE; corrected here.")
    return w13, tot_n, d_eq, d_op

# ---------------- A3: R3 ----------------
def boot_mean_lower(x, n=10000, seed=42, pct=2.5):
    x = np.asarray(x, float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, len(x), size=(n, len(x)))
    means = x[idx].mean(axis=1)
    return np.percentile(means, pct), np.percentile(means, 100 - pct)

def boot_week_lower(pairs, n=10000, seed=42, pct=2.5):
    # pairs: list of (iso_week_key, value); weekly-block bootstrap
    from collections import defaultdict
    wk = defaultdict(list)
    for k, v in pairs: wk[k].append(v)
    keys = list(wk.keys())
    rng = np.random.default_rng(seed)
    means = np.empty(n)
    for i in range(n):
        pick = rng.integers(0, len(keys), size=len(keys))
        vals = []
        for j in pick: vals.extend(wk[keys[j]])
        means[i] = np.mean(vals)
    return np.percentile(means, pct), np.percentile(means, 100 - pct)

def a3_r3(positions):
    P("\n" + "=" * 70)
    P("A3. CAB count reconcile + R3 status")
    P("=" * 70)
    net = lambda p: p["profit"] + p["comm"] + p["swap"]
    def inwin(p, a, b): return a <= p["close"] <= b
    w12 = [p for p in positions if inwin(p, dt.datetime(2026, 10, 5), dt.datetime(2026, 10, 9, 23, 59, 59))]
    w13 = [p for p in positions if inwin(p, dt.datetime(2026, 10, 12), dt.datetime(2026, 10, 16, 23, 59, 59))]
    w1213 = [p for p in positions if inwin(p, dt.datetime(2026, 10, 5), dt.datetime(2026, 10, 16, 23, 59, 59))]
    cnt = lambda lst, b: sum(1 for p in lst if p["bot"] == b)
    P("CAB closed counts by window (close-time basis):")
    P("   W12 (Oct 5-9)        CAB n=%d" % cnt(w12, "CAB"))
    P("   W13 (Oct 12-16)      CAB n=%d" % cnt(w13, "CAB"))
    P("   W12+W13 (Oct 5-16)   CAB n=%d" % cnt(w1213, "CAB"))
    P("   W12+W13 (Oct 5-16)   ST  n=%d" % cnt(w1213, "ST"))
    P("   RECONCILE: W12 plan '68' = CAB Oct 5-9 only. Oct 5-16 (W12+W13) = %d." % cnt(w1213, "CAB"))
    P("   R3 formal window is W12-W14 (Oct 5-Oct 23); only Oct 5-16 available now.")
    P("")
    P("R3 definition (WEEK12_TRADING_PLAN.md section 4): by end of W14 a bot passes")
    P("if, over >=100 closed trades inside W12-W14 only, net of spread and commission,")
    P("the 95% lower bound of mean net $/trade > 0. net = profit+commission+swap")
    P("(MT5 profit already includes spread on market fills; commission and swap added).")
    for bot in ("CAB", "ST"):
        vals = [net(p) for p in w1213 if p["bot"] == bot]
        pairs = [(p["close"].isocalendar()[:2], net(p)) for p in w1213 if p["bot"] == bot]
        n = len(vals)
        if n == 0:
            P("\n%s: no trades" % bot); continue
        m = float(np.mean(vals))
        lo2, hi2 = boot_mean_lower(vals, pct=2.5)
        lo5, hi5 = boot_mean_lower(vals, pct=5.0)
        wlo, whi = boot_week_lower(pairs, pct=2.5)
        wr = 100.0 * sum(1 for v in vals if v > 0) / n
        P("\n%s (W12-W14 window, Oct 5-16 data): n=%d" % (bot, n))
        P("   mean net $/trade = %+.3f ; WR=%.1f%%" % (m, wr))
        P("   i.i.d. bootstrap 95%% CI (2.5-97.5): [%+.3f, %+.3f]" % (lo2, hi2))
        P("   one-sided 95%% lower (5th pct): %+.3f" % lo5)
        P("   weekly-block bootstrap 95%% CI: [%+.3f, %+.3f]" % (wlo, whi))
        passes = (n >= 100) and (lo5 > 0)
        P("   R3 PASS? %s   (n>=100: %s ; lower bound >0: %s)" % (passes, n >= 100, lo5 > 0))
    # Ghost note
    P("\nGHOST 202: live path closed (switch off since Oct 3); cannot reach n>=100.")
    P("GHOST_204: n=%d in Oct5-16 (no R3 path)." % cnt(w1213, "GHOST_204"))

def main():
    positions = parse_report()
    P("parsed report positions: %d" % len(positions))
    kpi = a1_kpi()
    a2_reconcile(positions, kpi)
    a3_r3(positions)
    P("\n(Report written: %s)" % OUT)
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUTL) + "\n")

if __name__ == "__main__":
    main()
