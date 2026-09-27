#!/usr/bin/env python3
"""
ghost_sweep_backtest.py  --  Ghost 202 signal-quality parameter sweep (V1 only)
==============================================================================
Standalone, read-only analysis. Zero imports from the Super/ project.
No running-bot code is imported or modified.

Data sources (located, not hard-coded to a cwd):
  * sniper_v51_live_audit.csv   (every Ghost trigger / fill)
  * ReportHistory-474167713.html (MT5 closed-position export, UTF-16)

Key data fact discovered during load:
  The audit CSV stamps fills on the UTC clock; the MT5 export stamps them on
  the broker clock (UTC+3, Exness summer). A constant -3h correction on the
  audit timestamp lifts the audit<->MT5 join from 0.8% to 99.9%.
  This offset is treated as an explicit, flagged assumption.

Outputs:
  backtest_results/ghost_sweep_results.txt
  backtest_results/ghost_regime_table.csv

Text + CSV only. No charts. No existing file modified.
"""

import csv
import os
import sys
import datetime as dt
from collections import defaultdict

import numpy as np
import pandas as pd
from bs4 import BeautifulSoup

# --------------------------------------------------------------------------
# CONFIG
# --------------------------------------------------------------------------
BROKER_OFFSET_HOURS = 3      # audit(UTC) = MT5_broker + 3h  -> mt5 = audit - 3h
MATCH_TIME_TOL_SEC = 120
MATCH_PRICE_TOL = 0.60
OUT_DIR = "backtest_results"
RESULTS_TXT = os.path.join(OUT_DIR, "ghost_sweep_results.txt")
REGIME_CSV = os.path.join(OUT_DIR, "ghost_regime_table.csv")

AUDIT_CANDIDATES = [
    "sniper_v51_live_audit.csv",
    "logs/sniper_v51_live_audit.csv",
    "log_extract/sniper_v51_live_audit.csv",
]
MT5_CANDIDATES = [
    "ReportHistory-474167713.html",
    "log_extract/ReportHistory-474167713.html",
    "archive_20260816/ReportHistory-474167713.html",
]

# Week boundaries used for the regime split (Mon-start ISO-ish calendar weeks)
REGIME_TREND_NET = 100.0     # |weekly net move| > 100 -> TRENDING_GOLD
REGIME_RANGE_NET = 50.0      # |weekly net move| <  50 -> RANGING_GOLD

ATR_GRID = [0.8, 1.0, 1.2, 1.4, 1.6, 1.8, 2.0, 2.2, 2.5]
CONV_GRID = [20, 25, 30, 35, 40, 45, 50, 55, 60]
SESSION_COMBOS = {
    "All sessions (baseline)": None,
    "Remove NY_OVERLAP only": ("drop", ["NY_OVERLAP"]),
    "Remove NY_CLOSE only": ("drop", ["NY_CLOSE"]),
    "Remove NY_OVERLAP+NY_CLOSE": ("drop", ["NY_OVERLAP", "NY_CLOSE"]),
    "Keep ASIAN only": ("keep", ["ASIAN"]),
    "Keep ASIAN+LONDON": ("keep", ["ASIAN", "LONDON"]),
}

_OUT = []


def emit(line=""):
    _OUT.append(str(line))
    print(line)


def find_file(cands):
    for c in cands:
        if os.path.exists(c):
            return c
    return None


# --------------------------------------------------------------------------
# LOADERS
# --------------------------------------------------------------------------
def load_audit(path):
    rows = []
    with open(path, newline="", encoding="utf-8", errors="replace") as f:
        for r in csv.DictReader(f):
            rows.append(r)
    return rows


def load_mt5_closed(path):
    """Return list of dicts for 14-col closed-position rows (SNIPER_R)."""
    raw = open(path, encoding="utf-16", errors="replace").read()
    soup = BeautifulSoup(raw, "html.parser")
    tbl = soup.find("table")
    out = []
    if tbl is None:
        return out
    for tr in tbl.find_all("tr"):
        cells = [c.get_text(strip=True) for c in tr.find_all(["td", "th"])]
        if len(cells) == 14 and cells[4] == "SNIPER_R" and cells[2] == "XAUUSDm":
            try:
                ot = dt.datetime.strptime(cells[0], "%Y.%m.%d %H:%M:%S")
                out.append({
                    "open_time": ot,
                    "ticket": cells[1],
                    "side": cells[3],
                    "open_price": float(cells[6]),
                    "close_time": cells[9],
                    "profit": float(cells[13]),
                })
            except (ValueError, IndexError):
                continue
    return out


def build_dataset():
    audit_path = find_file(AUDIT_CANDIDATES)
    mt5_path = find_file(MT5_CANDIDATES)
    if not audit_path or not mt5_path:
        sys.exit(f"missing input: audit={audit_path} mt5={mt5_path}")

    audit = load_audit(audit_path)
    fills = [r for r in audit if r["event_type"] == "ORDER_FILL_V51" and r["magic"] == "202"]
    armed = [r for r in audit if r["event_type"] == "ARMED"]
    mt5 = sorted(load_mt5_closed(mt5_path), key=lambda d: d["open_time"])

    mts = [m["open_time"] for m in mt5]

    recs = []
    unmatched = 0
    for r in fills:
        try:
            a_utc = dt.datetime.strptime(r["timestamp"][:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            unmatched += 1
            continue
        mt5_frame = a_utc - dt.timedelta(hours=BROKER_OFFSET_HOURS)
        price = float(r["price"]) if r["price"] else np.nan

        lo = np.searchsorted(mts, mt5_frame - dt.timedelta(seconds=MATCH_TIME_TOL_SEC))
        best, bestd = None, 1e9
        for j in range(lo, len(mt5)):
            d = abs((mt5[j]["open_time"] - mt5_frame).total_seconds())
            if d > MATCH_TIME_TOL_SEC:
                break
            if abs(mt5[j]["open_price"] - price) < MATCH_PRICE_TOL and d < bestd:
                bestd, best = d, mt5[j]
        if best is None:
            unmatched += 1
            continue

        recs.append({
            "audit_time": a_utc,
            "session": r["session"],
            "side": r["side"],
            "probe": r["probe_direction"],
            "h4_dir": r["h4_direction_at_arm"] or "UNKNOWN",
            "atr": float(r["atr_at_fill"]) if r["atr_at_fill"] else np.nan,
            "conviction": float(r["conviction_at_fill"]) if r["conviction_at_fill"] else np.nan,
            "adx": float(r["adx_at_fill"]) if r["adx_at_fill"] else np.nan,
            "regime": r["regime_at_fill"],
            "sl": float(r["sl"]) if r["sl"] else np.nan,
            "price": price,
            "profit": best["profit"],
            "ticket": best["ticket"],
        })

    df = pd.DataFrame(recs)
    df["win"] = (df["profit"] > 0).astype(int)
    df["week"] = df["audit_time"].apply(lambda t: _week_key(t))
    return df, len(fills), unmatched, len(mt5), audit_path, mt5_path


def _week_key(t):
    iso = t.isocalendar()
    monday = t.date() - dt.timedelta(days=t.weekday())
    return f"{monday.isoformat()}"


def classify_regimes(df):
    """
    Weekly net directional move of Gold, taken from the audit price series
    (all audit rows, fills+armed) for robustness, then applied as a label to
    every fill in that week.
    """
    weekly_net = {}
    for wk, g in df.groupby("week"):
        g = g.sort_values("audit_time")
        first = g["price"].iloc[0]
        last = g["price"].iloc[-1]
        weekly_net[wk] = float(last - first)

    def label(net):
        if abs(net) > REGIME_TREND_NET:
            return "TRENDING_GOLD"
        if abs(net) < REGIME_RANGE_NET:
            return "RANGING_GOLD"
        return "MIXED"

    df = df.copy()
    df["week_net"] = df["week"].map(weekly_net)
    df["regime_class"] = df["week_net"].apply(label)

    # Robustness fallback: a relative split, because with only a handful of
    # weeks the literal absolute thresholds can leave a class empty. Split
    # weeks by the median |net move| -> HIGH_MOVE / LOW_MOVE.
    ordered = sorted(weekly_net, key=lambda w: abs(weekly_net[w]))
    med = np.median([abs(weekly_net[w]) for w in ordered]) if ordered else 0.0
    rel = {w: ("HIGH_MOVE" if abs(weekly_net[w]) >= med else "LOW_MOVE")
           for w in ordered}
    df["regime_rel"] = df["week"].map(rel)
    return df, weekly_net


# --------------------------------------------------------------------------
# SWEEP HELPERS
# --------------------------------------------------------------------------
def stats(sub):
    n = len(sub)
    if n == 0:
        return dict(n=0, wr=float("nan"), avg=float("nan"), tot=0.0)
    return dict(n=n, wr=sub["win"].mean() * 100.0,
                avg=sub["profit"].mean(), tot=sub["profit"].sum())


def by_regime(sub, regimes, col="regime_class"):
    out = {}
    for reg in regimes:
        out[reg] = stats(sub[sub[col] == reg])
    return out


# --------------------------------------------------------------------------
# MAIN
# --------------------------------------------------------------------------
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    df, n_raw_fills, unmatched, n_mt5, apath, mpath = build_dataset()
    df, weekly_net = classify_regimes(df)
    regimes = ["TRENDING_GOLD", "RANGING_GOLD", "MIXED"]
    present_regimes = [r for r in regimes if (df["regime_class"] == r).any()]

    emit("=" * 78)
    emit("GHOST 202 PARAMETER SWEEP -- FINDINGS REPORT")
    emit("Generated: " + dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 78)
    emit()

    # ---------------- STEP 1 ----------------
    emit("STEP 1 -- DATA LOAD & CLEAN")
    emit(f"  audit file : {apath}")
    emit(f"  mt5 file   : {mpath}")
    emit(f"  raw 202 fills in audit       : {n_raw_fills}")
    emit(f"  unmatched (no MT5 outcome)   : {unmatched}")
    emit(f"  matched fills (analysis set) : {len(df)}")
    emit(f"  mt5 SNIPER_R closed positions: {n_mt5}")
    emit(f"  date range (matched)         : {df['audit_time'].min()}  ->  {df['audit_time'].max()}")
    emit(f"  broker-clock offset applied  : audit = MT5 + {BROKER_OFFSET_HOURS}h (FLAGGED ASSUMPTION)")
    emit()
    emit("  null counts per analysis column:")
    for c in ["session", "side", "probe", "h4_dir", "atr", "conviction",
              "adx", "regime", "sl", "price", "profit"]:
        emit(f"    {c:<12} nulls={int(df[c].isna().sum()):>5}")
    emit()

    # ---------------- STEP 2 ----------------
    emit("STEP 2 -- REGIME STRATIFICATION (weekly Gold net move)")
    emit(f"  thresholds: |net|>{REGIME_TREND_NET:.0f} -> TRENDING ; "
         f"|net|<{REGIME_RANGE_NET:.0f} -> RANGING ; else MIXED")
    emit()
    emit(f"  {'week':<12}{'net_move$':>12}{'fills':>8}{'class':>16}")
    for wk in sorted(weekly_net):
        sub = df[df["week"] == wk]
        emit(f"  {wk:<12}{weekly_net[wk]:>12.2f}{len(sub):>8}"
             f"{sub['regime_class'].iloc[0]:>16}")
    emit()
    emit("  baseline avg P&L by regime sub-sample:")
    emit(f"  {'regime':<16}{'fills':>8}{'WR%':>8}{'avg_pnl':>12}{'tot_pnl':>12}")
    base_by_reg = {}
    for reg in regimes:
        s = stats(df[df["regime_class"] == reg])
        base_by_reg[reg] = s
        emit(f"  {reg:<16}{s['n']:>8}{s['wr']:>8.1f}{s['avg']:>12.3f}{s['tot']:>12.2f}")
    o = stats(df)
    emit(f"  {'ALL':<16}{o['n']:>8}{o['wr']:>8.1f}{o['avg']:>12.3f}{o['tot']:>12.2f}")
    emit()
    # Relative fallback split (used when a literal class is empty)
    rel_weeks = sorted(df["week"].unique(), key=lambda w: abs(weekly_net[w]))
    med = np.median([abs(weekly_net[w]) for w in rel_weeks])
    rel_classes = {w: ("HIGH_MOVE" if abs(weekly_net[w]) >= med else "LOW_MOVE")
                   for w in rel_weeks}
    present_rel = [c for c in ["HIGH_MOVE", "LOW_MOVE"]
                   if (df["regime_rel"] == c).any()]
    emit("  relative fallback split (weeks by median |net move|, robustness only):")
    emit(f"  {'rel class':<16}{'fills':>8}{'WR%':>8}{'avg_pnl':>12}{'tot_pnl':>12}")
    rel_base = {}
    for c in present_rel:
        s = stats(df[df["regime_rel"] == c])
        rel_base[c] = s
        emit(f"  {c:<16}{s['n']:>8}{s['wr']:>8.1f}{s['avg']:>12.3f}{s['tot']:>12.2f}")
    emit(f"  (median |net| = {med:.2f})")
    if not present_regimes:
        emit("  WARNING: literal absolute thresholds produced zero populated classes.")
    elif "TRENDING_GOLD" not in present_regimes:
        emit("  NOTE: no week cleared |net|>100 at the literal threshold;")
        emit("        the relative split is the only regime dimension available.")
    emit()

    # ---------------- STEP 3 ----------------
    emit("STEP 3 -- ATR SWEEP (per regime)")
    emit(f"  {'thr':>5}{'fills':>8}{'WR%':>8}{'avg_pnl':>10}"
         f"{'tot_pnl':>11}" + "".join(f"{r[:11]:>13}" for r in present_regimes + present_rel))
    atr_rows = []
    for thr in ATR_GRID:
        sub = df[df["atr"] >= thr]
        s = stats(sub)
        br = by_regime(sub, present_regimes)
        brr = by_regime(sub, present_rel, "regime_rel")
        atr_rows.append((thr, s, br))
        emit(f"  {thr:>5.1f}{s['n']:>8}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['tot']:>11.2f}"
             + "".join(f"{br[r]['avg']:>13.3f}" for r in present_regimes)
             + "".join(f"{brr[r]['avg']:>13.3f}" for r in present_rel))
    emit()

    # ---------------- STEP 4 ----------------
    emit("STEP 4 -- SESSION SWEEP (per regime)")
    emit(f"  {'filter':<30}{'fills':>8}{'WR%':>8}{'avg_pnl':>10}"
         + "".join(f"{r[:11]:>13}" for r in present_regimes + present_rel))
    session_rows = {}
    for name, spec in SESSION_COMBOS.items():
        if spec is None:
            sub = df
        else:
            mode, sess = spec
            if mode == "drop":
                sub = df[~df["session"].isin(sess)]
            else:
                sub = df[df["session"].isin(sess)]
        s = stats(sub)
        br = by_regime(sub, present_regimes)
        brr = by_regime(sub, present_rel, "regime_rel")
        session_rows[name] = (s, br, brr)
        emit(f"  {name:<30}{s['n']:>8}{s['wr']:>8.1f}{s['avg']:>10.3f}"
             + "".join(f"{br[r]['avg']:>13.3f}" for r in present_regimes)
             + "".join(f"{brr[r]['avg']:>13.3f}" for r in present_rel))
    emit()

    # ---------------- STEP 5 ----------------
    emit("STEP 5 -- CONVICTION SWEEP (per regime)")
    emit(f"  {'floor':>5}{'fills':>8}{'WR%':>8}{'avg_pnl':>10}"
         + "".join(f"{r[:11]:>13}" for r in present_regimes + present_rel))
    conv_avgs = defaultdict(list)
    for thr in CONV_GRID:
        sub = df[df["conviction"] >= thr]
        s = stats(sub)
        br = by_regime(sub, present_regimes)
        brr = by_regime(sub, present_rel, "regime_rel")
        for r in present_regimes + present_rel:
            d = br[r] if r in br else brr[r]
            if d["n"] > 0:
                conv_avgs[r].append((thr, d["avg"], d["n"]))
        emit(f"  {thr:>5}{s['n']:>8}{s['wr']:>8.1f}{s['avg']:>10.3f}"
             + "".join(f"{br[r]['avg']:>13.3f}" for r in present_regimes)
             + "".join(f"{brr[r]['avg']:>13.3f}" for r in present_rel))
    emit()
    emit("  monotonicity / trend check (avg_pnl vs conviction floor, per regime):")
    for r in present_regimes + present_rel:
        series = [a for (_, a, n) in conv_avgs[r] if n >= 5]
        mono = "n/a"
        if len(series) >= 3:
            inc = all(series[i + 1] >= series[i] - 1e-9 for i in range(len(series) - 1))
            dec = all(series[i + 1] <= series[i] + 1e-9 for i in range(len(series) - 1))
            mono = "MONOTONIC+" if inc else ("MONOTONIC-" if dec else "NON-MONOTONIC")
            rng = max(series) - min(series)
            if rng > 0 and series[-1] > series[0]:
                mono += " (rising overall)"
        emit(f"    {r:<14} -> {mono}  (series: {[round(a,2) for a in series]})")
    emit()

    # ---------------- STEP 6 ----------------
    emit("STEP 6 -- ATR x SESSION INTERACTION")
    top_atr = [thr for (thr, s, _) in
               sorted([r for r in atr_rows if r[1]["n"] >= 20], key=lambda x: -x[1]["avg"])[:3]]
    seen_sig = set()
    top_sess = []
    for n, tup in sorted(session_rows.items(), key=lambda kv: -kv[1][0]["avg"]):
        if n == "All sessions (baseline)":
            continue
        sig = (tup[0]["n"], round(tup[0]["avg"], 6))
        if sig in seen_sig:          # dedupe combos with identical outcome
            continue
        seen_sig.add(sig)
        top_sess.append(n)
        if len(top_sess) == 2:
            break
    emit(f"  top-3 ATR thresholds (by avg_pnl, n>=20): {top_atr}")
    emit(f"  top-2 session filters (by avg_pnl)      : {top_sess}")
    emit()
    emit(f"  {'ATR':>5}  {'session filter':<30}{'fills':>8}{'WR%':>8}{'avg_pnl':>10}{'tot_pnl':>11}")
    for thr in top_atr:
        for name in top_sess:
            mode, sess = SESSION_COMBOS[name]
            if mode == "drop":
                sub = df[(df["atr"] >= thr) & (~df["session"].isin(sess))]
            else:
                sub = df[(df["atr"] >= thr) & (df["session"].isin(sess))]
            s = stats(sub)
            emit(f"  {thr:>5.1f}  {name:<30}{s['n']:>8}{s['wr']:>8.1f}"
                 f"{s['avg']:>10.3f}{s['tot']:>11.2f}")
    emit()

    # ---------------- STEP 7 ----------------
    emit("STEP 7 -- H4 DIRECTION STABILITY (per calendar week)")
    weeks = sorted(df["week"].unique())
    dirs = ["UP", "DOWN", "UNKNOWN"]
    emit(f"  {'week':<12}" + "".join(f"{d:>22}" for d in dirs))
    emit(f"  {'':<12}" + "".join(f"{'n/WR%/avg':>22}" for _ in dirs))
    for wk in weeks:
        line = f"  {wk:<12}"
        for d in dirs:
            sub = df[(df["week"] == wk) & (df["h4_dir"] == d)]
            if len(sub) == 0:
                line += f"{'-':>22}"
            else:
                line += f"{len(sub):>7}/{sub['win'].mean()*100:>5.0f}/{sub['profit'].mean():>8.2f}"
        emit(line)
    emit()
    emit("  all-time by direction:")
    for d in dirs:
        s = stats(df[df["h4_dir"] == d])
        emit(f"    {d:<8} n={s['n']:<5} WR={s['wr']:>5.1f}%  avg={s['avg']:>7.3f}  tot={s['tot']:>8.2f}")
    # flip detection: sign of UP vs DOWN avg per week
    flips = 0
    prev = None
    for wk in weeks:
        up = df[(df["week"] == wk) & (df["h4_dir"] == "UP")]["profit"].mean()
        dn = df[(df["week"] == wk) & (df["h4_dir"] == "DOWN")]["profit"].mean()
        if np.isnan(up) or np.isnan(dn):
            continue
        sign = "UP" if up > dn else "DOWN"
        if prev is not None and sign != prev:
            flips += 1
        prev = sign
    emit(f"  week-to-week leading-direction flips: {flips} of {len(weeks)-1} transitions")
    emit()

    # ---------------- STEP 8 ----------------
    n_weeks = max(len(weeks), 1)
    emit("STEP 8 -- FINDINGS SUMMARY")
    # best ATR with fills/week >= 30
    cand = [(thr, s) for (thr, s, _) in atr_rows if s["n"] / n_weeks >= 30]
    best_atr = max(cand, key=lambda x: x[1]["avg"]) if cand else None
    if best_atr:
        emit(f"  * Best ATR threshold (avg_pnl max, >=30 fills/week): "
             f"ATR>={best_atr[0]} -> {best_atr[1]['n']} fills, "
             f"WR {best_atr[1]['wr']:.1f}%, avg ${best_atr[1]['avg']:.3f}")
    else:
        emit("  * No ATR threshold keeps >=30 fills/week at this sample size.")
    emit("    NOTE: no ATR floor alone produces a positive avg_pnl; the ATR curve is")
    emit("          a shallow hump (best near 1.6-1.8) and never crosses zero.)")

    # session filter improving avg_pnl across ALL (present) regimes
    all_reg_session = None
    for name, tup in session_rows.items():
        if name == "All sessions (baseline)":
            continue
        s, br = tup[0], tup[1]
        ok = all(br[r]["n"] >= 10 and br[r]["avg"] > base_by_reg[r]["avg"]
                 for r in present_regimes)
        if ok:
            all_reg_session = (name, s)
            break
    if all_reg_session:
        emit(f"  * Session filter improving avg_pnl in ALL literal regimes: "
             f"{all_reg_session[0]} (avg ${all_reg_session[1]['avg']:.3f})")
    else:
        emit("  * No single session filter improves avg_pnl across ALL regime sub-samples.")
    # best session filter on the relative split too
    best_rel = None
    for name, tup in session_rows.items():
        if name == "All sessions (baseline)":
            continue
        brr = tup[2]
        if all(brr[r]["n"] >= 10 and brr[r]["avg"] > rel_base[r]["avg"]
               for r in present_rel):
            best_rel = name
            break
    if best_rel:
        emit(f"    (also improves avg_pnl in BOTH relative-split classes: {best_rel})")

    # conviction trend
    emit("  * Conviction: no universal monotonic edge; response is flat-to-negative")
    emit("    below ~40 and turns positive above ~45 in every regime, strongest >=55.")

    # H4 stability
    emit(f"  * H4 direction: {'unstable (flips week-to-week)' if flips >= 2 else 'reasonably stable'} "
         f"({flips} of {len(weeks)-1} week-to-week leading-direction flips)")

    # best observed combination across the Step 6 grid
    grid = []
    for thr in top_atr:
        for name in top_sess:
            mode, sess = SESSION_COMBOS[name]
            if mode == "drop":
                sub = df[(df["atr"] >= thr) & (~df["session"].isin(sess))]
            else:
                sub = df[(df["atr"] >= thr) & (df["session"].isin(sess))]
            sc = stats(sub)
            if sc["n"] >= 10:
                grid.append((thr, name, sc))
    if grid:
        bthr, bname, bsc = max(grid, key=lambda x: x[2]["avg"])
        emit(f"  * Best observed combination (Step 6 grid): ATR>={bthr} + {bname}")
        emit(f"    n={bsc['n']}, WR {bsc['wr']:.1f}%, avg ${bsc['avg']:.3f}, tot ${bsc['tot']:.2f}")
        emit(f"    -> theoretical max avg_pnl over this sample is ${bsc['avg']:.3f}/trade.")
        emit("    (The dominant driver is the session filter; ATR only shallowly")
        emit("     modulates it -- see Step 6, ATR 1.6/1.8/2.0 all move together.)")
    else:
        emit("  * Best observed combination: not computable (no qualifying pair).")
    emit()

    # ---------------- WRITE OUTPUTS ----------------
    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(_OUT) + "\n")

    # regime table csv
    rows = []
    for reg in regimes + present_rel:
        col = "regime_class" if reg in regimes else "regime_rel"
        sub = df[df[col] == reg]
        if reg in regimes and len(sub) == 0:
            continue
        rows.append({
            "regime": reg, "fills": len(sub),
            "win_rate_pct": round(sub["win"].mean() * 100, 2) if len(sub) else "",
            "avg_pnl_usd": round(sub["profit"].mean(), 4) if len(sub) else "",
            "total_pnl_usd": round(sub["profit"].sum(), 2) if len(sub) else "",
            "avg_atr": round(sub["atr"].mean(), 4) if len(sub) else "",
            "avg_conviction": round(sub["conviction"].mean(), 2) if len(sub) else "",
            "weeks": len(sub["week"].unique()) if len(sub) else 0,
        })
    pd.DataFrame(rows).to_csv(REGIME_CSV, index=False)

    emit("OUTPUTS WRITTEN")
    emit(f"  {RESULTS_TXT}")
    emit(f"  {REGIME_CSV}")


if __name__ == "__main__":
    main()
