"""v2_full_analysis.py -- V2 (account 474228887) full-history trade analysis.

READ-ONLY. Parses v2/ReportHistory-474228887.html (fresh export 2026-11-01 12:26,
true UTC) plus the V2 ledgers. No MT5 import, no orders, no config writes.

Sections:
  A  report metadata / equity
  B  all-time by bot
  C  weekly table (ISO weeks)
  D  post-T0 book
  E  W44 (2026-10-26..10-30) detail: bot, exit, symbol, hold, session, side
  F  balance path / drawdown (from the deals table)
  G  concentration (top trades, ex-top-3)
  H  per-symbol post-T0 (n >= 30)
  I  instrumentation coverage: exit ledger, runner log, guards, shadow
  J  consistency checks
"""
import csv
import os
import re
import sys
import json
import statistics as st
import datetime as dt
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "w14_close"))
import w14_lib as L

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)

REPORT = os.path.join(ROOT, "v2", "ReportHistory-474228887.html")

CMAP = {"ST_V2": "ST", "CAB_INV_V2": "CAB", "CAB_REV_CLOSE_V2": "CAB",
        "G_REV_V2": "GHOST_REV", "G_CACHE_V2": "GHOST_CACHE", "G_SCL_V2": "GHOST_SCL"}
BOTS = ("CAB", "ST", "GHOST_CACHE", "GHOST_REV", "GHOST_SCL", "OTHER")
T0 = dt.datetime(2026, 9, 28, 1, 19, 40)


def botof(p):
    return CMAP.get((p["comment"] or "").strip(), "OTHER")


def v2_exit(p):
    c = (p.get("deal_comment") or "").strip()
    if c.startswith("CAB_REV_CLOSE"):
        return "CAB_REVERSAL"
    if c.startswith("[sl"):
        return "broker_SL"
    if c.startswith("[tp"):
        return "broker_TP"
    if c.startswith("DECAYING_TIMEOUT"):
        return "DECAYING_TIMEOUT"
    if c.startswith("DEAD"):
        return c.split("|")[1] if "|" in c else "DEAD"
    if c == "":
        return "runner_market_close"
    return c[:24]


def stats(rows):
    n = len(rows)
    if n == 0:
        return None
    nets = [r["net"] for r in rows]
    wins = [x for x in nets if x > 0]
    gw = sum(wins)
    gl = -sum(x for x in nets if x < 0)
    mean = sum(nets) / n
    sd = st.pstdev(nets) if n > 1 else 0.0
    se = sd / n ** 0.5 if n > 1 else 0.0
    return dict(n=n, net=sum(nets), mean=mean, wr=100.0 * len(wins) / n,
                pf=(gw / gl if gl > 0 else float("inf")),
                sd=sd, t=(mean / se if se else 0.0),
                lo=mean - 1.96 * se, hi=mean + 1.96 * se)


def line(tag, s, w=16):
    return ("%-*s %-5d %-10.2f %-10.3f %-7.1f %-6s %-7.2f [%+.2f, %+.2f]"
            % (w, tag, s["n"], s["net"], s["mean"], s["wr"],
               ("%.2f" % s["pf"]) if s["pf"] != float("inf") else "inf",
               s["t"], s["lo"], s["hi"]))


def main():
    pos, deals = L.parse_report(REPORT)
    L.attach_deal_comments(pos, deals)
    for p in pos:
        p["bot"] = botof(p)
        p["exit"] = v2_exit(p)

    txt = L._decode(REPORT)
    W44 = (dt.datetime(2026, 10, 26), dt.datetime(2026, 10, 31))

    # ---------------------------------------------------------------- A
    P("=" * 118)
    P("V2 ACCOUNT 474228887 -- FULL TRADE ANALYSIS")
    P("source: v2/ReportHistory-474228887.html  (exported 2026-11-01 12:26, true UTC)")
    P("net $ = profit + commission + swap | bots by position comment | exit by out-deal comment")
    P("=" * 118)
    summary = {}
    for key in ("Balance:", "Equity:", "Floating P/L:", "Credit Facility:",
                "Balance Drawdown:", "Balance Drawdown Absolute:",
                "Balance Drawdown Maximal:", "Balance Drawdown Relative:"):
        m = re.search(re.escape(key) + r"\s*</td>\s*<td[^>]*>(.*?)</td>", txt, re.S)
        if m:
            summary[key] = re.sub(r"<[^>]+>|\s+", " ", m.group(1)).strip()
    P("closed positions: %d | deals: %d | first close %s | last close %s"
      % (len(pos), len(deals), min(p["close_utc"] for p in pos), max(p["close_utc"] for p in pos)))
    for k, v in summary.items():
        P("  %-28s %s" % (k, v))
    P("  comment mix: %s" % {k: v for k, v in Counter((p["comment"] or "(blank)") for p in pos).most_common()})

    # ---------------------------------------------------------------- B
    P("\n--- B. ALL-TIME BY BOT ---")
    P("%-16s %-5s %-10s %-10s %-7s %-6s %-7s %s" % ("bot", "n", "net $", "mean $/tr", "WR%", "PF", "t", "95% CI on mean"))
    for b in BOTS:
        s = stats([p for p in pos if p["bot"] == b])
        if s:
            P(line(b, s))

    # ---------------------------------------------------------------- C
    P("\n--- C. WEEKLY (ISO weeks, all closes) ---")
    P("%-6s %-24s %-5s %-9s %-9s %-7s | %s" % ("week", "span", "n", "net $", "mean", "WR%", "bot split n/net"))
    wk = defaultdict(list)
    for p in pos:
        wk[p["close_utc"].isocalendar()[1]].append(p)
    for w in sorted(wk):
        rows = sorted(wk[w], key=lambda p: p["close_utc"])
        s = stats(rows)
        parts = []
        for b in BOTS:
            sub = [p for p in rows if p["bot"] == b]
            if sub:
                parts.append("%s %d/%+.0f" % (b, len(sub), sum(x["net"] for x in sub)))
        P("W%-5d %-24s %-5d %-9.2f %-9.3f %-7.1f | %s"
          % (w, "%s..%s" % (rows[0]["close_utc"].strftime("%m-%d"), rows[-1]["close_utc"].strftime("%m-%d")),
             s["n"], s["net"], s["mean"], s["wr"], ", ".join(parts)))

    # ---------------------------------------------------------------- D
    P("\n--- D. POST-T0 BOOK (change set live 2026-09-28 01:19:40) ---")
    P("%-16s %-5s %-10s %-10s %-7s %-6s %-7s %s" % ("cohort", "n", "net $", "mean $/tr", "WR%", "PF", "t", "95% CI"))
    post = [p for p in pos if p["close_utc"] >= T0]
    P(line("post-T0 all", stats(post)))
    for b in BOTS:
        s = stats([p for p in post if p["bot"] == b])
        if s:
            P(line("  " + b, s))
    pre7 = [p for p in pos if T0 - dt.timedelta(days=14) <= p["close_utc"] < T0]
    P(line("14d pre-T0", stats(pre7)))

    # ---------------------------------------------------------------- E
    P("\n--- E. LAST WEEK W44: closes 2026-10-26 00:00 .. 2026-10-30 23:59:59 UTC ---")
    w44 = [p for p in pos if W44[0] <= p["close_utc"] < W44[1]]
    w43 = [p for p in pos if dt.datetime(2026, 10, 19) <= p["close_utc"] < dt.datetime(2026, 10, 24)]
    P("W44 closes %d | W43 closes %d" % (len(w44), len(w43)))
    if not w44:
        P("NO CLOSES IN W44 -- report may not cover the week.")
    else:
        P("%-16s %-5s %-10s %-10s %-7s %-6s %-7s %s" % ("cohort", "n", "net $", "mean $/tr", "WR%", "PF", "t", "95% CI"))
        P(line("W44 all", stats(w44)))
        P(line("W43 all", stats(w43)))
        for b in BOTS:
            s = stats([p for p in w44 if p["bot"] == b])
            if s:
                P(line("  " + b, s))
        P("\nW44 exit mix:")
        P("%-16s %-24s %-5s %-9s %-9s %-7s" % ("bot", "exit", "n", "net $", "mean", "WR%"))
        tax = defaultdict(list)
        for p in w44:
            tax[(p["bot"], p["exit"])].append(p)
        for k in sorted(tax, key=lambda k: -len(tax[k])):
            s = stats(tax[k])
            P("%-16s %-24s %-5d %-9.2f %-9.3f %-7.1f" % (k[0], k[1][:24], s["n"], s["net"], s["mean"], s["wr"]))
        P("\nW44 by symbol:")
        P("%-10s %-5s %-9s %-9s %-7s | %s" % ("symbol", "n", "net $", "mean", "WR%", "bots"))
        for sym in sorted({p["symbol"] for p in w44}):
            sel = [p for p in w44 if p["symbol"] == sym]
            s = stats(sel)
            parts = ["%s %d/%+.0f" % (b, len(su), sum(x["net"] for x in su))
                     for b in BOTS for su in [[x for x in sel if x["bot"] == b]] if su]
            P("%-10s %-5d %-9.2f %-9.3f %-7.1f | %s" % (sym, s["n"], s["net"], s["mean"], s["wr"], ", ".join(parts)))
        P("\nW44 hold buckets:")
        for name, a, b in (("0-15m", 0, .25), ("15-60m", .25, 1), ("1-2h", 1, 2),
                           ("2-6h", 2, 6), ("6h+", 6, 1e9)):
            s = stats([p for p in w44 if a <= p["hold_h"] < b])
            if s:
                P("  %-8s n=%-4d net=%+9.2f mean=%+7.3f WR=%.1f%%" % (name, s["n"], s["net"], s["mean"], s["wr"]))
        P("\nW44 direction / session:")
        for side in ("BUY", "SELL"):
            s = stats([p for p in w44 if p["side"] == side])
            if s:
                P("  %-5s n=%-4d net=%+9.2f mean=%+7.3f WR=%.1f%%" % (side, s["n"], s["net"], s["mean"], s["wr"]))
        def sess(h):
            return ("ASIAN" if 0 <= h < 7 else "LONDON" if 7 <= h < 12 else
                    "OVERLAP" if 12 <= h < 16 else "NY" if 16 <= h < 21 else "LATE")
        bys = defaultdict(list)
        for p in w44:
            bys[sess(p["open_utc"].hour)].append(p)
        for k in ("ASIAN", "LONDON", "OVERLAP", "NY", "LATE"):
            if bys[k]:
                s = stats(bys[k])
                P("  %-8s n=%-4d net=%+9.2f mean=%+7.3f WR=%.1f%%" % (k, s["n"], s["net"], s["mean"], s["wr"]))
        P("\nW44 all closes, chronological:")
        P("  %-10s %-8s %-5s %-4s %-19s %-19s %-7s %-9s %-9s"
          % ("symbol", "bot", "side", "lot", "open_utc", "close_utc", "hold_h", "net $", "exit"))
        for p in sorted(w44, key=lambda x: x["close_utc"]):
            P("  %-10s %-8s %-5s %-4s %-19s %-19s %-7.2f %-9.2f %-9s"
              % (p["symbol"], p["bot"], p["side"], p["volume"],
                 p["open_utc"].strftime("%m-%d %H:%M:%S"), p["close_utc"].strftime("%m-%d %H:%M:%S"),
                 p["hold_h"], p["net"], p["exit"][:12]))

    # ---------------------------------------------------------------- F
    P("\n--- F. BALANCE PATH + DRAWDOWN (closed-trade balance from the deals table) ---")
    bal = [(d["time_utc"], float(str(d["balance"]).replace(" ", "").replace("\u00a0", "")))
           for d in deals if d["direction"] == "out" and str(d["balance"]).strip()]
    if bal:
        peak, mdd, mdd_at = -1e18, 0.0, None
        for t, v in bal:
            peak = max(peak, v)
            dd = peak - v
            if dd > mdd:
                mdd, mdd_at = dd, t
        P("first out-deal balance %.2f (%s) -> last %.2f (%s)"
          % (bal[0][1], bal[0][0], bal[-1][1], bal[-1][0]))
        P("max closed-balance drawdown %.2f (peak->trough), trough at %s" % (mdd, mdd_at))
        P("peak balance %.2f (%.1f%% of peak at trough)" % (peak, 100.0 * (peak - mdd) / peak))
        # month-end snapshots
        seen = {}
        for t, v in bal:
            seen[(t.year, t.month, t.day)] = v
        P("daily last balance, last 20 trading days:")
        for k in sorted(seen)[-20:]:
            P("  %04d-%02d-%02d  %10.2f" % (k[0], k[1], k[2], seen[k]))
        # non-trade balance movements (deposits/withdrawals/corrections)
        P("deal types: %s" % Counter(d["direction"] for d in deals))
        diffs = []
        prev = None
        for d in deals:
            try:
                b = float(str(d["balance"]).replace(" ", "").replace("\u00a0", ""))
            except Exception:
                continue
            if prev is not None:
                expect = prev + d["profit"] + d["commission"] + d["swap"]
                if abs(b - expect) > 0.02:
                    diffs.append((d["time_utc"], prev, b, d["profit"], d["direction"]))
            prev = b
        P("balance steps not explained by the deal (n=%d):" % len(diffs))
        for x in diffs[:15]:
            P("  %s  prev %.2f -> %.2f  (deal profit %+.2f, %s)" % (x[0], x[1], x[2], x[3], x[4]))

    # ---------------------------------------------------------------- G
    P("\n--- G. CONCENTRATION ---")
    for tag, rows in (("all-time", pos), ("post-T0", post), ("W44", w44)):
        if not rows:
            continue
        s = stats(rows)
        worst = sorted(rows, key=lambda p: p["net"])[:3]
        best = sorted(rows, key=lambda p: -p["net"])[:3]
        ex_w = stats([p for p in rows if p not in worst])
        P("%-10s n=%-5d net=%+9.2f | best3 %s | worst3 %s | ex-worst3 mean=%+.3f"
          % (tag, s["n"], s["net"],
             ["%s %s %+.1f" % (p["symbol"], p["bot"], p["net"]) for p in best],
             ["%s %s %+.1f" % (p["symbol"], p["bot"], p["net"]) for p in worst],
             ex_w["mean"] if ex_w else 0.0))

    # ---------------------------------------------------------------- H
    P("\n--- H. PER-SYMBOL, POST-T0 (n >= 30) ---")
    P("%-10s %-5s %-9s %-9s %-7s | %s" % ("symbol", "n", "net $", "mean", "WR%", "bot split"))
    for sym in sorted({p["symbol"] for p in post}):
        rows = [p for p in post if p["symbol"] == sym]
        if len(rows) < 30:
            continue
        s = stats(rows)
        parts = ["%s %d/%+.0f" % (b, len(su), sum(x["net"] for x in su))
                 for b in BOTS for su in [[x for x in rows if x["bot"] == b]] if su]
        P("%-10s %-5d %-9.2f %-9.3f %-7.1f | %s" % (sym, s["n"], s["net"], s["mean"], s["wr"], ", ".join(parts)))

    # ---------------------------------------------------------------- I
    P("\n--- I. INSTRUMENTATION COVERAGE ---")
    led_path = os.path.join(ROOT, "v2_exit_ledger.csv")
    led = list(csv.DictReader(open(led_path, encoding="utf-8", errors="replace")))
    P("v2_exit_ledger.csv rows %d | span %s .. %s"
      % (len(led), led[0]["CloseTime"] if led else "-", led[-1]["CloseTime"] if led else "-"))
    byw = Counter()
    for r in led:
        try:
            byw[dt.datetime.strptime(r["CloseTime"][:10], "%Y-%m-%d").isocalendar()[1]] += 1
        except Exception:
            pass
    P("ledger rows per ISO week: %s" % dict(sorted(byw.items())))
    P("report closes per ISO week: %s" % {w: len(v) for w, v in sorted(wk.items())})
    P("ledger coverage W44: %d of %d closes" % (byw.get(44, 0), len(w44)))
    P("ledger exits W44: %s" % dict(Counter(r["ExitReason"] for r in led
                                            if r["CloseTime"][:10] >= "2026-10-26")))
    logs = sorted([f for f in os.listdir(os.path.join(ROOT, "logs")) if f.startswith("v2_unified_runner.log")])
    stamps = []
    for f in logs:
        p = os.path.join(ROOT, "logs", f)
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            first = last = None
            for ln in fh:
                if len(ln) > 19 and ln[4] == "-" and ln[7] == "-":
                    if first is None:
                        first = ln[:19]
                    last = ln[:19]
        stamps.append((f, os.path.getsize(p), first, last))
    P("runner log segments (wall clock = UTC+3):")
    for f, sz, a, b in stamps:
        P("  %-26s %8.1f MB  %s .. %s" % (f, sz / 1e6, a, b))
    if stamps:
        t0 = dt.datetime.strptime(min(x[2] for x in stamps if x[2]), "%Y-%m-%d %H:%M:%S")
        t1 = dt.datetime.strptime(max(x[3] for x in stamps if x[3]), "%Y-%m-%d %H:%M:%S")
        P("  total retained span: %.1f h (UTC %s .. %s)"
          % ((t1 - t0).total_seconds() / 3600.0, t0 - dt.timedelta(hours=3), t1 - dt.timedelta(hours=3)))
    g = os.path.join(ROOT, "logs", "v2_risk_guard.csv")
    if os.path.exists(g):
        gr = list(csv.DictReader(open(g, encoding="utf-8", errors="replace")))
        P("v2_risk_guard.csv rows %d | span %s .. %s | W44 rows %d"
          % (len(gr), gr[0]["timestamp_utc"], gr[-1]["timestamp_utc"],
             sum(1 for r in gr if r["timestamp_utc"][:10] >= "2026-10-26")))
        P("  W44 decisions: %s" % dict(Counter(r["decision"] for r in gr if r["timestamp_utc"][:10] >= "2026-10-26")))
    sh = os.path.join(ROOT, "logs", "v2_shadow_inverted_ghost.csv")
    if os.path.exists(sh):
        sr = list(csv.DictReader(open(sh, encoding="utf-8", errors="replace")))
        P("v2_shadow_inverted_ghost.csv rows %d | span %s .. %s | W44 signals %d"
          % (len(sr), sr[0]["signal_ts_utc"], sr[-1]["signal_ts_utc"],
             len({r["signal_utc"] if "signal_utc" in r else r["signal_ts_utc"] for r in sr
                  if r["signal_ts_utc"][:10] >= "2026-10-26"})))

    # ---------------------------------------------------------------- J
    P("\n--- J. CONSISTENCY CHECKS ---")
    P("sum of closed net (report) = %+.2f" % sum(p["net"] for p in pos))
    P("last out-deal balance      = %s" % (bal[-1][1] if bal else "-"))
    P("report Balance/Equity fields = %s" % summary)
    P("tickets duplicated in positions: %d"
      % sum(1 for k, v in Counter(p["ticket"] for p in pos).items() if v > 1))
    P("positions with no matched out-deal: %d" % sum(1 for p in pos if p.get("deal_comment") is None))
    P("volume/count of deals vs positions: %d vs %d" % (len(deals) // 2, len(pos)))

    os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
    out = os.path.join(HERE, "raw", "v2_full_analysis.txt")
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
