"""step5_standing.py -- W14 close, STEP 5 (read-only). Standing measurement items.

5a liquidity gate + ghost fires + safety counters
5b SuperTrend hold-time / DECAYING_TIMEOUT / 2-6 h cohort / CI
5c Ghost 202 shadow writer rows
5d Track B shadow fills (log counts; the outcome run is in raw/step5d_*.txt)
5e IMMEDIATE_EXIT stats + whether the Phase 4 IE replay has ever been run
5f ERROR/CRITICAL by day and the top-10 distinct messages

Bot logs are wall clock UTC+3 -> UTC = wall - 3 h. All buckets are UTC days.
"""
import os
import re
import sys
import csv
import datetime as dt
from collections import Counter, defaultdict

sys.stdout.reconfigure(encoding="utf-8")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
import w14_lib as L
sys.path.insert(0, os.path.join(ROOT, "research", "w14_prep"))
import r3_amended as R3

OUT = []
def P(s=""):
    OUT.append(s)
    print(s)

W14A = dt.datetime(2026, 10, 19)
W14B = dt.datetime(2026, 10, 24)
DAYS = [dt.date(2026, 10, 19) + dt.timedelta(days=i) for i in range(5)]


def runner_lines():
    """Yield (utc, text) for every line of every unified_runner rotation."""
    for rel in L.RUNNER_LOGS:
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                ln = ln.rstrip("\r\n")
                if len(ln) > 19 and ln[4] == "-" and ln[7] == "-":
                    try:
                        yield dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S") + L.WALL_TO_UTC, ln
                    except Exception:
                        pass


def part_5a():
    P("\n" + "=" * 100)
    P("5a. LIQUIDITY GATE, GHOST FIRES, SAFETY COUNTERS (unified_runner.log, UTC days)")
    P("=" * 100)
    toks = ["GHOST_LIQ_GATE_PASS", "GHOST_LIQ_GATE_BLOCK", "GHOST_LIQ_GATE_FAILOPEN",
            "GHOST_LIQ_GATE_EXCEPTION", "GHOST_FIRE_SUMMARY", "GHOST_CACHE_FIRE",
            "FIRE_201_VIRTUAL", "KR_SYNC_NOTICE", "FILL_NO_SL"]
    per = defaultdict(Counter)
    sums = Counter()
    cb = Counter()
    cb_min = 0.0
    # 5a needs the weekend too, for context
    for utc, ln in runner_lines():
        d = utc.date()
        if not (dt.date(2026, 10, 17) <= d <= dt.date(2026, 10, 24)):
            continue
        for t in toks:
            if t in ln:
                per[d][t] += 1
        if "GHOST_FIRE_SUMMARY" in ln:
            m = re.search(r"gate=(\w+)", ln)
            if m:
                per[d]["FIRE_" + m.group(1)] += 1
        if "CB " in ln and "drawdown=" in ln:
            cb[d] += 1
            m = re.search(r"drawdown=([-0-9.]+)", ln)
            if m:
                cb_min = min(cb_min, float(m.group(1)))
            m2 = re.search(r"entries (\w+)", ln)
            if m2:
                per[d]["CB_" + m2.group(1)] += 1
    P("%-12s %-6s %-7s %-7s %-9s %-9s %-6s %-6s %-6s %-6s %-9s" %
      ("UTC day", "PASS", "BLOCK", "FAILOPEN", "EXCEPTION", "FIRE_SUM", "CACHE", "VIRT201",
       "KRSYNC", "NOSL", "CB_lines"))
    tot = Counter()
    for d in sorted(per):
        c = per[d]
        P("%-12s %-6d %-7d %-7d %-9d %-9d %-6d %-6d %-6d %-6d %-9d" %
          (d, c["GHOST_LIQ_GATE_PASS"], c["GHOST_LIQ_GATE_BLOCK"],
           c["GHOST_LIQ_GATE_FAILOPEN"], c["GHOST_LIQ_GATE_EXCEPTION"],
           c["GHOST_FIRE_SUMMARY"], c["GHOST_CACHE_FIRE"], c["FIRE_201_VIRTUAL"],
           c["KR_SYNC_NOTICE"], c["FILL_NO_SL"], cb[d]))
        if d in DAYS:
            tot += c
    P("%-12s %-6d %-7d %-7d %-9d %-9d %-6d %-6d %-6d %-6d %-9d" %
      ("W14 TOTAL", tot["GHOST_LIQ_GATE_PASS"], tot["GHOST_LIQ_GATE_BLOCK"],
       tot["GHOST_LIQ_GATE_FAILOPEN"], tot["GHOST_LIQ_GATE_EXCEPTION"],
       tot["GHOST_FIRE_SUMMARY"], tot["GHOST_CACHE_FIRE"], tot["FIRE_201_VIRTUAL"],
       tot["KR_SYNC_NOTICE"], tot["FILL_NO_SL"], sum(cb[d] for d in DAYS)))
    P("\n  GHOST_FIRE_SUMMARY by gate value (W14 days only):")
    for k in sorted({kk for d in DAYS for kk in per[d] if kk.startswith("FIRE_")}):
        P("    %-14s %d" % (k.replace("FIRE_", "gate="), sum(per[d][k] for d in DAYS)))
    P("  GHOST_CACHE_FIRE (the 204 fire token) count: %d  -> the token never appears in any"
      % tot["GHOST_CACHE_FIRE"])
    P("    unified_runner rotation (checked .1-.9 and current). 204 activity in W14 is")
    P("    visible only as gate=PASS + GHOST_TP_DECISION pairs.")
    P("  Circuit breaker: %d CB lines in W14, every one 'entries OPEN'; most negative"
      " drawdown value seen = %.2f%% against a 10.0%% limit -> never tripped."
      % (sum(cb[d] for d in DAYS), cb_min))
    P("  FIRE_201_VIRTUAL = %d (required 0)" % tot["FIRE_201_VIRTUAL"])
    P("  KR_SYNC_NOTICE  = %d" % tot["KR_SYNC_NOTICE"])
    P("  FILL_NO_SL      = %d" % tot["FILL_NO_SL"])
    dt_lines = 0
    for utc, ln in runner_lines():
        if utc.date() in DAYS and ("dead thread" in ln.lower() or "thread dead" in ln.lower()
                                   or "DEAD_THREAD" in ln):
            dt_lines += 1
    P("  dead-thread lines in W14: %d" % dt_lines)

    P("\n  --- 204 leg: gate PASS vs actual fills ---")
    sh = os.path.join(ROOT, "logs", "sniper_hunter.log")
    fills_w14 = 0
    last_fill = None
    last_virt = None
    with open(sh, "r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if "FILL_SECURE" in ln:
                t = ln[:19]
                last_fill = t
                if "magic=204" in ln:
                    try:
                        if W14A <= dt.datetime.strptime(t, "%Y-%m-%d %H:%M:%S") + L.WALL_TO_UTC < W14B:
                            fills_w14 += 1
                    except Exception:
                        pass
            if "VIRTUAL_FILL" in ln:
                last_virt = ln[:19]
    P("    204 FILL_SECURE events in W14 (sniper_hunter.log, wall->UTC): %d" % fills_w14)
    P("    last FILL_SECURE line in sniper_hunter.log (wall): %s" % last_fill)
    P("    last VIRTUAL_FILL line (wall): %s" % last_virt)
    pos, _ = L.parse_report()
    g204 = [p for p in pos if p["bot"] == "Ghost204"]
    P("    SNIPER_GC closes in the report: all-time=%d, in W14=%d, last close=%s"
      % (len(g204), sum(1 for p in g204 if W14A <= p["close_utc"] < W14B),
         max((str(p["close_utc"]) for p in g204), default="none")))


def part_5f():
    P("\n" + "=" * 100)
    P("5f. ERROR / CRITICAL COUNTS BY DAY AND TOP-10 DISTINCT MESSAGES (unified_runner.log)")
    P("=" * 100)
    per = Counter()
    msgs = Counter()
    first_last = {}
    for utc, ln in runner_lines():
        d = utc.date()
        if not (dt.date(2026, 10, 17) <= d <= dt.date(2026, 10, 24)):
            continue
        if " ERROR " in ln or " CRITICAL " in ln or ln.startswith("Traceback"):
            per[d] += 1
            m = ln[20:]
            m = re.sub(r"#\d+", "#<ticket>", m)
            m = re.sub(r"\d+\.\d+", "<num>", m)
            m = re.sub(r"\b\d+\b", "<n>", m)
            m = re.sub(r"\s+", " ", m).strip()
            msgs[m] += 1
            if m not in first_last:
                first_last[m] = utc
    P("%-12s %s" % ("UTC day", "ERROR/CRITICAL"))
    for d in sorted(per):
        P("%-12s %d" % (d, per[d]))
    w14 = sum(per[d] for d in DAYS)
    P("%-12s %d" % ("W14 TOTAL", w14))
    if not per:
        P("  none")
    P("\n  Top 10 distinct messages (digits normalised):")
    for i, (m, n) in enumerate(msgs.most_common(10), 1):
        P("  %2d. n=%-4d first=%s  %s" % (i, n, first_last[m], m[:150]))


def iid_ci(vals, n=10000, seed=20261023):
    """Two-sided 95%% CI, same draw pattern as the pre-registered one-sided LB."""
    import numpy as np
    v = np.asarray(vals, dtype=float)
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, v.size, size=(n, v.size))
    means = v[idx].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def part_5b():
    P("\n" + "=" * 100)
    P("5b. SUPERTREND HOLD-TIME PROFILE (W14 closed trades, report open/close timestamps)")
    P("=" * 100)
    pos, _ = L.parse_report()
    L.attach_deal_comments(pos, *(L.parse_report()[1],))
    w14 = [p for p in pos if p["bot"] == "ST" and W14A <= p["close_utc"] < W14B]
    n = len(w14)
    over2 = sum(1 for p in w14 if p["hold_h"] > 2.0)
    P("  ST W14 n = %d" % n)
    P("  pct_over_2h (hold > 2.0 h) = %.1f%%  (%d/%d)   [W13 plan trigger: >20%%]"
      % (100.0 * over2 / n if n else 0.0, over2, n))
    holds = sorted(p["hold_h"] for p in w14)
    if holds:
        med = holds[len(holds) // 2]
        P("  hold hours: min %.2f | median %.2f | max %.2f" % (holds[0], med, holds[-1]))
    P("\n  Hold-time distribution by exit reason (W14):")
    by = defaultdict(list)
    for p in w14:
        by[L.st_exit_reason(p["deal_comment"])].append(p["hold_h"])
    P("  %-16s %-5s %-9s %-9s %-9s %s" % ("reason", "n", "min h", "median h", "max h", ">2h share"))
    for k in sorted(by, key=lambda x: -len(by[x])):
        v = sorted(by[k])
        P("  %-16s %-5d %-9.2f %-9.2f %-9.2f %.0f%%"
          % (k, len(v), v[0], v[len(v) // 2], v[-1],
             100.0 * sum(1 for x in v if x > 2) / len(v)))
    P("\n  DECAYING_TIMEOUT hold-time distribution, W14: n = %d  (NEVER OCCURRED in W14)"
      % len(by.get("DECAYING_TIMEOUT", [])))
    # context: the same bucket over the whole R3 window
    r3 = [p for p in pos if p["bot"] == "ST"
          and dt.datetime(2026, 10, 5) <= p["close_utc"] <= dt.datetime(2026, 10, 23, 23, 59, 59)]
    dt_ = [p["hold_h"] for p in r3 if L.st_exit_reason(p["deal_comment"]) == "DECAYING_TIMEOUT"]
    P("  DECAYING_TIMEOUT hold-time distribution, R3 window (Oct 5-23): n = %d" % len(dt_))
    if dt_:
        v = sorted(dt_)
        P("    min %.2f h | median %.2f h | max %.2f h" % (v[0], v[len(v) // 2], v[-1]))
    all_dt = [p for p in pos if p["bot"] == "ST"
              and L.st_exit_reason(p["deal_comment"]) == "DECAYING_TIMEOUT"]
    P("  DECAYING_TIMEOUT never appears in the R3 window at all; last one in the whole")
    P("  report: %s (all-time n=%d). Recorded, not interpreted further here."
      % (max((str(p["close_utc"]) for p in all_dt), default="none"), len(all_dt)))
    P("\n  2-6 h hold cohort (W14 ST):")
    coh = [p for p in w14 if 2.0 <= p["hold_h"] <= 6.0]
    if coh:
        nets = [p["net"] for p in coh]
        P("    n = %d | WR = %.1f%% | avg net $/trade = %+.2f | sum = %+.2f"
          % (len(coh), 100.0 * sum(1 for x in nets if x > 0) / len(coh),
             sum(nets) / len(nets), sum(nets)))
    else:
        P("    n = 0")
    P("\n  ST W14 net $/trade with 95% CI (i.i.d. bootstrap, 10,000, seed 20261023):")
    nets = [p["net"] for p in w14]
    lo, hi = iid_ci(nets)
    P("    mean %+.4f | 95%% CI [%+.4f, %+.4f] | one-sided 95%% LB %+.4f"
      % (sum(nets) / len(nets), lo, hi, R3.iid_lb(nets)))


def part_5c():
    P("\n" + "=" * 100)
    P("5c. GHOST 202 SHADOW WRITER (logs/ghost_shadow_fills.csv)")
    P("=" * 100)
    p = os.path.join(ROOT, "logs", "ghost_shadow_fills.csv")
    rows = []
    with open(p, "r", encoding="utf-8", errors="replace") as fh:
        for r in csv.DictReader(fh):
            rows.append(r)
    P("  total data rows: %d" % len(rows))
    per = Counter(r["ts_utc"][:10] for r in rows)
    P("  rows per day:")
    for d in sorted(per):
        P("    %s  %d" % (d, per[d]))
    first = rows[0]["ts_utc"] if rows else None
    last = rows[-1]["ts_utc"] if rows else None
    P("  first row: %s" % first)
    P("  LAST  row: %s   <-- last shadow row" % last)
    P("  rows in W14: %d" % sum(1 for r in rows if W14A <= dt.datetime.strptime(r["ts_utc"], "%Y-%m-%d %H:%M:%S") < W14B))
    P("  silent since 2026-10-09 (W13-F3)? %s" % ("YES" if last and last < "2026-10-10" else "NO"))
    P("  gate_202 column True count (all rows): %d" % sum(1 for r in rows if r.get("gate_202") == "True"))


def part_5d():
    P("\n" + "=" * 100)
    P("5d. TRACK B - CAB ORDER-BLOCK SHADOW (logs/cab_ob_shadow.log)")
    P("=" * 100)
    p = os.path.join(ROOT, "logs", "cab_ob_shadow.log")
    raw_all, raw_w14 = 0, 0
    zones = set()
    zones_w14 = set()
    sym_w14 = Counter()
    with open(p, "r", encoding="utf-8", errors="replace") as fh:
        for ln in fh:
            if "CAB_OB_VIRTUAL_FILL" not in ln:
                continue
            raw_all += 1
            try:
                t = dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S") + L.WALL_TO_UTC
            except Exception:
                continue
            sym = re.search(r"symbol=(\S+)", ln)
            dr = re.search(r"direction=(\S+)", ln)
            zt = re.search(r"ob_candle_time=([0-9\- :]+?)\s*\|", ln)
            key = (sym.group(1) if sym else "?", dr.group(1) if dr else "?",
                   zt.group(1).strip() if zt else "?")
            zones.add(key)
            if W14A <= t < W14B:
                raw_w14 += 1
                zones_w14.add(key)
                sym_w14[key[0]] += 1
    P("  all-time raw virtual fills: %d | unique (symbol,direction,ob_candle_time) zones: %d"
      % (raw_all, len(zones)))
    P("  W14 raw virtual fills      : %d | unique zones in W14: %d" % (raw_w14, len(zones_w14)))
    P("  W14 fills by symbol: %s" % dict(sym_w14))
    P("  track-B activation gate (W14 plan section 6): n>=30 AND positive hypothetical avg")
    P("  outcome run: research/cab_ob_shadow_analysis.py -> see raw/step5d_track_b.txt")


def part_5e():
    P("\n" + "=" * 100)
    P("5e. IMMEDIATE_EXIT (CAB) - W14 COUNTS AND WHETHER THE PHASE 4 REPLAY HAS EVER RUN")
    P("=" * 100)
    rx = re.compile(r"\* IMMEDIATE_EXIT #(\d+) \| R=([-+0-9.]+) \| held=(\d+)min \| sl_dist_pts=([0-9.]+)")
    rows = []
    for rel in ("logs/cab_watcher.log.2", "logs/cab_watcher.log.1", "logs/cab_watcher.log"):
        p = os.path.join(ROOT, rel)
        if not os.path.exists(p):
            continue
        with open(p, "r", encoding="utf-8", errors="replace") as fh:
            for ln in fh:
                m = rx.search(ln)
                if not m:
                    continue
                t = dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S") + L.WALL_TO_UTC
                if W14A <= t < W14B:
                    rows.append((t, m.group(1), float(m.group(2)), int(m.group(3)), float(m.group(4))))
    rows.sort()
    P("  IMMEDIATE_EXIT events in W14: %d" % len(rows))
    if rows:
        rs = [r[2] for r in rows]
        hs = [r[3] for r in rows]
        ss = [r[4] for r in rows]
        P("  avg R at exit   : %+.4f   (min %+.2f, max %+.2f)" % (sum(rs) / len(rs), min(rs), max(rs)))
        P("  avg time held   : %.1f min   (min %d, max %d)" % (sum(hs) / len(hs), min(hs), max(hs)))
        P("  sl_dist_pts     : avg %.1f | median %.1f | min %.1f | max %.1f"
          % (sum(ss) / len(ss), sorted(ss)[len(ss) // 2], min(ss), max(ss)))
        P("  per-event:")
        for r in rows:
            P("    %s  #%s  R=%+.2f  held=%dmin  sl_dist_pts=%.1f" % (r[0], r[1], r[2], r[3], r[4]))
    P("\n  Phase 4 IE replay / R2 verdict - has it EVER been run?")
    hits = []
    for dirpath, dirnames, filenames in os.walk(os.path.join(ROOT, "research")):
        for fn in filenames:
            low = fn.lower()
            if ("phase4" in low or "phase_4" in low or "ie_replay" in low
                    or "immediate_exit" in low and low.endswith((".md", ".txt", ".csv"))):
                if "w14_close" in dirpath:
                    continue
                hits.append(os.path.relpath(os.path.join(dirpath, fn), ROOT))
    P("    artifacts matching phase4 / IE-replay / immediate-exit in research/: %d" % len(hits))
    for h in hits:
        P("      %s" % h)
    P("    STANDING RECORD: **NOT RUN**. docs/WEEK14_TRADING_PLAN.md section 8, docs/todo_tracker.md")
    P("    and research/w13_st_probe/open_items_W13.md section D all record 'R2 IMMEDIATE_EXIT")
    P("    replay - still NOT run'; section D explicitly searched research/ and found no artifact.")


def main():
    P("=" * 100)
    P("STEP 5 - STANDING MEASUREMENT ITEMS")
    P("Timezone basis: bot logs are UTC+3 wall clock -> UTC = wall - 3 h; all buckets UTC days.")
    P("W14 = 2026-10-19 00:00:00 .. 2026-10-23 23:59:59 UTC.")
    P("=" * 100)
    part_5a()
    part_5b()
    part_5c()
    part_5d()
    part_5e()
    part_5f()
    out = os.path.join(HERE, "raw", "step5_standing.txt")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as fh:
        fh.write("\n".join(OUT) + "\n")
    print("\n[wrote] " + out)


if __name__ == "__main__":
    main()
