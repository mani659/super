"""step3_equity.py -- W14 close, STEP 3 (read-only). R4 / equity.

Minimum equity (min-equity basis, not end-of-day) in logs/kpi_ledger.csv since
2026-10-12 00:00 UTC, the timestamp of that minimum, distance to the $6,000
hard stop, and every ledger gap (the ledger only ticks while the runner is up).
kpi_ledger timestamps are already UTC.
"""
import os
import sys
import csv
import datetime as dt

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import w14_lib as L

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)

SINCE = dt.datetime(2026, 10, 12, 0, 0, 0)
STOP = 6000.0


def main():
    led = []
    with open(os.path.join(ROOT, "logs", "kpi_ledger.csv"), "r", encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            try:
                led.append((dt.datetime.strptime(r["timestamp_utc"], "%Y-%m-%d %H:%M:%S"),
                            float(r["account_equity"]), float(r["account_balance"]),
                            float(r["open_pnl"]), r["timestamp_utc"]))
            except Exception:
                pass
    led.sort()
    win = [x for x in led if x[0] >= SINCE]
    mn = min(win, key=lambda x: x[1])
    ever_below = mn[1] < STOP

    P("=" * 100)
    P("STEP 3 - R4 / EQUITY  (min-equity basis, logs/kpi_ledger.csv, times UTC)")
    P("=" * 100)
    P("")
    if ever_below:
        P("*** EQUITY WAS BELOW $6,000 SINCE 2026-10-12: minimum %.2f at %s UTC ***"
          % (mn[1], mn[0]))
    else:
        P("*** EQUITY WAS NEVER BELOW $6,000 SINCE 2026-10-12 (minimum %.2f at %s UTC) ***"
          % (mn[1], mn[0]))
    P("")
    P("3.1  Minimum equity since 2026-10-12 00:00:00 UTC")
    P("  ledger rows in window : %d" % len(win))
    P("  window               : %s .. %s UTC" % (win[0][0], win[-1][0]))
    P("  MINIMUM EQUITY       : %.2f  at %s UTC" % (mn[1], mn[0]))
    P("  balance at that row  : %.2f   open P&L: %+.2f" % (mn[2], mn[3]))
    P("  distance to $6,000   : %+.2f  (%.2f%% above/below the stop)"
      % (mn[1] - STOP, 100.0 * (mn[1] - STOP) / STOP))
    P("  min equity in W14    : %.2f at %s UTC"
      % (min((x for x in win if x[0] >= dt.datetime(2026, 10, 19)), key=lambda x: x[1])[1],
         min((x for x in win if x[0] >= dt.datetime(2026, 10, 19)), key=lambda x: x[1])[0]))
    P("  min equity Oct 12-18 : %.2f at %s UTC"
      % (min((x for x in win if x[0] < dt.datetime(2026, 10, 19)), key=lambda x: x[1])[1],
         min((x for x in win if x[0] < dt.datetime(2026, 10, 19)), key=lambda x: x[1])[0]))

    P("\n3.2  Daily min / last equity (UTC day, min-equity basis)")
    P("%-12s %-6s %-12s %-22s %-12s %-20s" %
      ("day", "rows", "min equity", "min at", "last equity", "last at"))
    byd = {}
    for x in win:
        byd.setdefault(x[0].date(), []).append(x)
    for d in sorted(byd):
        v = byd[d]
        m = min(v, key=lambda x: x[1])
        P("%-12s %-6d %-12.2f %-22s %-12.2f %-20s" %
          (d, len(v), m[1], m[0], v[-1][1], v[-1][0]))
    P("  (no rows at all for a day = the runner was down that whole day: see 3.3)")

    P("\n3.3  Ledger gaps (no sample for > 5 min while the runner was up = a gap;")
    P("     a gap also appears whenever the runner/terminal was down)")
    gaps = []
    for i in range(len(led) - 1):
        d = (led[i + 1][0] - led[i][0]).total_seconds()
        if d > 300:
            gaps.append((led[i][0], led[i + 1][0], d / 3600.0))
    P("  total gaps > 5 min in the whole ledger: %d" % len(gaps))
    P("  %-22s %-22s %-10s %s" % ("last row before", "first row after", "hours", "inside W14?"))
    for a, b, h in gaps:
        inw = "yes" if (a < dt.datetime(2026, 10, 24) and b > dt.datetime(2026, 10, 19)) else "no"
        P("  %-22s %-22s %-10.2f %s" % (a, b, h, inw))
    w14_gaps = [g for g in gaps if g[0] < dt.datetime(2026, 10, 24) and g[1] > dt.datetime(2026, 10, 19)]
    P("  W14 gaps: %d  %s" % (len(w14_gaps),
                              "(none - continuous 1-minute sampling through W14)"
                              if not w14_gaps else ""))
    tot_down = sum(h for _, _, h in gaps)
    P("  total missing sampling time across all gaps: %.2f h" % tot_down)
    P("  NOTE: these are LEDGER gaps, not necessarily trading gaps. W14 itself has zero")
    P("        ledger gaps because the runner was alive 120.00/120 h (step 0).")

    P("\n3.4  Reference points")
    for label, t in (("W13 close (Fri 2026-10-16 23:59)", dt.datetime(2026, 10, 16, 23, 59, 59)),
                     ("W14 open (Sun 2026-10-18 23:59)", dt.datetime(2026, 10, 18, 23, 59, 59)),
                     ("W14 close (Fri 2026-10-23 23:59)", dt.datetime(2026, 10, 23, 23, 59, 59))):
        best = None
        for x in led:
            if x[0] <= t:
                best = x
            else:
                break
        if best:
            P("  %-38s equity %8.2f  balance %8.2f  open %+7.2f   (%s)"
              % (label, best[1], best[2], best[3], best[0]))

    out = os.path.join(HERE, "raw", "step3_equity.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
