"""v2_anatomy.py -- V2 second-level anatomy: risk per trade, costs, cohorts.

READ-ONLY. Reads the fresh V2 report + exit ledger. No MT5, no orders.

Answers:
  1  risk ($) actually taken per trade, by symbol and bot (ledger EntryRiskMoney)
  2  R distribution by exit path for ST, and what the stop cohort costs
  3  metals concentration: is ST's loss a sizing problem or an edge problem
  4  CAB anatomy: exit path split, close-hour timing, variance drivers
  5  cost structure: commission + swap, all-time and per bot
  6  repeat-stop pattern: consecutive same-symbol stop-outs
"""
import csv
import os
import sys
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

CMAP = {"ST_V2": "ST", "CAB_INV_V2": "CAB", "CAB_REV_CLOSE_V2": "CAB",
        "G_REV_V2": "GHOST_REV", "G_CACHE_V2": "GHOST_CACHE", "G_SCL_V2": "GHOST_SCL"}
T0 = dt.datetime(2026, 9, 28, 1, 19, 40)


def fnum(x, d=0.0):
    try:
        return float(str(x).replace(" ", "").replace("\u00a0", ""))
    except Exception:
        return d


def main():
    pos, deals = L.parse_report(os.path.join(ROOT, "v2", "ReportHistory-474228887.html"))
    L.attach_deal_comments(pos, deals)
    for p in pos:
        p["bot"] = CMAP.get((p["comment"] or "").strip(), "OTHER")
    st_rows = [p for p in pos if p["bot"] == "ST"]
    cab = [p for p in pos if p["bot"] == "CAB"]
    post = [p for p in pos if p["close_utc"] >= T0]
    led = {r["Ticket"]: r for r in csv.DictReader(open(os.path.join(ROOT, "v2_exit_ledger.csv"),
                                                       encoding="utf-8", errors="replace"))}

    P("=" * 100)
    P("V2 ANATOMY -- risk, costs, cohorts")
    P("=" * 100)

    # ---- 1
    P("\n--- 1. RISK TAKEN PER TRADE (exit ledger: EntryRiskMoney) ---")
    P("%-10s %-5s %-10s %-10s %-10s %-10s" % ("symbol", "n", "risk med", "risk p90", "risk max", "net $"))
    risk_by_sym = defaultdict(list)
    net_by_sym = defaultdict(float)
    for t, r in led.items():
        if r["BotSystem"] != "SuperTrendBotV2":
            continue
        v = fnum(r["EntryRiskMoney"])
        if v > 0:
            risk_by_sym[r["Symbol"]].append(v)
            net_by_sym[r["Symbol"]] += fnum(r["Realized_USD"])
    for s in sorted(risk_by_sym, key=lambda s: -st.median(risk_by_sym[s])):
        v = sorted(risk_by_sym[s])
        P("%-10s %-5d %-10.2f %-10.2f %-10.2f %-10.2f"
          % (s, len(v), st.median(v), v[int(0.9 * (len(v) - 1))], v[-1], net_by_sym[s]))
    allrisk = [x for v in risk_by_sym.values() for x in v]
    if allrisk:
        P("all ST ledger rows: n=%d median risk $%.2f  p90 $%.2f  max $%.2f  sum $%.2f"
          % (len(allrisk), st.median(allrisk), sorted(allrisk)[int(0.9 * (len(allrisk) - 1))],
             max(allrisk), sum(allrisk)))

    # ---- 2
    P("\n--- 2. ST R DISTRIBUTION BY EXIT PATH (report deal comment; all-time) ---")
    def ex(p):
        c = (p.get("deal_comment") or "").strip()
        if c.startswith("[sl"):
            return "broker_SL"
        if c.startswith("[tp"):
            return "broker_TP"
        if c.startswith("DECAYING_TIMEOUT"):
            return "DECAY"
        if c.startswith("DEAD"):
            return "DEAD"
        if c == "":
            return "market"
        return c[:20]
    grp = defaultdict(list)
    for p in st_rows:
        grp[ex(p)].append(p)
    P("%-22s %-5s %-9s %-9s %-7s %-9s %-9s" % ("exit", "n", "net $", "mean $", "WR%", "avg R", "hold h"))
    for k in sorted(grp, key=lambda k: -len(grp[k])):
        rows = grp[k]
        v = [p["net"] for p in rows]
        P("%-22s %-5d %-9.2f %-9.3f %-7.1f %-9.3f %-9.2f"
          % (k, len(rows), sum(v), sum(v) / len(v),
             100 * sum(1 for x in v if x > 0) / len(v),
             st.mean([fnum(led[p["ticket"]]["Realized_R"]) for p in rows if p["ticket"] in led] or [0]),
             st.mean([p["hold_h"] for p in rows])))

    # ledger R by exit path post-T0
    P("\nST post-T0 R by ledger exit class:")
    post_st = [p for p in post if p["bot"] == "ST"]
    g2 = defaultdict(list)
    for p in post_st:
        r = led.get(p["ticket"])
        if r:
            g2[r["ExitClass"]].append((fnum(r["Realized_R"]), fnum(r["Realized_USD"])))
    for k in sorted(g2, key=lambda k: -len(g2[k])):
        v = g2[k]
        P("  %-12s n=%-4d meanR %+7.3f  mean$ %+8.3f  sum$ %+9.2f"
          % (k, len(v), st.mean([x[0] for x in v]), st.mean([x[1] for x in v]), sum(x[1] for x in v)))

    # ---- 3
    P("\n--- 3. METALS CONCENTRATION (ST, post-T0) ---")
    for s in ("XAUUSDm", "XAGUSDm", "BTCUSDm"):
        rows = [p for p in post_st if p["symbol"] == s]
        if not rows:
            continue
        v = [p["net"] for p in rows]
        risk = [fnum(led[p["ticket"]]["EntryRiskMoney"]) for p in rows if p["ticket"] in led]
        rd = [fnum(led[p["ticket"]]["Realized_R"]) for p in rows if p["ticket"] in led]
        P("  %-9s n=%-3d net=%+9.2f mean=%+7.2f | risk med $%.2f | meanR %+.2f | holds med %.2f h"
          % (s, len(rows), sum(v), sum(v) / len(v),
             st.median(risk) if risk else 0, st.mean(rd) if rd else 0,
             st.median([p["hold_h"] for p in rows])))
    metals = [p for p in post_st if p["symbol"] in ("XAUUSDm", "XAGUSDm")]
    other = [p for p in post_st if p["symbol"] not in ("XAUUSDm", "XAGUSDm")]
    P("  metals n=%d net=%+.2f | everything else n=%d net=%+.2f | metals share of ST loss %.0f%%"
      % (len(metals), sum(p["net"] for p in metals), len(other), sum(p["net"] for p in other),
         100.0 * sum(p["net"] for p in metals) / sum(p["net"] for p in post_st)))

    # ---- 4
    P("\n--- 4. CAB ANATOMY, post-T0 ---")
    post_cab = [p for p in post if p["bot"] == "CAB"]
    def cex(p):
        c = (p.get("deal_comment") or "").strip()
        if c.startswith("[sl"):
            return "broker_SL"
        if c.startswith("[tp"):
            return "broker_TP"
        if c.startswith("CAB_REV_CLOSE"):
            return "CAB_REVERSAL"
        if c == "" or c == "cab_managed":
            return "runner_market_close"
        return c[:20]
    g3 = defaultdict(list)
    for p in post_cab:
        g3[cex(p)].append(p)
    P("%-22s %-5s %-9s %-9s %-7s %-9s" % ("exit", "n", "net $", "mean $", "WR%", "med hold"))
    for k in sorted(g3, key=lambda k: -len(g3[k])):
        v = [p["net"] for p in g3[k]]
        P("%-22s %-5d %-9.2f %-9.3f %-7.1f %-9.2f"
          % (k, len(v), sum(v), sum(v) / len(v), 100 * sum(1 for x in v if x > 0) / len(v),
             st.median([p["hold_h"] for p in g3[k]])))
    P("  close-hour histogram: %s" % dict(sorted(Counter(p["close_utc"].hour for p in post_cab).items())))
    P("  top 5 winners: %s" % [(p["symbol"], round(p["net"], 2), round(p["hold_h"], 1)) for p in
                              sorted(post_cab, key=lambda p: -p["net"])[:5]])
    P("  top 5 losers : %s" % [(p["symbol"], round(p["net"], 2), round(p["hold_h"], 1)) for p in
                              sorted(post_cab, key=lambda p: p["net"])[:5]])
    nets = [p["net"] for p in post_cab]
    P("  mean %+.3f | sd %.2f | best %+.2f | worst %+.2f | sum of top 10 %+.2f (%.0f%% of net)"
      % (st.mean(nets), st.pstdev(nets), max(nets), min(nets), sum(sorted(nets)[-10:]),
         100.0 * sum(sorted(nets)[-10:]) / max(1e-9, sum(nets))))

    # ---- 5
    P("\n--- 5. COST STRUCTURE ---")
    P("%-14s %-5s %-12s %-12s %-12s" % ("bot", "n", "commission", "swap", "net"))
    for b in ("CAB", "ST", "GHOST_CACHE", "GHOST_REV", "GHOST_SCL"):
        rows = [p for p in pos if p["bot"] == b]
        if rows:
            P("%-14s %-5d %-12.2f %-12.2f %-12.2f"
              % (b, len(rows), sum(p["commission"] for p in rows), sum(p["swap"] for p in rows),
                 sum(p["net"] for p in rows)))
    P("all closed: commission %+.2f | swap %+.2f | profit %+.2f | net %+.2f"
      % (sum(p["commission"] for p in pos), sum(p["swap"] for p in pos),
         sum(p["profit"] for p in pos), sum(p["net"] for p in pos)))

    # ---- 6
    P("\n--- 6. REPEAT-STOP PATTERN (ST, post-T0) ---")
    seq = sorted(post_st, key=lambda p: p["close_utc"])
    stops = [p for p in seq if ex(p).startswith("[sl") or ex(p) == "broker_SL"]
    P("stop-outs: %d of %d (%.0f%%)" % (len(stops), len(seq), 100.0 * len(stops) / len(seq)))
    same_sym = Counter(p["symbol"] for p in stops)
    P("by symbol: %s" % dict(same_sym.most_common()))
    # clusters: stops within 6h of a previous stop on the same symbol
    bysym = defaultdict(list)
    for p in stops:
        bysym[p["symbol"]].append(p["close_utc"])
    clus = {}
    for s, ts in bysym.items():
        c = 0
        prev = None
        for t in ts:
            if prev and (t - prev) <= dt.timedelta(hours=6):
                c += 1
            prev = t
        clus[s] = (len(ts), c)
    P("(n stops, of which within 6h of the previous stop on that symbol): %s" % clus)
    # hour-of-entry for the stop cohort vs decay cohort
    P("stop cohort entry hour: %s" % dict(sorted(Counter(p['open_utc'].hour for p in stops).items())))
    P("decay cohort entry hour: %s"
      % dict(sorted(Counter(p['open_utc'].hour for p in seq if ex(p).startswith('DECAY')).items())))

    os.makedirs(os.path.join(HERE, "raw"), exist_ok=True)
    out = os.path.join(HERE, "raw", "v2_anatomy.txt")
    open(out, "w", encoding="utf-8").write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
