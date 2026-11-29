"""probe_decay_v2.py -- does the V2 DECAYING_TIMEOUT exit add value vs holding?

Read-only. No MT5 import: the forward price path is rebuilt from the V1 SuperTrend
per-symbol logs (`logs/supertrend_<SYM>.log`, `CYCLE | price=...` every ~30 s),
which are broker prices for the same symbols and the same week and which are
complete because the V1 runner was alive 100% of Oct 19-23 UTC.

For every V2 SuperTrend close in 2026-10-19..23 that carries a
`DECAYING_TIMEOUT` out-deal comment, this computes:

  realized R      = (exit - entry)/risk * dir            (risk = |entry - initial_sl|)
  hold K minutes  = (price at +K - entry)/risk * dir
  hold-to-stop    = first touch of the original SL within the horizon, else MTM

and reports both the delta (hold - realized) and the share of decay exits whose
stop would have been hit inside the horizon. A positive delta means the decay
exit left money on the table; a negative delta means it avoided losses.
"""
import os
import re
import sys
import csv
import json
import datetime as dt
import statistics as st
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "research", "w14_close"))
import w14_lib as L

# Default window = W14. Override for the weekly routine:
#   python research/v2_w14/probe_decay.py --from 2026-10-26 --to 2026-10-31
_ap = None
W0 = dt.datetime(2026, 10, 19)
W1 = dt.datetime(2026, 10, 24)
if __name__ == "__main__":
    import argparse
    _p = argparse.ArgumentParser(description="decay-exit counterfactual (read-only)")
    _p.add_argument("--from", dest="w0", default=None, help="window start, true UTC YYYY-MM-DD")
    _p.add_argument("--to", dest="w1", default=None, help="window end, exclusive, true UTC YYYY-MM-DD")
    _a, _ = _p.parse_known_args()
    if _a.w0:
        W0 = dt.datetime.strptime(_a.w0, "%Y-%m-%d")
    if _a.w1:
        W1 = dt.datetime.strptime(_a.w1, "%Y-%m-%d")
HORIZONS = (30, 60, 120, 240)      # minutes
CYCLE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d),\d+ .*CYCLE \| price=([0-9.]+)")

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)


WALL_OFFSET_H = 3   # bot logs are wall clock UTC+3; report HTML is true UTC


def load_prices(sym, raw=False):
    """[(true_utc, price)]. raw=True keeps the unconverted wall clock (for the
    offset check below)."""
    p = os.path.join(ROOT, "logs", "supertrend_%s.log" % sym)
    if not os.path.exists(p):
        return []
    shift = dt.timedelta(0) if raw else dt.timedelta(hours=WALL_OFFSET_H)
    out = []
    with open(p, "r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            m = CYCLE.match(ln)
            if not m:
                continue
            t = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M:%S")
            if t < W0 - dt.timedelta(hours=4) or t > W1 + dt.timedelta(hours=8):
                continue
            out.append((t - shift, float(m.group(2))))
    out.sort()
    return out


def verify_offset(pos):
    """Prove the -3 h conversion two independent ways.

    (1) absolute: the V2 bot's own exit ledger records CloseTime in wall clock
        for the same tickets as the report. The offset is the difference.
    (2) sweep:   price at the log timestamp (shifted by candidate offsets) vs the
        report close price; the offset that minimises error is the true one.
    """
    print("0. CLOCK CHECK - bot logs are wall clock; report is true UTC")
    offs = []
    try:
        led = list(csv.DictReader(open(os.path.join(ROOT, "v2_exit_ledger.csv"),
                                       encoding="utf-8", errors="replace")))
        by = {p["ticket"]: p for p in pos}
        for r in led:
            p = by.get(r["Ticket"])
            if not p:
                continue
            try:
                ct = dt.datetime.strptime(r["CloseTime"], "%Y-%m-%d %H:%M:%S")
            except Exception:
                continue
            offs.append((ct - p["close_utc"]).total_seconds() / 3600.0)
    except Exception as exc:
        print("   (ledger check unavailable: %s)" % exc)
    if offs:
        print("   (a) exit ledger CloseTime - report close_utc, n=%d: median %+.3f h | min %+.3f | max %+.3f"
              % (len(offs), st.median(offs), min(offs), max(offs)))

    cand = [p for p in pos if W0 <= p["close_utc"] < W1
            and (p["deal_comment"] or "").startswith("DECAYING_TIMEOUT")]
    ser_cache = {}
    errs = {}
    for off in (0.0, 1.0, 2.0, 3.0, 4.0):
        tot, cnt = 0.0, 0
        for p in cand:
            sym = p["symbol"]
            if sym not in ser_cache:
                ser_cache[sym] = load_prices(sym, raw=True)
            ser = ser_cache[sym]
            if not ser:
                continue
            px = price_at(ser, p["close_utc"] + dt.timedelta(hours=off))
            if px is None:
                continue
            tot += abs(px - p["close_px"]) / max(abs(p["close_px"]), 1e-9)
            cnt += 1
        errs[off] = (tot / cnt, cnt) if cnt else (float("inf"), 0)
    print("   (b) offset sweep, mean |log price - report close| / price, n=%d closes:" % len(cand))
    for off in sorted(errs):
        e, c = errs[off]
        print("       %+d h -> %.6f  %s" % (off, e, "<-- best" if e == min(x[0] for x in errs.values()) else ""))
    best = min(errs, key=lambda k: errs[k][0])
    print("   => best offset %+.0f h  (matches the +%d h wall-clock convention: %s)"
          % (best, WALL_OFFSET_H, "YES" if best == WALL_OFFSET_H else "NO"))
    print()


def price_at(series, t):
    """Nearest price at or after t (log cadence is 30 s)."""
    lo, hi = 0, len(series) - 1
    while lo < hi:
        mid = (lo + hi) // 2
        if series[mid][0] < t:
            lo = mid + 1
        else:
            hi = mid
    if lo >= len(series):
        return None
    return series[lo][1]


def main():
    pos, deals = L.parse_report(os.path.join(ROOT, "v2", "ReportHistory-474228887.html"))
    L.attach_deal_comments(pos, deals)
    ent = {}
    for ln in open(os.path.join(ROOT, "v2_trade_ledger.jsonl"), encoding="utf-8", errors="replace"):
        ln = ln.strip()
        if not ln:
            continue
        try:
            e = json.loads(ln)
            ent[str(e.get("ticket"))] = e
        except Exception:
            pass
    led = {r["Ticket"]: r for r in
           csv.DictReader(open(os.path.join(ROOT, "v2_exit_ledger.csv"), encoding="utf-8", errors="replace"))}

    wk = [p for p in pos if W0 <= p["close_utc"] < W1 and (p["comment"] or "").strip() == "ST_V2"]
    dec = [p for p in wk if (p["deal_comment"] or "").startswith("DECAYING_TIMEOUT")]
    oth = [p for p in wk if not (p["deal_comment"] or "").startswith("DECAYING_TIMEOUT")]

    P("=" * 100)
    P("DECAYING_TIMEOUT PROBE - V2 SuperTrend, closes %s .. %s UTC"
      % (W0.date(), (W1 - dt.timedelta(days=1)).date()))
    P("Price path rebuilt from logs/supertrend_<SYM>.log CYCLE lines (V1 runner, alive 100% of the week).")
    P("No MT5 call. R basis = |entry - initial_sl| from v2_trade_ledger.jsonl.")
    P("=" * 100)
    P()
    verify_offset(pos)

    # ---------- 1. cohort shape
    nets = [p["net"] for p in dec]
    top = sorted(nets, reverse=True)[:3]
    P("\n1. COHORT SHAPE  (n=%d of %d ST closes)" % (len(dec), len(wk)))
    P("   net %+.2f | mean %+.3f | WR %.1f%% | ex-top-3 %+.2f"
      % (sum(nets), sum(nets) / len(nets), 100.0 * sum(1 for x in nets if x > 0) / len(nets),
         sum(nets) - sum(top)))
    P("   side: %s | symbol: %s" % (dict(Counter(p["side"] for p in dec)),
                                    dict(Counter(p["symbol"] for p in dec))))
    holds = sorted(p["hold_h"] for p in dec)
    P("   hold h: min %.2f | median %.2f | max %.2f" % (holds[0], holds[len(holds) // 2], holds[-1]))
    P("   share of hold times inside 0.95-1.30 h: %.0f%%  (the 2-bar fingerprint of tolerance=1 on M30)"
      % (100.0 * sum(1 for h in holds if 0.95 <= h <= 1.30) / len(holds)))
    rs = [float(led[p["ticket"]]["Realized_R"]) for p in dec if p["ticket"] in led]
    if rs:
        P("   realized R: mean %+.3f | median %+.3f | min %+.2f | max %+.2f"
          % (st.mean(rs), st.median(rs), min(rs), max(rs)))
        P("   R>0 share %.0f%%" % (100.0 * sum(1 for x in rs if x > 0) / len(rs)))

    # ---------- 2. counterfactual
    cache = {}
    rows = []
    for p in dec:
        sym = p["symbol"]
        if sym not in cache:
            cache[sym] = load_prices(sym)
        series = cache[sym]
        e = ent.get(p["ticket"])
        if not series or not e:
            continue
        entry = float(e["fill_price"])
        sl = float(e["initial_sl"])
        d = 1.0 if p["side"] == "BUY" else -1.0
        risk = abs(entry - sl)
        if risk <= 0:
            continue
        r_real = (p["close_px"] - entry) / risk * d
        row = dict(ticket=p["ticket"], sym=sym, side=p["side"], t=p["close_utc"],
                   entry=entry, sl=sl, risk=risk, r_real=r_real, net=p["net"])
        # mark-to-market at each horizon
        for k in HORIZONS:
            px = price_at(series, p["close_utc"] + dt.timedelta(minutes=k))
            row["r_%d" % k] = None if px is None else (px - entry) / risk * d
        # hold to stop or end of the longest horizon
        stop_hit = None
        for t, px in series:
            if t <= p["close_utc"]:
                continue
            if t > p["close_utc"] + dt.timedelta(minutes=HORIZONS[-1]):
                break
            if (d > 0 and px <= sl) or (d < 0 and px >= sl):
                stop_hit = (t - p["close_utc"]).total_seconds() / 60.0
                break
        row["stop_min"] = stop_hit
        row["r_hold"] = -1.0 if stop_hit is not None else row["r_%d" % HORIZONS[-1]]
        rows.append(row)

    if len(rows) < len(dec):
        P("\n   [WARN] %d of %d decay exits could not be priced" % (len(dec) - len(rows), len(dec)))
    P("\n2. COUNTERFACTUAL: hold vs exit-at-decay  (n=%d priced)" % len(rows))
    P("   %-8s %-5s %-8s %-8s %-8s %-8s %-8s %-8s %s" %
      ("symbol", "n", "realized", "+30m", "+1h", "+2h", "+4h", "hold/stop", "stop hit <4h"))
    bysym = defaultdict(list)
    for r in rows:
        bysym[r["sym"]].append(r)
    for sym in sorted(bysym):
        v = [x for x in bysym[sym] if x["r_240"] is not None]
        if not v:
            continue
        P("   %-8s %-5d %+8.3f %+8.3f %+8.3f %+8.3f %+8.3f %+8.3f %d/%d" %
          (sym, len(v), st.mean([x["r_real"] for x in v]),
           st.mean([x["r_30"] for x in v]), st.mean([x["r_60"] for x in v]),
           st.mean([x["r_120"] for x in v]), st.mean([x["r_240"] for x in v]),
           st.mean([x["r_hold"] for x in v]),
           sum(1 for x in v if x["stop_min"] is not None), len(v)))
    v = [x for x in rows if x["r_240"] is not None]
    P("   %-8s %-5d %+8.3f %+8.3f %+8.3f %+8.3f %+8.3f %+8.3f %d/%d" %
      ("ALL", len(v), st.mean([x["r_real"] for x in v]),
       st.mean([x["r_30"] for x in v]), st.mean([x["r_60"] for x in v]),
       st.mean([x["r_120"] for x in v]), st.mean([x["r_240"] for x in v]),
       st.mean([x["r_hold"] for x in v]),
       sum(1 for x in v if x["stop_min"] is not None), len(v)))

    P("\n3. DELTA (hold - realized), same trades, mean R per trade")
    for lbl, key in (("+30m MTM", "r_30"), ("+1h MTM", "r_60"), ("+2h MTM", "r_120"),
                     ("+4h MTM", "r_240"), ("hold to SL / +4h", "r_hold")):
        d = [x[key] - x["r_real"] for x in v if x[key] is not None]
        wins = sum(1 for x in d if x > 0)
        P("   %-16s delta %+7.3f R  (hold better on %d/%d)  sd %.2f  t %+.2f"
          % (lbl, st.mean(d), wins, len(d), st.pstdev(d) if len(d) > 1 else 0,
             st.mean(d) / (st.pstdev(d) / len(d) ** 0.5) if len(d) > 1 and st.pstdev(d) > 0 else 0))

    P("\n4. THE TWO SUB-POPULATIONS (what the exit is actually buying)")
    hit = [x for x in v if x["stop_min"] is not None]
    nohit = [x for x in v if x["stop_min"] is None]
    P("   stop would have been hit inside 4 h : n=%d  realized %+.3f R  hold %+.3f R  delta %+.3f"
      % (len(hit), st.mean([x["r_real"] for x in hit]), st.mean([x["r_hold"] for x in hit]),
         st.mean([x["r_hold"] - x["r_real"] for x in hit])))
    if nohit:
        P("   stop not hit inside 4 h            : n=%d  realized %+.3f R  hold %+.3f R  delta %+.3f"
          % (len(nohit), st.mean([x["r_real"] for x in nohit]), st.mean([x["r_hold"] for x in nohit]),
             st.mean([x["r_hold"] - x["r_real"] for x in nohit])))
    P("   => the decay exit is %s"
      % ("PROTECTIVE (it avoids stops more than it costs upside)"
         if st.mean([x["r_hold"] - x["r_real"] for x in v]) < 0 else
         "PREMATURE (holding beat exiting)"))

    P("\n5. CONTROL: the rest of the ST book the same week (not decay-exited)")
    P("   n=%d  net %+.2f  mean %+.3f  WR %.1f%%"
      % (len(oth), sum(p["net"] for p in oth), sum(p["net"] for p in oth) / len(oth),
         100.0 * sum(1 for p in oth if p["net"] > 0) / len(oth)))
    P("   exits: %s" % dict(Counter((p["deal_comment"] or "").split("|")[0][:18] or "none" for p in oth)))

    P("\n6. PER-DAY DECAY COUNT (is this a stable behaviour or one day?)")
    for d in sorted({p["close_utc"].date() for p in dec}):
        v2 = [p for p in dec if p["close_utc"].date() == d]
        P("   %s  n=%-3d net %+7.2f" % (d, len(v2), sum(p["net"] for p in v2)))

    tag = "probe_decay_%s_%s.txt" % (W0.strftime("%Y%m%d"),
                                     (W1 - dt.timedelta(days=1)).strftime("%Y%m%d"))
    out = os.path.join(HERE, "raw", tag)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
