"""analyze_v2_week.py -- V2 (account 474228887) trade analysis for the last complete week.

Window: 2026-10-19 00:00:00 .. 2026-10-23 23:59:59 UTC (W14, Mon-Fri).
Prior week: 2026-10-12 .. 2026-10-16 for comparison.

Sources (all read-only):
  v2/ReportHistory-474228887.html      closed positions, TRUE UTC
  v2_exit_ledger.csv                   runner-side ledger (R, exit reason, broker flag)
  v2_trade_ledger.jsonl                entry ledger
  logs/v2_risk_guard.csv               guard census
  logs/v2_shadow_inverted_ghost.csv    inverted-Ghost shadow
  v2_session_log.csv                   runner events
"""
import csv
import os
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

W0 = dt.datetime(2026, 10, 19)
W1 = dt.datetime(2026, 10, 24)
P0 = dt.datetime(2026, 10, 12)
P1 = dt.datetime(2026, 10, 17)

CMAP = {"ST_V2": "ST", "CAB_INV_V2": "CAB", "CAB_REV_CLOSE_V2": "CAB",
        "G_REV_V2": "GHOST_REV", "G_CACHE_V2": "GHOST_CACHE", "G_SCL_V2": "GHOST_SCL"}


def botof(p):
    return CMAP.get((p["comment"] or "").strip(), "OTHER")


def v2_exit(p, ledger):
    c = (p["deal_comment"] or "").strip()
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
    gross_win = sum(wins)
    gross_loss = -sum(x for x in nets if x < 0)
    mean = sum(nets) / n
    sd = st.pstdev(nets) if n > 1 else 0.0
    t = mean / (sd / n ** 0.5) if n > 1 and sd > 0 else 0.0
    se = sd / n ** 0.5 if n > 1 else 0.0
    return dict(n=n, net=sum(nets), mean=mean, wr=100.0 * len(wins) / n,
                pf=(gross_win / gross_loss if gross_loss > 0 else float("inf")),
                sd=sd, t=t, lo=mean - 1.96 * se, hi=mean + 1.96 * se)


def line(tag, s):
    return ("%-12s %-5d %-9.2f %-9.3f %-7.1f %-6s %-7.2f  [%+.2f, %+.2f]"
            % (tag, s["n"], s["net"], s["mean"], s["wr"],
               ("%.2f" % s["pf"]) if s["pf"] != float("inf") else "inf",
               s["t"], s["lo"], s["hi"]))


def main():
    pos, deals = L.parse_report(os.path.join(ROOT, "v2", "ReportHistory-474228887.html"))
    L.attach_deal_comments(pos, deals)
    for p in pos:
        p["bot"] = botof(p)
    wk = sorted([p for p in pos if W0 <= p["close_utc"] < W1], key=lambda p: p["close_utc"])
    pw = [p for p in pos if P0 <= p["close_utc"] < P1]

    P("=" * 104)
    P("V2 (account 474228887) — LAST WEEK 2026-10-19 00:00 .. 2026-10-23 23:59:59 UTC")
    P("Source: v2/ReportHistory-474228887.html (true UTC). net $ = profit + commission + swap.")
    P("=" * 104)
    P("\nreport span %s .. %s | closed positions all-time %d"
      % (min(p["close_utc"] for p in pos), max(p["close_utc"] for p in pos), len(pos)))
    P("last week closes: %d   prior week (Oct 12-16): %d" % (len(wk), len(pw)))
    P("bot mix this week: %s" % dict(Counter(p["bot"] for p in wk)))

    P("\n--- 1. WEEK HEADLINE vs PRIOR WEEK ---")
    P("%-12s %-5s %-9s %-9s %-7s %-6s %-7s  %s" %
      ("window", "n", "net $", "mean $/tr", "WR%", "PF", "t", "95% CI on mean"))
    for tag, rows in (("last week", wk), ("prior week", pw)):
        s = stats(rows)
        if s:
            P(line(tag, s))
    P("\nBy bot:")
    P("%-12s %-5s %-9s %-9s %-7s %-6s %-7s  %s" %
      ("bot", "n", "net $", "mean $/tr", "WR%", "PF", "t", "95% CI on mean"))
    for b in ("CAB", "ST", "GHOST_CACHE", "GHOST_REV", "OTHER"):
        s = stats([p for p in wk if p["bot"] == b])
        if s:
            P(line(b, s))
    for b in ("CAB", "ST", "GHOST_CACHE"):
        s = stats([p for p in pw if p["bot"] == b])
        if s:
            P(line(b + " (prev)", s))

    P("\n--- 2. EXIT MIX THIS WEEK ---")
    tax = defaultdict(list)
    for p in wk:
        tax[(p["bot"], v2_exit(p, None))].append(p)
    P("%-14s %-20s %-5s %-9s %-9s %-7s" % ("bot", "exit", "n", "net $", "mean $/tr", "WR%"))
    for (b, e) in sorted(tax, key=lambda k: (-len(tax[k]), k)):
        s = stats(tax[(b, e)])
        P("%-14s %-20s %-5d %-9.2f %-9.3f %-7.1f" % (b, e, s["n"], s["net"], s["mean"], s["wr"]))

    P("\n--- 3. BY SYMBOL ---")
    P("%-10s %-5s %-9s %-9s %-7s | %s" % ("symbol", "n", "net $", "mean $/tr", "WR%", "bot split (n / net)"))
    for sym in sorted({p["symbol"] for p in wk}):
        sel = [p for p in wk if p["symbol"] == sym]
        s = stats(sel)
        parts = []
        for b in ("CAB", "ST", "GHOST_CACHE", "OTHER"):
            sub = [p for p in sel if p["bot"] == b]
            if sub:
                parts.append("%s %d/%+.2f" % (b, len(sub), sum(x["net"] for x in sub)))
        P("%-10s %-5d %-9.2f %-9.3f %-7.1f | %s" % (sym, s["n"], s["net"], s["mean"], s["wr"], ", ".join(parts)))

    P("\n--- 4. HOLD-TIME BUCKETS (this week) ---")
    P("%-12s %-5s %-9s %-9s %-7s" % ("hold", "n", "net $", "mean $/tr", "WR%"))
    buck = [("0-15m", 0, 0.25), ("15-60m", 0.25, 1), ("1-2h", 1, 2),
            ("2-6h", 2, 6), ("6h+", 6, 1e9)]
    for name, a, b in buck:
        sel = [p for p in wk if a <= p["hold_h"] < b]
        s = stats(sel)
        if s:
            P("%-12s %-5d %-9.2f %-9.3f %-7.1f" % (name, s["n"], s["net"], s["mean"], s["wr"]))
    s = stats(wk)
    P("%-12s median hold %.2f h | mean %.2f h" % ("", st.median([p["hold_h"] for p in wk]),
                                                  sum(p["hold_h"] for p in wk) / len(wk)))

    P("\n--- 5. ENTRY-HOUR / SESSION SHAPE ---")
    P("%-12s %-5s %-9s %-9s %-7s" % ("session", "n", "net $", "mean $/tr", "WR%"))
    def sess(h):
        if 0 <= h < 7: return "ASIAN"
        if 7 <= h < 12: return "LONDON"
        if 12 <= h < 16: return "OVERLAP"
        if 16 <= h < 21: return "NY"
        return "LATE"
    bys = defaultdict(list)
    for p in wk:
        bys[sess(p["open_utc"].hour)].append(p)
    for k in ("ASIAN", "LONDON", "OVERLAP", "NY", "LATE"):
        if bys[k]:
            s = stats(bys[k])
            P("%-12s %-5d %-9.2f %-9.3f %-7.1f" % (k, s["n"], s["net"], s["mean"], s["wr"]))

    P("\n--- 6. DIRECTION ---")
    for side in ("BUY", "SELL"):
        s = stats([p for p in wk if p["side"] == side])
        if s:
            P("  %-5s n=%-4d net=%+.2f mean=%+.3f WR=%.1f%%" % (side, s["n"], s["net"], s["mean"], s["wr"]))

    P("\n--- 7. RUNNER-SIDE LEDGER (v2_exit_ledger.csv) CROSS-CHECK ---")
    led = list(csv.DictReader(open(os.path.join(ROOT, "v2_exit_ledger.csv"), encoding="utf-8", errors="replace")))
    lw = [r for r in led if "2026-10-19" <= r["CloseTime"][:10] <= "2026-10-23"]
    P("ledger rows in week: %d  (report closes in week: %d)" % (len(lw), len(wk)))
    P("by bot: %s" % dict(Counter(r["BotSystem"] for r in lw)))
    P("by exit: %s" % dict(Counter(r["ExitReason"] for r in lw)))
    if lw:
        R = sum(float(r["Realized_R"]) for r in lw)
        U = sum(float(r["Realized_USD"]) for r in lw)
        P("sum Realized_R = %+.2fR   sum Realized_USD = %+.2f$   -> R is NOT additive (risk spans per trade)"
          % (R, U))
        risk = [float(r["EntryRiskMoney"]) for r in lw if r["EntryRiskMoney"]]
        P("per-trade risk $: min %.2f | median %.2f | max %.2f" % (min(risk), st.median(risk), max(risk)))
        by = defaultdict(list)
        for r in lw:
            by[r["BotSystem"]].append(float(r["Realized_USD"]))
        for b, v in by.items():
            P("  %-18s n=%-4d sum=%+9.2f mean=%+7.3f" % (b, len(v), sum(v), sum(v) / len(v)))
    missing = [p for p in wk if p["bot"] in ("CAB", "ST")
               and p["ticket"] not in {r["Ticket"] for r in lw}]
    P("report closes with NO exit-ledger row: %d of %d" % (len(missing), len(wk)))
    if missing:
        P("  by bot: %s" % dict(Counter(p["bot"] for p in missing)))

    P("\n--- 8. ENTRY LEDGER (v2_trade_ledger.jsonl) ---")
    ents = []
    for ln in open(os.path.join(ROOT, "v2_trade_ledger.jsonl"), encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if ln:
            try:
                ents.append(json.loads(ln))
            except Exception:
                pass
    P("entries all-time: %d" % len(ents))
    ew = [e for e in ents if W0.timestamp() <= e.get("timestamp", 0) < W1.timestamp()]
    P("entries this week: %d  by system: %s" % (len(ew), dict(Counter(e.get("bot_system") for e in ew))))
    P("setup types this week: %s" % dict(Counter(e.get("setup_type") for e in ew)))
    P("regimes this week: %s" % dict(Counter(e.get("regime_at_entry") for e in ew)))
    if ew:
        P("conviction: median %.1f | layer_depth: %s"
          % (st.median([e.get("entry_conviction") or 0 for e in ew]),
             dict(Counter(e.get("layer_depth") for e in ew))))

    P("\n--- 9. RISK GUARD CENSUS (this week) ---")
    g = list(csv.DictReader(open(os.path.join(ROOT, "logs", "v2_risk_guard.csv"), encoding="utf-8", errors="replace")))
    gw = [x for x in g if "2026-10-19" <= x["timestamp_utc"][:10] <= "2026-10-23"]
    P("rows %d | span in week %s .. %s" % (len(gw), gw[0]["timestamp_utc"] if gw else "-", gw[-1]["timestamp_utc"] if gw else "-"))
    P("mode: %s | decision: %s | VETO rows: %d (log mode must block nothing)"
      % (dict(Counter(x["mode"] for x in gw)), dict(Counter(x["decision"] for x in gw)),
         sum(1 for x in gw if x["decision"] == "VETO")))
    P("WOULD_VETO by bot:")
    for b, n in Counter(x["bot"] for x in gw if x["decision"] == "WOULD_VETO").most_common():
        tot = sum(1 for x in gw if x["bot"] == b)
        P("  %-18s %d/%d  (%.0f%%)" % (b, n, tot, 100.0 * n / tot))
    P("cost_pct_of_stop median by bot (column is ALREADY in percent units):")
    for b in sorted({x["bot"] for x in gw}):
        v = [float(x["cost_pct_of_stop"]) for x in gw if x["bot"] == b and x["cost_pct_of_stop"]]
        if v:
            P("  %-18s %.2f%%  (n=%d, max %.1f%%)" % (b, st.median(v), len(v), max(v)))

    P("\n--- 10. INVERTED-GHOST SHADOW (this week + all-time) ---")
    sh = list(csv.DictReader(open(os.path.join(ROOT, "logs", "v2_shadow_inverted_ghost.csv"),
                                  encoding="utf-8", errors="replace")))
    for tag, rows in (("this week", [x for x in sh if "2026-10-19" <= x["signal_ts_utc"][:10] <= "2026-10-23"]),
                      ("all-time", sh)):
        P("%s: %d rows = %d signals x 2 variants" % (tag, len(rows), len(rows) // 2))
        for var in ("MIRROR_NATIVE", "MIRROR_WIDE"):
            s = [x for x in rows if x["variant"] == var and x["status"] == "RESOLVED"]
            if not s:
                continue
            wins = sum(1 for x in s if float(x["realized_R"] or 0) > 0)
            net = sum(float(x["implied_usd_net"] or 0) for x in s)
            n = len(s)
            p = wins / n
            se = (p * (1 - p) / n) ** 0.5
            P("  %-14s n=%-5d hit rate %.1f%%  95%% CI [%.1f%%, %.1f%%]  sum net $%+.2f  mean $%+.3f"
              % (var, n, 100 * p, 100 * (p - 1.96 * se), 100 * (p + 1.96 * se), net, net / n))
    P("geometry check (all-time NATIVE wins/losses):")
    nat = [x for x in sh if x["variant"] == "MIRROR_NATIVE" and x["status"] == "RESOLVED"]
    rw = Counter(round(float(x["realized_R"]), 5) for x in nat if float(x["realized_R"] or 0) > 0)
    rl = Counter(round(float(x["realized_R"]), 5) for x in nat if float(x["realized_R"] or 0) <= 0)
    P("  top win R values: %s" % rw.most_common(3))
    P("  top loss R values: %s" % rl.most_common(3))

    P("\n--- 11. SESSION LOG (runner events this week) ---")
    ev = Counter()
    errs = Counter()
    with open(os.path.join(ROOT, "v2_session_log.csv"), encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            if "2026-10-19" <= r["timestamp"][:10] <= "2026-10-23":
                ev[r["action"]] += 1
                if r["action"] in ("ERROR", "CRITICAL", "EXCEPTION"):
                    errs[r["action"]] += 1
    P("top actions: %s" % ev.most_common(14))
    P("error actions: %s (total 0 = clean)" % (dict(errs) if errs else "none"))

    P("\n--- 12. WEEK-OVER-WEEK TREND (ISO weeks) ---")
    P("%-8s %-5s %-10s %-10s %-7s | %s" % ("week", "n", "net $", "mean $/tr", "WR%", "bot split (n/net)"))
    wkmap = defaultdict(list)
    for p in pos:
        if p["close_utc"] >= dt.datetime(2026, 9, 14):
            wkmap[p["close_utc"].isocalendar()[1]].append(p)
    for w in sorted(wkmap):
        s = stats(wkmap[w])
        parts = []
        for b in ("CAB", "ST", "GHOST_CACHE", "GHOST_REV", "GHOST_SCL"):
            sub = [p for p in wkmap[w] if p["bot"] == b]
            if sub:
                parts.append("%s %d/%+.0f" % (b, len(sub), sum(x["net"] for x in sub)))
        P("W%-7d %-5d %-10.2f %-10.3f %-7.1f | %s" % (w, s["n"], s["net"], s["mean"], s["wr"], ", ".join(parts)))

    P("\n--- 13. POST-T0 BOOK (change set live 2026-09-28 01:19:40 UTC -> 2026-10-23) ---")
    T0 = dt.datetime(2026, 9, 28, 1, 19, 40)
    post = [p for p in pos if p["close_utc"] >= T0]
    s = stats(post)
    P(line("post-T0", s))
    for b in ("CAB", "ST", "GHOST_CACHE", "GHOST_REV", "GHOST_SCL"):
        s2 = stats([p for p in post if p["bot"] == b])
        if s2:
            P(line("  " + b, s2))
    pre = [p for p in pos if dt.datetime(2026, 9, 21, 1, 19, 40) <= p["close_utc"] < T0]
    s3 = stats(pre)
    if s3:
        P(line("7d pre-T0", s3))

    P("\n--- 14. CAB CLOSE-TIMING (this week) ---")
    cab = [p for p in wk if p["bot"] == "CAB"]
    P("close hour histogram (UTC): %s" % dict(sorted(Counter(p["close_utc"].hour for p in cab).items())))
    P("CAB hold hours: median %.2f | mean %.2f" % (st.median([p["hold_h"] for p in cab]),
                                                   sum(p["hold_h"] for p in cab) / len(cab)))
    P("CAB by symbol: %s" % {k: (len(v), round(sum(x["net"] for x in v), 2)) for k, v in
                             ((sym, [p for p in cab if p["symbol"] == sym]) for sym in {p["symbol"] for p in cab})})

    out = os.path.join(HERE, "raw", "v2_week_analysis.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
