"""step1_ledger.py -- W14 close, STEP 1 (read-only).

Closed-position ledger from ReportHistory-474167713.html (true UTC).

  W14     = closed 2026-10-19 00:00:00 .. 2026-10-23 23:59:59 UTC
  WEEKEND = closed 2026-10-17 00:00:00 .. 2026-10-18 23:59:59 UTC
  Bots    ST = comment "SuperTrend Bot v2.2"; CAB = "cab_managed";
          Ghost204 = "SNIPER_GC"; anything else = OTHER (listed).
  net $   = profit + commission + swap
"""
import os
import sys
import csv
import datetime as dt
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import w14_lib as L

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)

W14A = dt.datetime(2026, 10, 19, 0, 0, 0)
W14B = dt.datetime(2026, 10, 23, 23, 59, 59)
WEA = dt.datetime(2026, 10, 17, 0, 0, 0)
WEB = dt.datetime(2026, 10, 18, 23, 59, 59)


def stats(rows):
    n = len(rows)
    if not n:
        return dict(n=0, wr=None, net=0.0, avg=None, ex3=None, buy=None, sell=None)
    nets = [r["net"] for r in rows]
    wins = sum(1 for x in nets if x > 0)
    top3 = sorted(nets, reverse=True)[:3]
    buy = [r for r in rows if r["side"] == "BUY"]
    sell = [r for r in rows if r["side"] == "SELL"]
    return dict(n=n, wr=100.0 * wins / n, net=sum(nets), avg=sum(nets) / n,
                ex3=sum(nets) - sum(top3), wins=wins,
                buy=(len(buy), sum(r["net"] for r in buy)),
                sell=(len(sell), sum(r["net"] for r in sell)))


def block(title, rows_):
    P("\n%s" % title)
    P("%-10s %-5s %-8s %-10s %-10s %-11s %-18s %s" %
      ("bot", "n", "WR%", "net $", "avg $/tr", "ex-top-3 $", "BUY n/net", "SELL n/net"))
    order = ["CAB", "ST", "Ghost204", "Ghost", "OTHER"]
    tot = []
    for b in order:
        sel = [r for r in rows_ if r["bot"] == b]
        if not sel:
            continue
        s = stats(sel)
        tot += sel
        P("%-10s %-5d %-8.1f %-10.2f %-10.2f %-11.2f %-18s %s" %
          (b, s["n"], s["wr"], s["net"], s["avg"], s["ex3"],
           "%d / %+.2f" % s["buy"], "%d / %+.2f" % s["sell"]))
    s = stats(tot)
    P("%-10s %-5d %-8.1f %-10.2f %-10.2f %-11.2f %-18s %s" %
      ("ALL", s["n"], s["wr"], s["net"], s["avg"], s["ex3"],
       "%d / %+.2f" % s["buy"], "%d / %+.2f" % s["sell"]))


def main():
    P("=" * 100)
    P("STEP 1 - W14 TRADE LEDGER (closed positions, MT5 report, true UTC)")
    P("Source: ReportHistory-474167713.html (uploaded copy, not re-pulled - terminal was up")
    P("        but the existing export is already dated 2026-10-24 10:14, i.e. after the W14")
    P("        close; no MT5 import was made, per the task's no-MT5 preference).")
    P("Timezone basis: report timestamps ARE true UTC. No +/-3h conversion applied here.")
    P("=" * 100)

    pos, deals = L.parse_report()
    L.attach_deal_comments(pos, deals)
    cab_ex = L.load_cab_exits()
    iv, _ = L.runner_line_stamps()

    P("\nreport closed positions parsed: %d (first %s, last %s UTC)"
      % (len(pos), min(p["close_utc"] for p in pos), max(p["close_utc"] for p in pos)))
    P("Lifetime bot mix (whole report): %s" % dict(Counter(p["bot"] for p in pos)))

    w14 = sorted([p for p in pos if W14A <= p["close_utc"] <= W14B], key=lambda p: p["close_utc"])
    we = sorted([p for p in pos if WEA <= p["close_utc"] <= WEB], key=lambda p: p["close_utc"])

    block("1.1  W14 (closed 2026-10-19 00:00:00 .. 2026-10-23 23:59:59 UTC)", w14)
    block("1.2  Weekend closes (2026-10-17 00:00:00 .. 2026-10-18 23:59:59 UTC)", we)

    P("\n1.3  OTHER rows in W14 (comment -> n)")
    oth = [p for p in w14 if p["bot"] == "OTHER"]
    if not oth:
        P("     none")
    else:
        for c, n in Counter(p["comment"] for p in oth).most_common():
            P("     %-40r %d" % (c, n))
    P("     (W14 has no OTHER rows: every close in the window is ST or CAB.)" if not oth else "")

    # ---- CAB exit taxonomy
    P("\n1.4  CAB by exit type (W14)")
    rows = [p for p in w14 if p["bot"] == "CAB"]
    tax = defaultdict(list)
    for p in rows:
        if p["ticket"] in cab_ex:
            t = cab_ex[p["ticket"]][1]
        elif p["deal_comment"] and p["deal_comment"].startswith("CAB Reversal"):
            t = "REVERSAL"
        elif p["deal_comment"] and p["deal_comment"].startswith("[sl"):
            t = "broker_SL"
        elif p["deal_comment"] and p["deal_comment"].startswith("[tp"):
            t = "broker_TP"
        elif p["deal_comment"] in ("", None) and p["ticket"] not in cab_ex:
            t = "unclassified_market_close"
        else:
            t = "unclassified:" + str(p["deal_comment"])
        tax[t].append(p)
    P("%-24s %-5s %-8s %-11s %-9s" % ("exit type", "n", "WR%", "net $", "avg $/tr"))
    for t in sorted(tax, key=lambda k: -len(tax[k])):
        s = stats(tax[t])
        P("%-24s %-5d %-8.1f %-11.2f %-9.2f" % (t, s["n"], s["wr"], s["net"], s["avg"]))
    s = stats(rows)
    P("%-24s %-5d %-8.1f %-11.2f %-9.2f" % ("TOTAL CAB", s["n"], s["wr"], s["net"], s["avg"]))
    P("  REAPER fired in W14: %d ; HARVESTER in W14: %d"
      % (len(tax.get("REAPER", [])), len(tax.get("HARVESTER", [])) +
         len(tax.get("HARVESTER_FULL", []))))

    # ---- ST exit reasons and symbols
    P("\n1.5  ST by exit reason (W14) - reason read from the MT5 out-deal comment")
    rows = [p for p in w14 if p["bot"] == "ST"]
    tax = defaultdict(list)
    for p in rows:
        tax[L.st_exit_reason(p["deal_comment"])].append(p)
    P("%-20s %-5s %-8s %-11s %-9s %s" % ("exit reason", "n", "WR%", "net $", "avg $/tr", "raw deal comment sample"))
    for t in sorted(tax, key=lambda k: -len(tax[k])):
        s = stats(tax[t])
        P("%-20s %-5d %-8.1f %-11.2f %-9.2f %s" %
          (t, s["n"], s["wr"], s["net"], s["avg"], repr(tax[t][0]["deal_comment"])[:46]))
    s = stats(rows)
    P("%-20s %-5d %-8.1f %-11.2f %-9.2f" % ("TOTAL ST", s["n"], s["wr"], s["net"], s["avg"]))
    P("\n       DEAD subtypes (raw STv2 comment suffix):")
    sub = Counter()
    for p in rows:
        c = p["deal_comment"] or ""
        if c.startswith("STv2|DEAD|"):
            sub[c[len("STv2|DEAD|"):]] += 1
    for k, n in sub.most_common():
        P("         %-24s %d" % (k, n))

    P("\n1.6  ST by symbol (W14)")
    P("%-10s %-5s %-8s %-11s %-9s %s" % ("symbol", "n", "WR%", "net $", "avg $/tr", "exit mix"))
    for sym in sorted({p["symbol"] for p in rows}):
        sel = [p for p in rows if p["symbol"] == sym]
        s = stats(sel)
        mix = Counter(L.st_exit_reason(p["deal_comment"]) for p in sel)
        P("%-10s %-5d %-8.1f %-11.2f %-9.2f %s" % (sym, s["n"], s["wr"], s["net"], s["avg"], dict(mix)))

    # ---- closes while runner not alive
    P("\n1.7  Closes executed while the runner was NOT alive (broker-side / unmanaged)")
    P("     Runner alive intervals (UTC, from log continuity): %s"
      % ", ".join("%s..%s" % (a, b) for a, b in iv))
    scanA = dt.datetime(2026, 10, 9, 0, 0, 0)
    scanB = dt.datetime(2026, 10, 24, 23, 59, 59)
    dead = []
    for p in sorted(pos, key=lambda p: p["close_utc"]):
        if not (scanA <= p["close_utc"] <= scanB):
            continue
        if not L.alive_at(iv, p["close_utc"]):
            dead.append(p)
    P("     window scanned: 2026-10-09 00:00 -> 2026-10-24 23:59:59 UTC (log retention starts %s UTC)"
      % iv[0][0])
    P("     n = %d" % len(dead))
    if dead:
        P("%-20s %-9s %-14s %-6s %-9s %-10s %s" %
          ("close (UTC)", "bot", "ticket", "sym", "net $", "mechanism", "deal comment"))
        for p in dead:
            if p["close_utc"] < iv[0][0]:
                mech = "before_log_retention"
            elif (p["deal_comment"] or "").startswith("[sl"):
                mech = "broker_SL"
            elif (p["deal_comment"] or "").startswith("[tp"):
                mech = "broker_TP"
            else:
                mech = "unknown/none"
            P("%-20s %-9s %-14s %-6s %-9.2f %-10s %s" %
              (p["close_utc"], p["bot"], p["ticket"], p["symbol"], p["net"], mech,
               repr(p["deal_comment"])))
    inw14 = [p for p in dead if W14A <= p["close_utc"] <= W14B]
    inwe = [p for p in dead if WEA <= p["close_utc"] <= WEB]
    P("     of these: inside W14 = %d ; inside the Oct 17-18 weekend = %d" % (len(inw14), len(inwe)))

    # ---- ledger detail dump
    out_csv = os.path.join(L.ROOT, "research", "w14_close", "raw", "w14_trades.csv")
    with open(out_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["window", "close_utc", "open_utc", "hold_h", "ticket", "symbol", "side",
                    "volume", "open_px", "close_px", "sl", "profit", "commission", "swap",
                    "net", "bot", "open_comment", "deal_comment", "cab_exit_type", "runner_alive"])
        for tag, rows_ in (("W14", w14), ("WEEKEND", we)):
            for p in rows_:
                w.writerow([tag, p["close_utc"], p["open_utc"], "%.4f" % p["hold_h"],
                            p["ticket"], p["symbol"], p["side"], p["volume"], p["open_px"],
                            p["close_px"], p["sl"], p["profit"], p["commission"], p["swap"],
                            "%.2f" % p["net"], p["bot"], p["comment"],
                            p["deal_comment"], cab_ex.get(p["ticket"], ("", "", ""))[1],
                            "Y" if L.alive_at(iv, p["close_utc"]) else "N"])
    P("\n[wrote] %s (%d rows)" % (out_csv, len(w14) + len(we)))

    # ---- equity reconciliation
    P("\n1.8  Reconciliation of closed P&L to the equity change")
    led = []
    with open(os.path.join(L.ROOT, "logs", "kpi_ledger.csv"), "r", encoding="utf-8", errors="replace") as fh:
        rd = csv.DictReader(fh)
        for r in rd:
            try:
                led.append((dt.datetime.strptime(r["timestamp_utc"], "%Y-%m-%d %H:%M:%S"),
                            float(r["account_equity"]), float(r["account_balance"]),
                            float(r["open_pnl"])))
            except Exception:
                pass
    led.sort()
    def at_or_before(t):
        best = None
        for row in led:
            if row[0] <= t:
                best = row
            else:
                break
        return best
    s0 = at_or_before(W14A - dt.timedelta(seconds=1))
    s1 = at_or_before(W14B)
    closed_all = sum(p["net"] for p in w14)
    P("  ledger start row   %s  equity=%8.2f balance=%8.2f open_pnl=%+7.2f" %
      (s0[0], s0[1], s0[2], s0[3]))
    P("  ledger end row     %s  equity=%8.2f balance=%8.2f open_pnl=%+7.2f" %
      (s1[0], s1[1], s1[2], s1[3]))
    P("  equity change   = %+8.2f" % (s1[1] - s0[1]))
    P("  balance change  = %+8.2f" % (s1[2] - s0[2]))
    P("  closed P&L (all bots, report) = %+8.2f  (n=%d)" % (closed_all, len(w14)))
    P("  open-P&L change = %+8.2f   (end %+.2f - start %+.2f)"
      % (s1[3] - s0[3], s1[3], s0[3]))
    P("  check: closed P&L + open-P&L change = %+8.2f  vs equity change %+8.2f  (residual %+.2f)"
      % (closed_all + (s1[3] - s0[3]), s1[1] - s0[1],
         (s1[1] - s0[1]) - (closed_all + (s1[3] - s0[3]))))
    P("  balance change - closed P&L residual = %+.2f (should be ~0; demo commission/swap = 0,"
      % ((s1[2] - s0[2]) - closed_all))
    P("   so any gap is deposit/withdrawal or a close that is not in the report window)")
    P("\n  EQUITY CLOSE Friday 2026-10-23 = %.2f  (balance %.2f, open P&L %+.2f) at ledger row %s"
      % (s1[1], s1[2], s1[3], s1[0]))

    os.makedirs(os.path.join(L.ROOT, "research", "w14_close", "raw"), exist_ok=True)
    out = os.path.join(L.ROOT, "research", "w14_close", "raw", "step1_ledger.txt")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
