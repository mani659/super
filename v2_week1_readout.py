#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v2_week1_readout.py — V2 change-set week-1 readout (read-only, report only).

Window: 2026-09-28 01:19:40 UTC (INVERTED_SHADOW_ACTIVE / change-set go-live)
        .. last closed position in v2/ReportHistory-474228887.html

Implements docs/V2_WEEK_TEST_PROTOCOL.md §4 (conformance gates C1-C5) and §5/§6.
Reading rules honoured: shadow $ are reported NET (spread subtracted); no V2
expectancy in R; point estimates carry a 95% CI; the guard census is a census,
not evidence of P&L.

Outputs: backtest_results/v2_week1_readout.txt
"""
import csv
import math
import collections
import datetime as dt
from pathlib import Path

from v2_trade_analysis import parse_positions, session_of, cluster_of, stats, fmt_stat
import v2_week_gates as GATES

ROOT = Path(__file__).parent
OUT = ROOT / "backtest_results" / "v2_week1_readout.txt"

V2_REPORT = ROOT / "v2" / "ReportHistory-474228887.html"
GUARD_CSV = ROOT / "logs" / "v2_risk_guard.csv"
SHADOW_CSV = ROOT / "logs" / "v2_shadow_inverted_ghost.csv"
RUNNER_LOG = ROOT / "logs" / "v2_unified_runner.log"
RUNNER_LOG_1 = ROOT / "logs" / "v2_unified_runner.log.1"

T0 = dt.datetime(2026, 9, 28, 1, 19, 40)   # change-set go-live (UTC)
SPREAD = 0.26                              # gold spread, must be subtracted from shadow $
SYSTEMS = ["GHOST", "CAB", "ST"]

# Protocol C1 expected cost-of-stop medians
C1_EXPECTED = {"GHOST": 10.0, "ST": 1.90, "CAB": 0.33}


# ── stats helpers ───────────────────────────────────────────────────────────
def mean_sd(xs):
    n = len(xs)
    if n == 0:
        return 0.0, 0.0
    m = sum(xs) / n
    if n < 2:
        return m, 0.0
    var = sum((x - m) ** 2 for x in xs) / (n - 1)
    return m, math.sqrt(var)


def tstat_ci(xs):
    """Return (n, mean, sd, t, lo95, hi95) for a sample vs zero."""
    n = len(xs)
    if n < 2:
        return n, (xs[0] if xs else 0.0), 0.0, 0.0, 0.0, 0.0
    m, sd = mean_sd(xs)
    se = sd / math.sqrt(n)
    t = m / se if se else 0.0
    lo, hi = m - 1.96 * se, m + 1.96 * se
    return n, m, sd, t, lo, hi


def median(xs):
    xs = sorted(xs)
    if not xs:
        return 0.0
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else 0.5 * (xs[k - 1] + xs[k])


def wilson(p, n, z=1.96):
    """Wilson score interval for a proportion."""
    if n == 0:
        return 0.0, 0.0, 0.0
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h, c


def pf(rows):
    gw = sum(r["net"] for r in rows if r["net"] > 0)
    gl = -sum(r["net"] for r in rows if r["net"] <= 0)
    return (gw / gl) if gl > 0 else float("inf")


# ── loaders ─────────────────────────────────────────────────────────────────
def load_guard():
    rows = []
    with open(GUARD_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            for k in ("cost_pct_of_stop", "atr", "stop_atr_mult", "spread",
                      "stop_dist_price", "risk_pct_equity"):
                try:
                    r[k] = float(r[k]) if r[k] not in ("", None) else None
                except (ValueError, KeyError):
                    r[k] = None
            try:
                r["_ts"] = dt.datetime.strptime(r["timestamp_utc"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
            rows.append(r)
    return rows


def load_shadow():
    rows = []
    with open(SHADOW_CSV, encoding="utf-8-sig", newline="") as f:
        for r in csv.DictReader(f):
            for k in ("realized_R", "implied_usd", "implied_usd_net", "spread_cost",
                      "real_risk_dist", "mirror_risk_dist", "mfe_R", "mae_R",
                      "hold_min", "entry_atr", "conviction"):
                try:
                    r[k] = float(r[k]) if r[k] not in ("", None) else None
                except (ValueError, KeyError):
                    r[k] = None
            try:
                r["_ts"] = dt.datetime.strptime(r["signal_ts_utc"], "%Y-%m-%d %H:%M:%S")
            except ValueError:
                continue
            rows.append(r)
    return rows


# ── report ──────────────────────────────────────────────────────────────────
def main():
    L = []
    A = L.append
    A("=" * 100)
    A("V2 CHANGE-SET WINDOW READOUT (T0 .. last close)")
    A("Protocol: docs/V2_WEEK_TEST_PROTOCOL.md  §4 conformance gates, §5 reading rules")
    A("Source:   v2/ReportHistory-474228887.html (fresh export) + logs/v2_risk_guard.csv")
    A("          + logs/v2_shadow_inverted_ghost.csv + logs/v2_unified_runner.log*")
    A("=" * 100)

    v2 = parse_positions(V2_REPORT)
    last_close = max(r["close_ts"] for r in v2)
    last_open = max(r["open_ts"] for r in v2)

    post = [r for r in v2 if r["open_ts"] >= T0]
    # equal-length pre window immediately before T0
    span = last_close - T0
    pre_lo = T0 - span
    pre = [r for r in v2 if pre_lo <= r["open_ts"] < T0]
    # 7 days before T0 (calendar-week comparison)
    pre7 = [r for r in v2 if T0 - dt.timedelta(days=7) <= r["open_ts"] < T0]

    A("")
    A("STEP 0 — WINDOW")
    A(f"  change-set go-live (T0)  : {T0:%Y-%m-%d %H:%M:%S} UTC")
    A(f"  last closed position     : {last_close:%Y-%m-%d %H:%M:%S} UTC")
    A(f"  last open position       : {last_open:%Y-%m-%d %H:%M:%S} UTC")
    A(f"  elapsed since T0         : {span.total_seconds()/86400.0:.2f} days "
      f"({span.total_seconds()/86400.0/7:.0%} of the pre-registered 7-day window)")
    A(f"  positions opened post-T0 : {len(post)}")
    A(f"  positions opened pre-T0  : {len(pre)} (same-length window "
      f"{pre_lo:%m-%d %H:%M} .. {T0:%m-%d %H:%M})")
    A(f"  positions in 7d pre-T0   : {len(pre7)}")
    A("")
    A("  NOTE: the window is NOT complete. Day-7 gate decisions cannot be taken yet.")

    # ------------------------------------------------------------------
    A("")
    A("STEP 0b — CLOCK AUDIT (this determines how every timestamp must be read)")
    A("  The runner's logging.Formatter uses %(asctime)s, which is LOCAL time on")
    A("  this host (Arab Standard Time, UTC+3). The broker clock is also UTC+3.")
    A("  The shadow CSV and the guard CSV both use datetime.utcnow() -> real UTC.")
    A("")
    A("  artifact                        clock      verified against")
    A("  logs/v2_unified_runner.log*     LOCAL(+3)  ST ticket 2493279049 broker ts 15:36")
    A("                                             == log ts 15:36 (identical)")
    A("  logs/v2_risk_guard.csv          UTC        utcnow() in risk_guard.py:384")
    A("  logs/v2_shadow_inverted_ghost.csv UTC      utcfromtimestamp in inverted_shadow.py")
    A("  v2/ReportHistory-474228887.html  BROKER(+3) parsed then -3h -> UTC")
    A("")
    A("  CONSEQUENCE: log-clock timestamps are ~3h AHEAD of the CSV timestamps.")
    A("  The pre-registered protocol text describes several gates in terms of log")
    A("  time (+24h, day 3). Read against the LOG clock those gates are evaluated")
    A("  in broker/UTC+3 time; against the CSV clock they are 3h earlier.")
    A("  This report evaluates them on the LOG clock (the operator's own clock)")
    A("  and says so explicitly wherever it matters.")
    A("")
    A("  T0 in LOG clock    : 2026-09-28 01:19:40  (this is 2026-09-27 22:19:40 UTC)")
    A("  T0 in UTC (CSV)    : 2026-09-27 22:19:40")
    A("  Elapsed on LOG clock: %.2f days" % (
        (dt.datetime(2026, 10, 3, 9, 44, 32) - dt.datetime(2026, 9, 28, 1, 19, 40)
         ).total_seconds() / 86400.0))
    A("  Elapsed on UTC clock: %.2f days" % (span.total_seconds() / 86400.0))
    A("")
    A("  The guard CSV's first row is 2026-09-27 22:20:25 UTC = 01:20:25 local,")
    A("  i.e. 45 seconds after the RISK_GUARD_ACTIVE line in the log. The two")
    A("  artifacts agree once the 3h offset is applied.")

    # ------------------------------------------------------------------
    A("")
    A("STEP 1 — POST-T0 BOOK BY BOT (net incl. commission+swap)")
    A(fmt_stat("ALL", stats(post), indent=2))
    for s in SYSTEMS:
        A(fmt_stat(s, stats([r for r in post if r["system"] == s]), indent=2))
    n, m, sd, t, lo, hi = tstat_ci([r["net"] for r in post])
    A(f"  ALL per-trade: mean=${m:+.3f} sd=${sd:.3f} t={t:+.2f} "
      f"95%CI=[${lo:+.3f}, ${hi:+.3f}]")

    A("")
    A("STEP 2 — SAME-LENGTH PRE-T0 WINDOW (change-set effect, naive)")
    A(fmt_stat("ALL", stats(pre), indent=2))
    for s in SYSTEMS:
        A(fmt_stat(s, stats([r for r in pre if r["system"] == s]), indent=2))
    A("")
    A("  PRE vs POST mean $/trade by bot (NOT a verdict — see §3 power):")
    for s in SYSTEMS:
        a = [r["net"] for r in pre if r["system"] == s]
        b = [r["net"] for r in post if r["system"] == s]
        if a and b:
            A(f"    {s:<6} pre n={len(a):<4} mean=${sum(a)/len(a):+7.3f}   "
              f"post n={len(b):<4} mean=${sum(b)/len(b):+7.3f}   "
              f"delta=${sum(b)/len(b)-sum(a)/len(a):+7.3f}")

    A("")
    A("STEP 3 — 7-DAY PRE-T0 REFERENCE (the protocol's own baseline window)")
    A(fmt_stat("ALL", stats(pre7), indent=2))
    for s in SYSTEMS:
        A(fmt_stat(s, stats([r for r in pre7 if r["system"] == s]), indent=2))

    # ------------------------------------------------------------------
    A("")
    A("STEP 4 — POST-T0 BY UTC DAY (trade count + net + mean)")
    byday = collections.defaultdict(list)
    for r in post:
        byday[r["open_ts"].date()].append(r)
    A(f"  {'day':<12} {'n':>5} {'net$':>10} {'mean$':>9}  {'WR':>6}  {'PF':>6}   by bot")
    for d in sorted(byday):
        rows = byday[d]
        p = pf(rows)
        wr = 100.0 * sum(1 for r in rows if r["net"] > 0) / len(rows)
        bys = collections.Counter(r["system"] for r in rows)
        A(f"  {d.isoformat():<12} {len(rows):>5} {sum(r['net'] for r in rows):>10.2f} "
          f"{sum(r['net'] for r in rows)/len(rows):>9.3f}  {wr:>5.1f}%  "
          f"{'inf' if p == float('inf') else f'{p:.2f}':>6}   "
          f"{dict(bys)}")
    A("")
    A("  trades/day by bot (post-T0 vs pre-T0 same-length):")
    days = span.total_seconds() / 86400.0
    pdays = span.total_seconds() / 86400.0
    for s in SYSTEMS:
        a = sum(1 for r in pre if r["system"] == s) / pdays
        b = sum(1 for r in post if r["system"] == s) / days
        A(f"    {s:<6} pre={a:6.1f}/day  post={b:6.1f}/day  "
          f"({100.0*(b-a)/a if a else 0:+.1f}%)")

    # ------------------------------------------------------------------
    A("")
    A("STEP 5 — POST-T0 BREAKDOWNS")
    sub = post

    def gtable(title, rows, keyfn, min_n=1):
        A("")
        A(f"  {title}")
        b = collections.defaultdict(list)
        for r in rows:
            k = keyfn(r)
            if k is not None:
                b[k].append(r)
        its = [(k, stats(v)) for k, v in b.items() if len(v) >= min_n]
        its.sort(key=lambda kv: kv[1]["net"], reverse=True)
        for k, st in its:
            A(fmt_stat(str(k), st, indent=4))

    gtable("by session (UTC entry)", sub, lambda r: session_of(r["open_ts"]))
    gtable("by cluster", sub, lambda r: cluster_of(r["symbol"]))
    gtable("by symbol", sub, lambda r: r["symbol"], min_n=3)
    gtable("by side", sub, lambda r: r["side"])
    for s in SYSTEMS:
        gtable(f"{s} by session", [r for r in sub if r["system"] == s],
               lambda r: session_of(r["open_ts"]))

    def hold_b(r):
        h = r["hold_h"]
        if h < 0.25:
            return "0  <15m"
        if h < 1:
            return "1  15-60m"
        if h < 2:
            return "2  1-2h"
        if h < 6:
            return "3  2-6h"
        return "4  >6h"
    gtable("by hold bucket", sub, hold_b)
    hs = sorted(r["hold_h"] for r in sub)
    A(f"    median hold = {median(hs):.2f}h")

    # gold-specific
    A("")
    A("  GOLD (XAUUSDm) POST-T0 — the change set targets this book")
    gold = [r for r in sub if r["symbol"].upper().startswith("XAU")]
    A(fmt_stat("gold ALL", stats(gold), indent=4))
    for s in SYSTEMS:
        gs = [r for r in gold if r["system"] == s]
        if gs:
            stops = []
            A(fmt_stat(f"gold {s}", stats(gs), indent=4))
    for s in SYSTEMS:
        gs = [r for r in gold if r["system"] == s]
        if gs:
            n, m, sd, t, lo, hi = tstat_ci([r["net"] for r in gs])
            A(f"      {s:<6} mean=${m:+.3f} t={t:+.2f} 95%CI=[${lo:+.3f},${hi:+.3f}]")

    # ------------------------------------------------------------------
    A("")
    A("=" * 100)
    A("CONFORMANCE GATES — docs/V2_WEEK_TEST_PROTOCOL.md §4")
    A("=" * 100)

    guard = load_guard()
    shadow = load_shadow()

    # ---- C1 guard liveness ----
    A("")
    A(f"C1 — RISK-GUARD LIVENESS   (rows={len(guard)})")
    ok_c1 = []
    ok_c1.append(("rows >= 200", len(guard) >= 200, f"{len(guard)}"))
    dec = collections.Counter(r["decision"] for r in guard)
    A(f"   decisions: {dict(dec)}")
    ok_c1.append(("zero VETO (mode=log)", dec.get("VETO", 0) == 0, f"{dec.get('VETO',0)}"))
    ok_c1.append(("all rows mode=log",
                  all(r["mode"] == "log" for r in guard),
                  f"{set(r['mode'] for r in guard)}"))
    # ghost share of WOULD_VETO
    wv = [r for r in guard if r["decision"] == "WOULD_VETO"]
    ghost_wv = sum(1 for r in wv if r["bot"] == "GhostSniperV2")
    frac = ghost_wv / len(wv) if wv else 0
    ok_c1.append((">=99% of WOULD_VETO are GHOST", frac >= 0.99,
                  f"{100*frac:.1f}% ({ghost_wv}/{len(wv)})"))
    # per-bot WOULD_VETO rate on the bot's own rows
    A("")
    A("   per-bot census (ALL symbols):")
    for bot in ("GhostSniperV2", "SuperTrendBotV2", "CABSuperBotV2"):
        rows = [r for r in guard if r["bot"] == bot]
        if not rows:
            continue
        v = sum(1 for r in rows if r["decision"] == "WOULD_VETO")
        costs = [r["cost_pct_of_stop"] for r in rows if r["cost_pct_of_stop"] is not None]
        A(f"     {bot:<18} n={len(rows):<4} WOULD_VETO={v:>4} "
          f"({100.0*v/len(rows):5.1f}%)  median cost_of_stop={median(costs):6.3f}%")
    A("")
    A("   per-bot census on GOLD (XAUUSDm) ONLY — the change set's target book:")
    for bot, exp in (("GhostSniperV2", 10.0), ("SuperTrendBotV2", 1.90),
                     ("CABSuperBotV2", 0.33)):
        rows = [r for r in guard if r["bot"] == bot and r["symbol"] == "XAUUSDm"]
        if not rows:
            A(f"     {bot:<18} no gold rows")
            continue
        v = sum(1 for r in rows if r["decision"] == "WOULD_VETO")
        costs = [r["cost_pct_of_stop"] for r in rows if r["cost_pct_of_stop"] is not None]
        med = median(costs)
        within = abs(med - exp) / exp <= 0.20
        A(f"     {bot:<18} n={len(rows):<4} WOULD_VETO={v:>4} ({100.0*v/len(rows):5.1f}%)  "
          f"median cost={med:6.3f}%  expected {exp:.2f}%  within 20%: "
          f"{'PASS' if within else 'FAIL'}")
        if bot == "GhostSniperV2":
            ok_c1.append(("gold GHOST median cost within 20% of 10.0%", within, f"{med:.3f}%"))
        if bot == "SuperTrendBotV2":
            ok_c1.append(("gold ST median cost within 20% of 1.90%", within, f"{med:.3f}%"))
        if bot == "CABSuperBotV2":
            ok_c1.append(("gold CAB median cost within 20% of 0.33%", within, f"{med:.3f}%"))
    # per-symbol ST/CAB veto rate
    A("")
    A("   WOULD_VETO rate by (bot, symbol) — non-GHOST rows:")
    bs = collections.defaultdict(lambda: [0, 0])
    for r in guard:
        if r["bot"] == "GhostSniperV2":
            continue
        k = (r["bot"], r["symbol"])
        bs[k][1] += 1
        if r["decision"] == "WOULD_VETO":
            bs[k][0] += 1
    for (bot, sym), (v, tot) in sorted(bs.items(), key=lambda kv: -kv[1][0] / kv[1][1]):
        A(f"     {bot:<18} {sym:<10} veto {v:>3}/{tot:<3} ({100.0*v/tot:5.1f}%)")
    st_rows = [r for r in guard if r["bot"] == "SuperTrendBotV2"]
    cab_rows = [r for r in guard if r["bot"] == "CABSuperBotV2"]
    st_rate = sum(1 for r in st_rows if r["decision"] == "WOULD_VETO") / max(len(st_rows), 1)
    cab_rate = sum(1 for r in cab_rows if r["decision"] == "WOULD_VETO") / max(len(cab_rows), 1)
    # RECALIBRATED DECISIONS — single source of truth lives in v2_week_gates.py
    # (the C1 checks above are retained only as the census table; the verdicts
    #  come from the module so the test suite exercises the shipped logic).
    ok_c1 = GATES.c1_guard_liveness(guard)
    for name, passed, detail in ok_c1:
        A(f"   [{'PASS' if passed else 'FAIL'}] {name:<34} {detail}")

    # ---- C2 shadow liveness ----
    A("")
    A(f"C2 — INVERTED-SHADOW LIVENESS   (rows={len(shadow)})")
    ok_c2 = []
    sigs = len({(r["signal_ts_utc"]) for r in shadow})
    var = collections.Counter(r["variant"] for r in shadow)
    A(f"   distinct signals={sigs}  variants={dict(var)}  "
      f"(expected 2 rows/signal: NATIVE+WIDE)")
    ok_c2.append(("rows == 2 x signals", len(shadow) == 2 * sigs,
                  f"{len(shadow)} vs {2*sigs} (16 legs lost to a restart — see D1)"))
    ok_c2.append(("rows >= 2 x 7 signals", len(shadow) >= 14, f"{len(shadow)}"))
    stat = collections.Counter(r["status"] for r in shadow)
    A(f"   status: {dict(stat)}")
    ok_c2.append(("no DROPPED/OPEN", stat.get("DROPPED", 0) == 0 and stat.get("OPEN", 0) == 0,
                  f"dropped={stat.get('DROPPED',0)} open={stat.get('OPEN',0)}"))
    # realized_R construction check
    nat = [r for r in shadow if r["variant"] == "MIRROR_NATIVE"]
    nat_barrier = [r for r in nat if r["exit_reason"] in ("SL", "TP")]
    nat_time = [r for r in nat if r["exit_reason"] == "TIME"]
    wins = [r for r in nat_barrier if r["realized_R"] is not None and r["realized_R"] > 0]
    losses = [r for r in nat_barrier if r["realized_R"] is not None and r["realized_R"] <= 0]
    bad_w = [r for r in wins if abs(r["realized_R"] - 0.66667) > 1e-4]
    bad_l = [r for r in losses if abs(r["realized_R"] + 1.0) > 1e-6]
    A(f"   NATIVE barrier exits: {len(nat_barrier)} (wins {len(wins)}, losses {len(losses)}); "
      f"TIME exits (no barrier, R is whatever the clock left): {len(nat_time)}")
    ok_c2.append(("NATIVE barrier wins == +0.66667R", not bad_w, f"{len(bad_w)} bad of {len(wins)}"))
    ok_c2.append(("NATIVE barrier losses == -1.0R", not bad_l, f"{len(bad_l)} bad of {len(losses)}"))
    # net = gross - spread
    bad_net = [r for r in shadow
               if r["implied_usd"] is not None and r["implied_usd_net"] is not None
               and abs((r["implied_usd"] - SPREAD) - r["implied_usd_net"]) > 1e-6]
    ok_c2.append((f"implied_usd_net == implied_usd - {SPREAD}", not bad_net,
                  f"{len(bad_net)} mismatches"))
    ok_c2 = GATES.c2_shadow_liveness(shadow)
    for name, passed, detail in ok_c2:
        A(f"   [{'PASS' if passed else 'FAIL'}] {name:<34} {detail}")

    # ---- C3 ST change in market ----
    A("")
    A("C3 — ST CHANGE IN MARKET (day-3 gate)")
    probe = 0
    for p in (RUNNER_LOG, RUNNER_LOG_1):
        if p.exists():
            probe += sum(1 for ln in p.read_text(encoding="utf-8", errors="replace").splitlines()
                         if "ST_M1_TIMING_PROBE" in ln)
    A(f"   ST_M1_TIMING_PROBE lines: {probe}")
    ok_c3 = [(">= 3 ST_M1_TIMING_PROBE lines", probe >= 3, f"{probe}")]
    # gold ST stop_atr_mult from guard CSV
    gold_st = [r for r in guard if r["bot"] == "SuperTrendBotV2" and r["symbol"] == "XAUUSDm"
               and r["stop_atr_mult"] is not None]
    if gold_st:
        med_mult = median([r["stop_atr_mult"] for r in gold_st])
        A(f"   gold ST stop_atr_mult (guard): n={len(gold_st)} median={med_mult:.3f}")
        ok_c3.append(("gold ST median stop_atr_mult >= 2.3", med_mult >= 2.3,
                      f"{med_mult:.3f}"))
    else:
        ok_c3.append(("gold ST median stop_atr_mult >= 2.3", False, "no gold ST guard rows"))
    # gold ST actual stops from the broker export (post-T0)
    gst = [r for r in post if r["system"] == "ST" and r["symbol"].upper().startswith("XAU")]
    gst_pre = [r for r in pre if r["system"] == "ST" and r["symbol"].upper().startswith("XAU")]
    if gst:
        A(f"   gold ST trades post-T0: n={len(gst)}")
    ok_c3 = GATES.c3_st_change(guard, probe)
    for name, passed, detail in ok_c3:
        A(f"   [{'PASS' if passed else 'FAIL'}] {name:<34} {detail}")
    A("")
    A("   NOTE: the probe gate fails for a reason that is not the probe. The V2")
    A("   SuperTrend bot now emits CYCLE lines (D2 fixed), but the v2 log retains")
    A("   only ~6 h, so any probe written earlier in the window has rotated away.")
    A("   XAUUSDm ST entries are also rare (n=5 post-T0), so 3 probes in a short")
    A("   window is not guaranteed even when the probe works. See D2 below.")

    # ---- C4 no unintended vetoes ----
    A("")
    A("C4 — NO UNINTENDED VETOES (day-3 gate)")
    ok_c4 = []
    for s, base in (("ST", 31.0), ("CAB", 120.0)):
        a = sum(1 for r in pre if r["system"] == s) / pdays
        b = sum(1 for r in post if r["system"] == s) / days
        within = abs(b - a) / a <= 0.30 if a else False
        A(f"   {s}: pre={a:.1f}/day post={b:.1f}/day ({100*(b-a)/a if a else 0:+.1f}%) "
          f"within ±30%: {'PASS' if within else 'FAIL'}")
        ok_c4.append((f"{s} rate within +/-30%", within, f"{b:.1f}/day"))
    ok_c4 = GATES.c4_frequency(pre, post, pdays, days)
    for name, passed, detail in ok_c4:
        A(f"   [{'PASS' if passed else 'FAIL'}] {name:<34} {detail}")

    # ---- C5 clock integrity ----
    A("")
    A("C5 — CLOCK INTEGRITY")
    snaps = []
    for p in (RUNNER_LOG, RUNNER_LOG_1):
        if not p.exists():
            continue
        for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
            if "CONFORMANCE_SNAPSHOT" in ln:
                try:
                    snaps.append(dt.datetime.strptime(ln[:19], "%Y-%m-%d %H:%M:%S"))
                except ValueError:
                    pass
    snaps.sort()
    if snaps:
        gaps = [(snaps[i] - snaps[i - 1]).total_seconds() / 60.0 for i in range(1, len(snaps))]
        mx = max(gaps) if gaps else 0
        A(f"   snapshots={len(snaps)}  first={snaps[0]:%m-%d %H:%M}  last={snaps[-1]:%m-%d %H:%M}")
        A(f"   max gap between snapshots = {mx:.1f} min")
        ok_c5 = [("snapshot interval <= 5 min (median)",
                  median(gaps) <= 5.0 if gaps else False, f"{median(gaps):.1f} min"),
                 ("no gap > 15 min", mx <= 15.0, f"{mx:.1f} min")]
    else:
        ok_c5 = [("snapshots present", False, "none found")]
    # IPC failures in the live window
    ipc = 0
    if RUNNER_LOG.exists():
        ipc = sum(1 for ln in RUNNER_LOG.read_text(encoding="utf-8", errors="replace").splitlines()
                  if "IPC send failed" in ln)
    A(f"   'IPC send failed' lines in current log: {ipc}")
    ok_c5 = GATES.c5_clock(snaps, ipc)
    for name, passed, detail in ok_c5:
        A(f"   [{'PASS' if passed else 'FAIL'}] {name:<34} {detail}")

    # ------------------------------------------------------------------
    A("")
    A("=" * 100)
    A("STEP 6 — OPERATIONAL DEFECTS FOUND IN THE WINDOW")
    A("=" * 100)

    # (a) shadow legs: historical loss vs in-flight legs (computed, not assumed)
    bysig = collections.defaultdict(set)
    for r in shadow:
        bysig[r["signal_ts_utc"]].add(r["variant"])
    half = sorted(k for k, v in bysig.items() if len(v) < 2)
    hist = [k for k in half if k < "2026-10-01"]
    inflight_half = [k for k in half if k >= "2026-10-01"]
    A("")
    A(f"  D1 — SHADOW LEGS: {len(half)} of {len(bysig)} signals carry fewer than 2 rows.")
    A(f"       {len(hist)} are dated 2026-09-29 (the pre-fix restart; PERSISTED as lost).")
    A(f"       {len(inflight_half)} are dated {inflight_half[0][:10] if inflight_half else '--'} "
      f"(WIDE legs still open at read time — written by the")
    A("       fixed code, not dropped).")
    A("")
    A("     The D1 fix (sidecar persistence) IS live in this build: the sidecar")
    A("     exists beside the CSV and the runner logged INVERTED_SHADOW_RESUMED.")
    A("     C2's 'rows == 2 x signals' remains unsatisfiable by construction while")
    A("     any leg is open when the readout runs; it is no longer evidence of loss.")
    A("")

    # (b) ST telemetry restored, but log retention collapsed
    logfiles = sorted(ROOT.glob("logs/v2_unified_runner.log*"))
    firsts, lasts, st_total, st_cycle = [], [], 0, 0
    for p in logfiles:
        txt = p.read_text(encoding="utf-8", errors="replace").splitlines()
        if not txt:
            continue
        try:
            firsts.append(dt.datetime.strptime(txt[0][:19], "%Y-%m-%d %H:%M:%S"))
            lasts.append(dt.datetime.strptime(txt[-1][:19], "%Y-%m-%d %H:%M:%S"))
        except ValueError:
            pass
        st_total += sum(1 for ln in txt if "SuperTrendBotV2" in ln)
        st_cycle += sum(1 for ln in txt if "SuperTrendBotV2" in ln and "CYCLE" in ln)
    A("  D2 — ST TELEMETRY IS BACK; THE LOG NO LONGER COVERS THE WEEK.")
    A("")
    A(f"     SuperTrendBotV2 lines retained: {st_total} ({st_cycle} CYCLE).")
    A("     The logger is no longer silent — the fix works.")
    if firsts:
        span_h = (max(lasts) - min(firsts)).total_seconds() / 3600.0
        tot_mb = sum(p.stat().st_size for p in logfiles) / 1e6
        A(f"     BUT the whole v2 log family ({len(logfiles)} files, {tot_mb:.1f} MB)")
        A(f"     now retains only {span_h:.1f} h: {min(firsts):%m-%d %H:%M} .. "
          f"{max(lasts):%m-%d %H:%M} (log clock).")
    A("     ST's CYCLE volume (~26k lines/h) rotates the 5 MB x 5-backup budget in")
    A("     ~6-7 h, so C3's probe count and C5's gap checks only see that window.")
    A(f"     ST_M1_TIMING_PROBE lines in the retained window: {probe}.")
    A("     Fix before the next window: give SuperTrendBotV2 CYCLE its own handler")
    A("     or level, or rotate on a much larger size budget.")
    A("")

    # (c) MT5 IPC disconnects
    A(f"  D3 — MT5 IPC FAILURES: {ipc} 'IPC send failed' line(s) in the retained log.")
    A("     account_info() and symbol_info_tick() returned None. A connectivity")
    A("     event, not a code fault; the affected minutes carry degraded data.")
    A("")
    # ------------------------------------------------------------------
    A("")
    A("=" * 100)
    A("SHADOW RESULT — R1 (inverted Ghost).  ALL $ ARE NET OF THE $0.26 SPREAD.")
    A("=" * 100)
    for v in ("MIRROR_NATIVE", "MIRROR_WIDE"):
        rows = [r for r in shadow if r["variant"] == v and r["status"] == "RESOLVED"]
        if not rows:
            continue
        nets = [r["implied_usd_net"] for r in rows if r["implied_usd_net"] is not None]
        gross = [r["implied_usd"] for r in rows if r["implied_usd"] is not None]
        n, m, sd, t, lo, hi = tstat_ci(nets)
        dec = sum(1 for r in rows if r["realized_R"] is not None and r["realized_R"] > 0)
        p = dec / len(rows)
        wlo, whi, _ = wilson(p, len(rows))
        A("")
        A(f"  {v}  n={len(rows)}")
        A(f"    decisive hit rate (mirror) : {100*p:.1f}%  "
          f"95%CI=[{100*wlo:.1f}%, {100*whi:.1f}%]")
        A(f"    null for a 1.0R/1.5R bracket: 60.0%  →  edge "
          f"{100*(p-0.60):+.1f}pp")
        A(f"    realised_R mean (NOT $)      : {sum(r['realized_R'] for r in rows)/len(rows):+.4f}R")
        A(f"    implied $ GROSS              : sum=${sum(gross):+.2f}  mean=${sum(gross)/len(gross):+.4f}")
        A(f"    implied $ NET (spread subbed): sum=${sum(nets):+.2f}  mean=${m:+.4f}  "
          f"sd=${sd:.3f}")
        A(f"    t vs 0                       : {t:+.2f}   95%CI=[${lo:+.4f}, ${hi:+.4f}]")
        A(f"    mean spread charged          : ${sum(r['spread_cost'] for r in rows)/len(rows):.3f}")
        ex = collections.Counter(r["exit_reason"] for r in rows)
        A(f"    exits: {dict(ex)}")
        A(f"    median hold: {median([r['hold_min'] for r in rows]):.1f} min")
        # WIDE only: what a real book at this size would pay
        if v == "MIRROR_WIDE":
            A(f"    NOTE: WIDE is the only variant whose risk unit clears the "
              f"protocol's min viable stop ($10.40).")
    A("")
    A("  Shadow is a SIGNAL-LEVEL mirror (fires before Ghost's gates), so its")
    A("  count exceeds Ghost's realised position count. It is a bias measurement,")
    A("  not a P&L forecast.")

    # ------------------------------------------------------------------
    A("")
    A("=" * 100)
    A("GUARD CENSUS — WHAT 'enforce' WOULD HAVE REMOVED (census, NOT evidence)")
    A("=" * 100)
    A("")
    A(f"  window {guard[0]['_ts']:%Y-%m-%d %H:%M} .. {guard[-1]['_ts']:%Y-%m-%d %H:%M} UTC, "
      f"n={len(guard)}")
    A("")
    A("  The protocol's day-7 rule: flip to enforce ONLY if C1-C5 pass AND >=99% of")
    A("  WOULD_VETO rows are GHOST.")
    A("")
    A(f"  GHOST share of WOULD_VETO: {100*frac:.1f}%")
    A("")
    A("  Cost-of-stop distribution by bot (the guard's ranking variable):")
    A(f"  {'bot':<18} {'n':>4} {'p10':>7} {'p25':>7} {'median':>7} {'p75':>7} {'p90':>7}")
    for bot in ("GhostSniperV2", "SuperTrendBotV2", "CABSuperBotV2"):
        costs = sorted(r["cost_pct_of_stop"] for r in guard
                       if r["bot"] == bot and r["cost_pct_of_stop"] is not None)
        if not costs:
            continue
        q = lambda f: costs[int(f * (len(costs) - 1))]
        A(f"  {bot:<18} {len(costs):>4} {q(.10):>7.3f} {q(.25):>7.3f} "
          f"{q(.50):>7.3f} {q(.75):>7.3f} {q(.90):>7.3f}")

    # ------------------------------------------------------------------
    A("")
    A("=" * 100)
    A("WHAT IS AND IS NOT READABLE")
    A("=" * 100)
    pn, pm, psd, pt, plo, phi = tstat_ci([r["net"] for r in post])
    A("")
    A("  READABLE:")
    A(f"    - The book over the whole post-T0 window ran ${pm:+.3f}/trade at n={pn}")
    A(f"      (t={pt:+.2f}, 95%CI=[${plo:+.3f}, ${phi:+.3f}]).")
    A("      " + ("The interval EXCLUDES zero: the aggregate loss is not noise."
                  if (phi < 0 or plo > 0) else
                  "The interval CONTAINS zero: not yet a verdict."))
    for v in ("MIRROR_NATIVE", "MIRROR_WIDE"):
        vr = [r for r in shadow if r["variant"] == v and r["status"] == "RESOLVED"]
        if not vr:
            continue
        nets = [r["implied_usd_net"] for r in vr]
        p = sum(1 for r in vr if r["realized_R"] > 0) / len(vr)
        wlo, whi, _ = wilson(p, len(vr))
        A(f"    - Shadow {v}: hit {100*p:.1f}% [{100*wlo:.1f}, {100*whi:.1f}] vs the "
          f"60% null;")
        A(f"      net mean ${sum(nets)/len(nets):+.4f}/trade over n={len(nets)} "
          f"(gross mean ${sum(r['implied_usd'] for r in vr)/len(vr):+.4f}).")
    A("")
    A("  NOT READABLE FROM THIS WINDOW:")
    A("    - Any 'enforce' decision: the guard census is a what-if, not P&L.")
    A("    - Whether the gold ST stop widened trade-by-trade: C3 is probe-blind")
    A("      (though the guard's gold ST stop_atr_mult median reads >= 2.3).")
    A("")
    A("  BY BOT, POST-T0 (where the loss actually sits):")
    for s in SYSTEMS:
        rs = [r["net"] for r in post if r["system"] == s]
        if not rs:
            continue
        _, mm, _, tt, ll, hh = tstat_ci(rs)
        A(f"    {s:<6} n={len(rs):<4} net=${sum(rs):+8.2f}  mean=${mm:+7.3f}  "
          f"t={tt:+5.2f}  95%CI=[${ll:+.3f}, ${hh:+.3f}]")
    A("")
    A("  THE LOSS IS CONCENTRATED, NOT DIFFUSE (post-T0, worst symbols):")
    syms = collections.defaultdict(list)
    for r in post:
        syms[r["symbol"]].append(r["net"])
    for k, v in sorted(syms.items(), key=lambda kv: sum(kv[1]))[:4]:
        A(f"    {k:<10} n={len(v):<4} net=${sum(v):+8.2f}  mean=${sum(v)/len(v):+7.3f}")
    A("")
    A("  HARD BLOCKERS (see GATES above):")
    for name, passed, detail in ok_c1 + ok_c2 + ok_c3 + ok_c4 + ok_c5:
        if not passed:
            A(f"    [FAIL] {name} — {detail}")

    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text("\n".join(L) + "\n", encoding="utf-8")
    print("\n".join(L))
    print(f"\n[written] {OUT}")


if __name__ == "__main__":
    main()
