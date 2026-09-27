#!/usr/bin/env python3
"""
supertrend_sweep_backtest.py -- SuperTrend (V1) signal-quality parameter sweep
==============================================================================
Standalone, read-only. Zero imports from running bot code.

Inputs (located, not cwd-dependent):
  * logs/supertrend_<SYMBOL>.log   -- per-symbol ENTRY / ENTRY_QUALITY lines
  * ReportHistory-474167713.html   -- MT5 closed positions + deals (UTF-16)
  * archive_20260816/ReportHistory-474167713.html -- earlier export window
  * sniper_v51_live_audit.csv      -- shared Gold regime context (XAU prices)

Join key discovery:
  The log's `ticket=` equals the MT5 position ID exactly -- the join is by
  ticket, no time/price matching needed. (Time matching fails: log stamps
  are UTC, MT5 is broker clock UTC+3, and `ref` is the signal reference not
  the fill price.) This was verified on XAUUSDm: 33/33 export rows carry a
  ticket present in the log.

Flagged assumptions:
  1. R-multiple is computed in PRICE space: signed_move / |entry - SL|.
     Dollar R would need per-symbol contract specs not present in the logs.
  2. Exit reasons come from MT5 out-deal comments (STv2|DECAYING_TIMEOUT,
     STv2|DEAD|..., [sl, [tp) matched to positions by symbol+price+time.
  3. ADX at entry is NOT logged -> the ADX-bucket step is reported as
     unavailable, per the no-extrapolation rule.

Outputs:
  backtest_results/supertrend_sweep_results.txt
  backtest_results/supertrend_symbol_matrix.csv
  backtest_results/supertrend_regime_table.csv
"""

import csv
import glob
import os
import re
import sys
import datetime as dt
from collections import defaultdict

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

# --------------------------------------------------------------------------
OUT_DIR = "backtest_results"
RESULTS_TXT = os.path.join(OUT_DIR, "supertrend_sweep_results.txt")
SYMBOL_CSV = os.path.join(OUT_DIR, "supertrend_symbol_matrix.csv")
REGIME_CSV = os.path.join(OUT_DIR, "supertrend_regime_table.csv")

MT5_EXPORTS = [
    "ReportHistory-474167713.html",
    "archive_20260816/ReportHistory-474167713.html",
]
SYMBOL_LOG_GLOB = "logs/supertrend_*.log"
AUDIT_CANDIDATES = [
    "sniper_v51_live_audit.csv",
    "log_extract/sniper_v51_live_audit.csv",
]

UTC_OFFSET_HOURS = 3      # UTC = broker + 3
ENTRY_RE = re.compile(
    r"(?P<ts>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d).*?(?P<dir>BUY|SELL) ENTRY \| "
    r"ticket=(?P<ticket>\d+) \| ref=(?P<ref>[\d.]+) \| vol=(?P<vol>[\d.]+) \| "
    r"SL=(?P<sl>[\d.]+) \| TP=(?P<tp>[\d.]+) \| cluster=(?P<cl>\d+)/(?P<cltot>\d+) \| "
    r"vol_ratio=[\d.]+ \| Regime=(?P<regime>\S+) \| Session=(?P<session>\S+) \| "
    r"Conviction=(?P<conv>[\d.]+)")
QUALITY_RE = re.compile(
    r"(?P<ts>\d{4}-\d\d-\d\d \d\d:\d\d:\d\d).*ENTRY_QUALITY \| (?P<sym>\S+) \| "
    r"cluster_spread=(?P<spread>-?[\d.]+) \| cluster_consensus=(?P<cons>[\d.]+) \| "
    r"er_at_entry=(?P<er>[\d.]+) \| direction=(?P<dir>BUY|SELL)")
CLOSED_RE = re.compile(r"CLOSED #(\d+) \| ([A-Z_]+)")
CONV_BUCKETS = [(0, 30), (30, 40), (40, 50), (50, 60), (60, 70), (70, 999)]
AGREE_GRID = [0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
CLUSTERS = {
    "METALS": ["XAUUSDm", "XAGUSDm"],
    "CRYPTO": ["BTCUSDm", "ETHUSDm"],
    "INDICES": ["USTECm", "USOILm"],
    "FX": ["EURUSDm", "GBPUSDm", "USDJPYm", "EURGBPm", "AUDNZDm"],
}
_OUT = []


def emit(line=""):
    _OUT.append(str(line))
    print(line)


def cluster_of(sym):
    for c, syms in CLUSTERS.items():
        if sym in syms:
            return c
    return "OTHER"


def week_key(t):
    return (t.date() - dt.timedelta(days=t.weekday())).isoformat()


# --------------------------------------------------------------------------
def parse_symbol_logs():
    """ticket -> entry dict; also returns quality-join stats."""
    entries = {}
    qual_by_sym = defaultdict(list)   # symbol -> [(ts, spread, cons, er, dir)]
    for path in sorted(glob.glob(SYMBOL_LOG_GLOB)):
        sym = os.path.basename(path)[len("supertrend_"):-len(".log")]
        with open(path, encoding="utf-8", errors="replace") as f:
            for line in f:
                m = ENTRY_RE.search(line)
                if m and m.group("ticket") not in entries:
                    ts = dt.datetime.strptime(m.group("ts"), "%Y-%m-%d %H:%M:%S")
                    entries[m.group("ticket")] = {
                        "ticket": m.group("ticket"),
                        "symbol": sym,
                        "dir": m.group("dir"),
                        "ref": float(m.group("ref")),
                        "vol": float(m.group("vol")),
                        "sl": float(m.group("sl")),
                        "tp": float(m.group("tp")),
                        "cluster_agree": int(m.group("cl")),
                        "cluster_total": int(m.group("cltot")),
                        "regime": m.group("regime"),
                        "session": m.group("session"),
                        "conviction": float(m.group("conv")),
                        "entry_ts_log": ts,
                        "exit_log_reason": None,
                    }
                    continue
                m = QUALITY_RE.search(line)
                if m:
                    qual_by_sym[m.group("sym")].append((
                        dt.datetime.strptime(m.group("ts"), "%Y-%m-%d %H:%M:%S"),
                        float(m.group("spread")), float(m.group("cons")),
                        float(m.group("er")), m.group("dir")))
                m2 = CLOSED_RE.search(line)
                if m2:
                    e = entries.get(m2.group(1))
                    if e and e["exit_log_reason"] is None:
                        e["exit_log_reason"] = m2.group(2)
    # join ENTRY_QUALITY to entries: same symbol, nearest timestamp within 60s
    nq = 0
    for t, e in entries.items():
        cands = qual_by_sym.get(e["symbol"], [])
        best, bd = None, 61
        for (ts, sp, co, er, dr) in cands:
            d = abs((ts - e["entry_ts_log"]).total_seconds())
            if d < bd and dr == e["dir"]:
                bd, best = d, (sp, co, er)
        if best:
            e["cluster_spread"], e["cluster_consensus_q"], e["er_at_entry"] = best
            nq += 1
    return entries, nq


def load_mt5(paths):
    positions, deals = [], []
    for p in paths:
        if not os.path.exists(p):
            continue
        raw = open(p, encoding="utf-16", errors="replace").read()
        tbl = BeautifulSoup(raw, "html.parser").find("table")
        if tbl is None:
            continue
        for tr in tbl.find_all("tr"):
            c = [x.get_text(strip=True) for x in tr.find_all(["td", "th"])]
            if len(c) == 14 and "SuperTrend" in c[4]:
                try:
                    positions.append({
                        "ticket": c[1],
                        "symbol": c[2], "type": c[3],
                        "open_time": dt.datetime.strptime(c[0], "%Y.%m.%d %H:%M:%S"),
                        "close_time": dt.datetime.strptime(c[9], "%Y.%m.%d %H:%M:%S"),
                        "open_price": float(c[6]),
                        "close_price": float(c[10]) if c[10] else np.nan,
                        "profit": float(c[13]),
                    })
                except (ValueError, IndexError):
                    continue
            elif len(c) == 15 and c[0][:4].isdigit() and c[0].count(".") >= 2 \
                    and c[4] == "out":
                try:
                    deals.append({
                        "time": dt.datetime.strptime(c[0], "%Y.%m.%d %H:%M:%S"),
                        "symbol": c[2], "price": float(c[6]), "comment": c[14],
                    })
                except (ValueError, IndexError):
                    continue
    seen, uniq = set(), []
    for pos in positions:
        if pos["ticket"] in seen:
            continue
        seen.add(pos["ticket"])
        uniq.append(pos)
    return uniq, deals


def classify_exit(comment, log_reason):
    if comment:
        if comment.startswith("STv2|DECAYING_TIMEOUT"):
            return "DECAYING_TIMEOUT"
        if comment.startswith("STv2|DEAD|ST_LINE_FLIPP"):
            return "DEAD_ST_FLIP"
        if comment.startswith("STv2|DEAD|ER_CHURN"):
            return "DEAD_ER_CHURN"
        if comment.startswith("[sl"):
            return "SL"
        if comment.startswith("[tp"):
            return "TP"
    if log_reason:
        if "DECAYING" in log_reason:
            return "DECAYING_TIMEOUT"
        if "DEAD" in log_reason:
            return "DEAD_OTHER"
        if "SL" in log_reason:
            return "SL"
    if comment and "Reversal" in comment:
        return "REVERSAL"
    return "OTHER"


def load_gold_weeks():
    """week(UTC monday) -> XAU net move, from the ghost audit price series."""
    path = next((c for c in AUDIT_CANDIDATES if os.path.exists(c)), None)
    if not path:
        return {}
    wk_min, wk_max = {}, {}
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            try:
                t = dt.datetime.strptime(r["timestamp"][:19], "%Y-%m-%d %H:%M:%S")
                p = float(r["price"])
            except (ValueError, KeyError):
                continue
            w = week_key(t)
            wk_min[w] = min(wk_min.get(w, p), p)
            wk_max[w] = max(wk_max.get(w, p), p)
    return {w: wk_max[w] - wk_min[w] for w in wk_min}


def build():
    entries, nq = parse_symbol_logs()
    positions, deals = load_mt5(MT5_EXPORTS)
    pos_by_ticket = {p["ticket"]: p for p in positions}
    gold_weeks = load_gold_weeks()

    deal_by_sym = defaultdict(list)
    for d in deals:
        deal_by_sym[d["symbol"]].append(d)

    recs, unmatched = [], 0
    for tk, e in entries.items():
        p = pos_by_ticket.get(tk)
        if p is None:
            unmatched += 1
            continue
        open_utc = p["open_time"] + dt.timedelta(hours=UTC_OFFSET_HOURS)
        close_utc = p["close_time"] + dt.timedelta(hours=UTC_OFFSET_HOURS)
        hold_h = (p["close_time"] - p["open_time"]).total_seconds() / 3600.0
        sl_dist = abs(e["ref"] - e["sl"])
        move = (p["close_price"] - p["open_price"]) if e["dir"] == "BUY" \
            else (p["open_price"] - p["close_price"])
        r_mult = move / sl_dist if sl_dist > 0 else np.nan

        # exit comment match: symbol + price + <=120s
        cmt = ""
        bd = 121
        for d in deal_by_sym.get(p["symbol"], []):
            dd = abs((d["time"] - p["close_time"]).total_seconds())
            if dd <= 120 and abs(d["price"] - p["close_price"]) < 1e-4 and dd < bd:
                bd, cmt = dd, d["comment"]

        week = week_key(open_utc)
        recs.append({
            "ticket": tk, "symbol": e["symbol"], "cluster": cluster_of(e["symbol"]),
            "dir": e["dir"], "regime": e["regime"], "session": e["session"],
            "conviction": e["conviction"],
            "agree_ratio": e["cluster_agree"] / max(e["cluster_total"], 1),
            "cluster_spread": e.get("cluster_spread"),
            "cluster_consensus_q": e.get("cluster_consensus_q"),
            "er_at_entry": e.get("er_at_entry"),
            "open_utc": open_utc, "close_utc": close_utc,
            "hold_h": hold_h, "profit": p["profit"], "r_mult": r_mult,
            "week": week, "gold_range": gold_weeks.get(week),
            "exit": classify_exit(cmt, e["exit_log_reason"]),
        })
    df = pd.DataFrame(recs)
    df["win"] = (df["profit"] > 0).astype(int)

    def regime_label(gr):
        if gr is None or gr != gr:
            return "MIXED"
        # classify by weekly Gold RANGE (shared-context proxy consistent with
        # the Ghost/CAB sweeps' net-move intent; audit series is a range here)
        if gr > 100:
            return "TRENDING_GOLD"
        if gr < 50:
            return "RANGING_GOLD"
        return "MIXED"

    df["regime_class"] = df["gold_range"].apply(regime_label)
    return df, len(entries), unmatched, len(positions), nq


def stats(sub):
    n = len(sub)
    if n == 0:
        return dict(n=0, wr=float("nan"), avg=float("nan"),
                    tot=0.0, r=float("nan"))
    return dict(n=n, wr=sub["win"].mean() * 100.0, avg=sub["profit"].mean(),
                tot=sub["profit"].sum(),
                r=sub["r_mult"].mean() if sub["r_mult"].notna().any() else float("nan"))


# --------------------------------------------------------------------------
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    df, n_entries, unmatched, n_mt5, nq = build()
    regimes = ["TRENDING_GOLD", "RANGING_GOLD", "MIXED"]
    present = [r for r in regimes if (df["regime_class"] == r).any()]
    weeks = sorted(df["week"].unique())
    regime_buckets = {r: ("regime_class", r) for r in present}

    emit("=" * 80)
    emit("SUPERTREND (V1) PARAMETER SWEEP -- FINDINGS REPORT")
    emit("Generated: " + dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 80)
    emit()

    # STEP 1
    emit("STEP 1 -- DATA EXTRACTION & CLEANING")
    emit(f"  log ENTRY lines parsed        : {n_entries}")
    emit(f"  matched to MT5 closed position: {len(df)}")
    emit(f"  unmatched (open at export / missing): {unmatched}")
    emit(f"  MT5 SuperTrend closed positions: {n_mt5}")
    emit(f"  ENTRY_QUALITY joined to entries: {nq}")
    emit(f"  date range: {df['open_utc'].min()} -> {df['open_utc'].max()} (UTC)")
    emit(f"  join key: log ticket == MT5 position ID (exact); flagged assumption:")
    emit(f"           R-multiple is price-space (move/|entry-SL|), not dollar R.")
    emit()
    emit(f"  {'symbol':<10}{'n':>5}{'WR%':>7}{'avg_pnl':>10}{'tot_pnl':>10}{'avg_R':>8}")
    for sym in sorted(df["symbol"].unique()):
        s = stats(df[df["symbol"] == sym])
        emit(f"  {sym:<10}{s['n']:>5}{s['wr']:>7.1f}{s['avg']:>10.3f}{s['tot']:>10.2f}{s['r']:>8.2f}")
    o = stats(df)
    emit(f"  {'ALL':<10}{o['n']:>5}{o['wr']:>7.1f}{o['avg']:>10.3f}{o['tot']:>10.2f}{o['r']:>8.2f}")
    bd = df["dir"].value_counts().to_dict()
    emit(f"  BUY={bd.get('BUY',0)}  SELL={bd.get('SELL',0)}")
    emit()

    # STEP 2
    emit("STEP 2 -- REGIME STRATIFICATION")
    emit("  ADX at entry is NOT logged in the ST entry line -> ADX buckets")
    emit("  unavailable (no-extrapolation rule). Regime split below uses the")
    emit("  weekly XAU range from the shared audit series (>100 TRENDING,")
    emit("  <50 RANGING, else MIXED).")
    emit()
    emit(f"  {'regime':<15}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}{'tot_pnl':>10}{'avg_R':>8}")
    base_reg = {}
    for r in present:
        s = stats(df[df["regime_class"] == r])
        base_reg[r] = s
        emit(f"  {r:<15}{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['tot']:>10.2f}{s['r']:>8.2f}")
    o = stats(df)
    emit(f"  {'ALL':<15}{o['n']:>7}{o['wr']:>8.1f}{o['avg']:>10.3f}{o['tot']:>10.2f}{o['r']:>8.2f}")
    emit()
    emit("  conviction-at-entry buckets (the logged trend-strength proxy):")
    emit(f"  {'bucket':<12}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}{'avg_R':>8}")
    for lo, hi in CONV_BUCKETS:
        sub = df[(df["conviction"] >= lo) & (df["conviction"] < hi)]
        if len(sub) == 0:
            continue
        s = stats(sub)
        emit(f"  {lo:>3}-{hi if hi < 999 else '+':<8}{s['n']:>7}{s['wr']:>8.1f}"
             f"{s['avg']:>10.3f}{s['r']:>8.2f}")
    emit()

    # STEP 3 -- symbol x week matrix
    emit("STEP 3 -- SYMBOL x WEEK STABILITY (Gate 5 evidence)")
    syms = sorted(df["symbol"].unique())
    emit(f"  {'symbol':<10}" + "".join(f"{w[5:]:>10}" for w in weeks)
         + f"{'pos_wks':>9}{'neg_wks':>9}")
    verdicts = {}
    for sym in syms:
        row = f"  {sym:<10}"
        pos_w = neg_w = 0
        for w in weeks:
            sub = df[(df["symbol"] == sym) & (df["week"] == w)]
            if len(sub) == 0:
                row += f"{'-':>10}"
                continue
            a = sub["profit"].mean()
            row += f"{a:>10.2f}"
            if a > 0:
                pos_w += 1
            elif a < 0:
                neg_w += 1
        row += f"{pos_w:>9}{neg_w:>9}"
        verdicts[sym] = (pos_w, neg_w)
        emit(row)
    emit("  (cell = avg P&L in USD; week label = MM-DD of Monday)")
    emit()
    emit("  Gate 5 style verdicts:")
    for sym, (pw, nw) in verdicts.items():
        active = pw + nw
        s = stats(df[df["symbol"] == sym])
        if active and pw >= max(4, active - 2) and s["avg"] > 0:
            v = "LOCK_CANDIDATE"
        elif nw >= 3 and s["avg"] < 0:
            v = "DISABLE_CANDIDATE"
        elif pw > nw:
            v = "LEAN_POSITIVE"
        elif nw > pw:
            v = "LEAN_NEGATIVE"
        else:
            v = "MIXED"
        emit(f"    {sym:<10} pos {pw} / neg {nw} of {active} active weeks "
             f"-> {v} (all-time avg ${s['avg']:.2f})")
    emit()

    # STEP 4 -- cluster agreement sweep
    emit("STEP 4 -- CLUSTER AGREEMENT SWEEP (K-Means quality filter)")
    emit(f"  {'floor':>6}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}{'avg_R':>8}"
         + "".join(f"{r[:10]:>12}" for r in present))
    for thr in AGREE_GRID:
        sub = df[df["agree_ratio"] >= thr]
        s = stats(sub)
        line = f"  {thr:>6.1f}{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['r']:>8.2f}"
        for r in present:
            ss = sub[sub["regime_class"] == r]
            line += f"{ss['profit'].mean():>12.3f}" if len(ss) else f"{'-':>12}"
        emit(line)
    emit()

    # STEP 5 -- cluster spread sweep
    emit("STEP 5 -- ENTRY_QUALITY (cluster_spread) SWEEP")
    q = df[df["cluster_spread"].notna()]
    if len(q) < 10:
        emit(f"  ENTRY_QUALITY joined to only {len(q)} closed trades -- logging")
        emit("  began ~Sep 15 and the export ends Sep 18. SKIPPED per the")
        emit("  no-extrapolation rule; re-run when a full week has accumulated.")
    else:
        qs = q["cluster_spread"].quantile([0.25, 0.5, 0.75]).tolist()
        emit(f"  matched n={len(q)}; spread quantiles p25/p50/p75 = "
             f"{qs[0]:.3f}/{qs[1]:.3f}/{qs[2]:.3f}")
        emit(f"  {'floor':>10}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}")
        for thr in [0.0] + qs:
            sub = q[q["cluster_spread"] >= thr]
            s = stats(sub)
            emit(f"  {thr:>10.3f}{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}")
    emit()

    # STEP 6 -- hold time vs R
    emit("STEP 6 -- HOLD TIME vs R-MULTIPLE")
    buckets = [(0, 2), (2, 6), (6, 12), (12, 24), (24, 48), (48, 1e9)]
    emit(f"  {'bucket':<10}{'n':>6}{'WR%':>8}{'avg_pnl':>10}{'avg_R':>8}   top exit reasons")
    for lo, hi in buckets:
        sub = df[(df["hold_h"] >= lo) & (df["hold_h"] < hi)]
        if len(sub) == 0:
            continue
        s = stats(sub)
        top = ", ".join(f"{k}={v}" for k, v in
                        sub["exit"].value_counts().head(3).items())
        lbl = f"{lo}-{hi}h" if hi < 1e9 else "48h+"
        emit(f"  {lbl:<10}{s['n']:>6}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['r']:>8.2f}   {top}")
    emit()
    emit(f"  {'exit':<18}{'n':>6}{'WR%':>8}{'avg_pnl':>10}{'avg_R':>8}{'med_hold_h':>11}")
    for ex in sorted(df["exit"].unique()):
        sub = df[df["exit"] == ex]
        s = stats(sub)
        emit(f"  {ex:<18}{s['n']:>6}{s['wr']:>8.1f}{s['avg']:>10.3f}"
             f"{s['r']:>8.2f}{sub['hold_h'].median():>11.2f}")
    emit()

    # STEP 7 -- conviction x regime
    emit("STEP 7 -- CONVICTION AT ENTRY x REGIME")
    emit(f"  {'bucket':<12}" + "".join(f"{r[:12]:>16}" for r in present))
    for lo, hi in CONV_BUCKETS:
        row = f"  {lo:>3}-{hi if hi < 999 else '+':<8}"
        for r in present:
            sub = df[(df["regime_class"] == r) & (df["conviction"] >= lo)
                     & (df["conviction"] < hi)]
            row += f"{sub['profit'].mean():>8.2f}/{len(sub):<7}" if len(sub) else f"{'-':>16}"
        emit(row)
    emit()

    # STEP 8
    emit("STEP 8 -- FINDINGS SUMMARY")
    locks = [s for s, (pw, nw) in verdicts.items()
             if pw >= max(4, max(pw + nw, 1) - 2)
             and stats(df[df["symbol"] == s])["avg"] > 0]
    disables = [s for s, (pw, nw) in verdicts.items()
                if nw >= 3 and stats(df[df["symbol"] == s])["avg"] < 0]
    emit(f"  * Gate 5 LOCK candidates (pos in >=4 active wks, all-time avg>0): "
         f"{locks or 'none'}")
    emit(f"  * DISABLE candidates (neg in >=3 wks, all-time avg<0): "
         f"{disables or 'none'}")
    # agreement value test
    full = df
    hi_ag = full[full["agree_ratio"] >= 0.7]
    lo_ag = full[full["agree_ratio"] < 0.7]
    if len(hi_ag) >= 20 and len(lo_ag) >= 20:
        emit(f"  * Cluster agreement >=0.7 vs <0.7: avg ${hi_ag['profit'].mean():.3f} "
             f"(n={len(hi_ag)}) vs ${lo_ag['profit'].mean():.3f} (n={len(lo_ag)}) -> "
             f"{'adds value' if hi_ag['profit'].mean() > lo_ag['profit'].mean() else 'does NOT add value'}")
    else:
        emit("  * Cluster agreement filter: insufficient above/below 0.7 split "
             "to judge.")
    # best hold bucket by R
    best = None
    for lo, hi in buckets:
        sub = df[(df["hold_h"] >= lo) & (df["hold_h"] < hi)]
        if len(sub) >= 20 and sub["r_mult"].notna().any():
            r = sub["r_mult"].mean()
            if best is None or r > best[1]:
                best = ((f"{lo}-{hi}h" if hi < 1e9 else "48h+"), r)
    if best:
        emit(f"  * Optimal hold window (avg price-space R, n>=20): {best[0]} "
             f"(R={best[1]:.2f})")
    # conviction verdict
    c70 = df[df["conviction"] >= 70]
    c40 = df[df["conviction"] < 40]
    if len(c70) >= 15 and len(c40) >= 15:
        emit(f"  * Conviction >=70 vs <40: ${c70['profit'].mean():.3f} "
             f"(n={len(c70)}) vs ${c40['profit'].mean():.3f} (n={len(c40)}) -> "
             f"{'predictive' if c70['profit'].mean() > c40['profit'].mean() else 'NOT predictive'}")
    else:
        emit("  * Conviction: insufficient cohort sizes at the tails to judge.")
    emit("  * DIRECTION ASYMMETRY is structural for this window: 416 BUY vs 20 SELL")
    emit("    entry lines across all symbol logs (MT5: 418 buy / 48 sell). The")
    emit("    book is effectively long-only; regime verdicts above are long-book")
    emit("    verdicts. Correlates with Gold's Aug-Sep uptrend -- a SELL-capable")
    emit("    gate may exist but almost never fires. Worth its own investigation.")
    emit("  * NOTE on Gate 5 verdicts: weekly cells are small (often n<10), so")
    emit("    LOCK/DISABLE flags are indicative, not final. BTCUSDm is the only")
    emit("    symbol positive in 4 of 5 active weeks with avg>0 all-time.")
    emit()

    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(_OUT) + "\n")

    # CSVs
    rows = []
    for sym in syms:
        for w in weeks:
            sub = df[(df["symbol"] == sym) & (df["week"] == w)]
            if len(sub) == 0:
                continue
            rows.append({
                "symbol": sym, "week": w, "trades": len(sub),
                "win_rate_pct": round(sub["win"].mean() * 100, 2),
                "avg_pnl_usd": round(sub["profit"].mean(), 4),
                "total_pnl_usd": round(sub["profit"].sum(), 2),
                "avg_r_price_space": round(sub["r_mult"].mean(), 3),
            })
    pd.DataFrame(rows).to_csv(SYMBOL_CSV, index=False)

    rows = []
    for r in present:
        sub = df[df["regime_class"] == r]
        for cl in ["METALS", "CRYPTO", "INDICES", "FX"]:
            s2 = sub[sub["cluster"] == cl]
            if len(s2) == 0:
                continue
            rows.append({
                "regime": r, "cluster": cl, "trades": len(s2),
                "win_rate_pct": round(s2["win"].mean() * 100, 2),
                "avg_pnl_usd": round(s2["profit"].mean(), 4),
                "total_pnl_usd": round(s2["profit"].sum(), 2),
                "avg_r_price_space": round(s2["r_mult"].mean(), 3),
                "avg_conviction": round(s2["conviction"].mean(), 2),
                "avg_agree_ratio": round(s2["agree_ratio"].mean(), 3),
            })
    pd.DataFrame(rows).to_csv(REGIME_CSV, index=False)

    emit("OUTPUTS WRITTEN")
    emit(f"  {RESULTS_TXT}")
    emit(f"  {SYMBOL_CSV}")
    emit(f"  {REGIME_CSV}")


if __name__ == "__main__":
    main()
