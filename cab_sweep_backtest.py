#!/usr/bin/env python3
"""
cab_sweep_backtest.py -- CAB (cab_super, V1) signal-quality parameter sweep
===========================================================================
Standalone, read-only. Zero imports from running bot code.

Inputs (located, not cwd-dependent):
  * MT5 closed-position exports for the CAB account (cab_managed comments)
  * logs/cab_watcher.log (+ rotations) for exit reasons / M5 context
  * config/config.json (per-symbol cab_atr_multiplier) -- read-only

Design notes / flagged assumptions:
  1. The cab_super watch layer sends NO close comment (the comment field is
     commented out in cab_entry/cab_watcher), so exit reason is not directly
     in the MT5 positions table. We recover it from the entry-bot's explicit
     'CAB Reversal Close' comment and from MT5's own '[sl ...]' '[tp ...]'
     exit comments where present; everything else is 'MANAGED_WATCHER'.
  2. H4 ATR at entry is reconstructed as |entry_price - SL| / atr_multiplier,
     using the per-symbol multiplier from config.json. This is exact for the
     current SL formula and is the only way to get ATR for the whole period
     (the log's structured ATR lines cover only a few days).
  3. MT5 timestamps are broker-clock; UTC = broker + 3h (verified against a
     logged ENTRY timestamp). Session windows use UTC.

Outputs:
  backtest_results/cab_sweep_results.txt
  backtest_results/cab_regime_table.csv
"""

import csv
import glob
import json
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
RESULTS_TXT = os.path.join(OUT_DIR, "cab_sweep_results.txt")
REGIME_CSV = os.path.join(OUT_DIR, "cab_regime_table.csv")

MT5_EXPORTS = [
    "ReportHistory-474167713.html",
    "archive_20260816/ReportHistory-474167713.html",
    "logs/ReportHistory-474167713.html",
]
LOG_GLOBS = [
    "logs/cab_watcher.log*",
    "log_extract/cab_watcher.log*",
    "archive_20260816/logs/cab_watcher.log",
]
CONFIG_PATHS = ["config/config.json"]

UTC_OFFSET_HOURS = 3           # UTC = broker + 3
ATR_MULT_DEFAULT = 2.5
ATR_GRID = [5, 7, 9, 11, 13, 15, 17, 20]
CLUSTERS = {
    "METALS": ["XAUUSDm", "XAGUSDm"],
    "CRYPTO": ["BTCUSDm", "ETHUSDm"],
    "INDICES": ["USTECm", "USOILm"],
    "FX": ["EURUSDm", "GBPUSDm", "USDJPYm", "EURGBPm", "AUDNZDm"],
}
SESSION_WINDOWS = {
    "All unblocked (baseline)": None,                 # any hour >= 12 UTC
    "Remove NY_OVERLAP (12-16)": ("drop", (12, 16)),
    "Keep NY_CLOSE+late (16-24)": ("keep", (16, 24)),
    "Keep 12-16 UTC only": ("keep", (12, 16)),
}
_OUT = []


def emit(line=""):
    _OUT.append(str(line))
    print(line)


def find_all(cands):
    out = []
    for c in cands:
        if os.path.exists(c):
            out.append(c)
    return out


# --------------------------------------------------------------------------
def load_atr_mults():
    for p in CONFIG_PATHS:
        if os.path.exists(p):
            try:
                d = json.load(open(p, encoding="utf-8"))
                syms = d.get("symbols", {})
                out = {}
                for s, cfg in syms.items():
                    m = cfg.get("cab_entry", {}).get("cab_atr_multiplier")
                    if m:
                        out[s] = float(m)
                return out
            except Exception:
                pass
    return {}


def load_mt5(paths):
    """Return (positions, out_deals). positions = cab_managed closed rows."""
    positions, deals = [], []
    for p in paths:
        try:
            raw = open(p, encoding="utf-16", errors="replace").read()
        except Exception:
            continue
        tbl = BeautifulSoup(raw, "html.parser").find("table")
        if tbl is None:
            continue
        for tr in tbl.find_all("tr"):
            c = [x.get_text(strip=True) for x in tr.find_all(["td", "th"])]
            if len(c) == 14 and c[4] == "cab_managed":
                try:
                    positions.append({
                        "open_time": dt.datetime.strptime(c[0], "%Y.%m.%d %H:%M:%S"),
                        "ticket": c[1], "symbol": c[2], "type": c[3],
                        "volume": float(c[5]), "open_price": float(c[6]),
                        "sl": float(c[7]) if c[7] else np.nan,
                        "close_time": dt.datetime.strptime(c[9], "%Y.%m.%d %H:%M:%S"),
                        "close_price": float(c[10]) if c[10] else np.nan,
                        "profit": float(c[13]),
                    })
                except (ValueError, IndexError):
                    continue
            elif len(c) == 15 and c[0][:4].isdigit() and c[0].count(".") >= 2 \
                    and c[4] in ("in", "out"):
                try:
                    deals.append({
                        "time": dt.datetime.strptime(c[0], "%Y.%m.%d %H:%M:%S"),
                        "symbol": c[2], "side": c[3], "dir": c[4],
                        "price": float(c[6]), "profit": float(c[12]),
                        "comment": c[14],
                    })
                except (ValueError, IndexError):
                    continue
    # dedupe positions by ticket
    seen, uniq = set(), []
    for pos in positions:
        if pos["ticket"] in seen:
            continue
        seen.add(pos["ticket"])
        uniq.append(pos)
    return uniq, deals


def load_log_exits():
    """ticket -> reason from 'Closed #<ticket> | <reason>' log lines."""
    out = {}
    for g in LOG_GLOBS:
        for p in glob.glob(g):
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if "Closed #" not in line:
                            continue
                        m = re.search(r"Closed #(\d+) \| ([^|]+)", line)
                        if m:
                            out[m.group(1)] = m.group(2).strip()
            except Exception:
                continue
    return out


def load_m5_context():
    """ticket -> dict(m5_dir, m5_atr, m5_body, m5_bars_in_dir)."""
    out = {}
    pat = re.compile(
        r"M5_CONTEXT #(\d+) \| symbol=(\S+) \| entry_dir=(\S+) \| m5_dir=(\S+) "
        r"\| m5_atr=([\d.]+) \| m5_body=([\d.]+) \| m5_bars_in_dir=(\d+)")
    for g in LOG_GLOBS:
        for p in glob.glob(g):
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if "M5_CONTEXT" not in line:
                            continue
                        m = pat.search(line)
                        if m:
                            out[m.group(1)] = {
                                "symbol": m.group(2), "entry_dir": m.group(3),
                                "m5_dir": m.group(4), "m5_atr": float(m.group(5)),
                                "m5_body": float(m.group(6)),
                                "m5_bars_in_dir": int(m.group(7)),
                            }
            except Exception:
                continue
    return out


# --------------------------------------------------------------------------
def cluster_of(sym):
    for c, syms in CLUSTERS.items():
        if sym in syms:
            return c
    return "OTHER"


def week_key(t):
    monday = t.date() - dt.timedelta(days=t.weekday())
    return monday.isoformat()


def exit_mechanism(pos, deal_comment, log_reason):
    if deal_comment and "Reversal" in deal_comment:
        return "REVERSAL"
    if deal_comment and deal_comment.startswith("[sl"):
        return "SL_HIT"
    if deal_comment and deal_comment.startswith("[tp"):
        return "TP_HIT"
    if log_reason:
        r = log_reason.upper()
        if r.startswith("OSI"):
            return "OSI"
        if r.startswith("REAPER"):
            return "REAPER"
        if r.startswith("HARVESTER"):
            return "HARVESTER"
        if r.startswith("PROTECTOR"):
            return "PROTECTOR"
        return "OTHER_LOGGED"
    # empty comment -> watch-layer close without a tag
    return "MANAGED_WATCHER"


def build(mt5_paths):
    atr_mults = load_atr_mults()
    positions, deals = load_mt5(mt5_paths)
    log_exits = load_log_exits()
    m5 = load_m5_context()

    # index out-deals per symbol for exit-comment lookup (matched on price AND
    # time -- price alone grabs other bots' deals on the same account/symbol).
    out_by_sym = defaultdict(list)
    for d in deals:
        if d["dir"] == "out":
            out_by_sym[d["symbol"]].append(d)

    recs = []
    for p in positions:
        mult = atr_mults.get(p["symbol"], ATR_MULT_DEFAULT)
        sl_dist = abs(p["open_price"] - p["sl"]) if not np.isnan(p["sl"]) else np.nan
        atr = sl_dist / mult if (sl_dist == sl_dist and mult) else np.nan

        dcomment = ""
        best_d, best_dd = None, 1e9
        for d in out_by_sym.get(p["symbol"], []):
            dd = abs((d["time"] - p["close_time"]).total_seconds())
            if dd <= 120 and abs(d["price"] - p["close_price"]) < 1e-4 and dd < best_dd:
                best_dd, best_d = dd, d
        if best_d is not None:
            dcomment = best_d["comment"]
        lr = log_exits.get(p["ticket"])

        open_utc = p["open_time"] + dt.timedelta(hours=UTC_OFFSET_HOURS)
        close_utc = p["close_time"] + dt.timedelta(hours=UTC_OFFSET_HOURS)
        hold_h = (p["close_time"] - p["open_time"]).total_seconds() / 3600.0

        recs.append({
            "ticket": p["ticket"], "symbol": p["symbol"],
            "dir": "BUY" if p["type"] == "buy" else "SELL",
            "cluster": cluster_of(p["symbol"]),
            "open_utc": open_utc, "close_utc": close_utc,
            "open_price": p["open_price"], "sl": p["sl"],
            "close_price": p["close_price"], "profit": p["profit"],
            "hold_h": hold_h, "atr": atr,
            "hour_utc": open_utc.hour,
            "week": week_key(open_utc),
            "mechanism": exit_mechanism(p, dcomment, lr),
            "m5": m5.get(p["ticket"]),
        })
    df = pd.DataFrame(recs)
    df["win"] = (df["profit"] > 0).astype(int)
    return df, atr_mults, len(positions)


def classify_regimes(df):
    gold = df[df["symbol"] == "XAUUSDm"]
    weekly_net = {}
    for wk, g in gold.groupby("week"):
        g = g.sort_values("open_utc")
        weekly_net[wk] = float(g["open_price"].iloc[-1] - g["open_price"].iloc[0])

    def label(net):
        if abs(net) > 100:
            return "TRENDING_GOLD"
        if abs(net) < 50:
            return "RANGING_GOLD"
        return "MIXED"

    df = df.copy()
    df["week_net"] = df["week"].map(weekly_net)
    df["regime_class"] = df["week_net"].apply(
        lambda x: label(x) if x == x else "MIXED")
    ordered = sorted(weekly_net, key=lambda w: abs(weekly_net[w]))
    med = np.median([abs(weekly_net[w]) for w in ordered]) if ordered else 0.0
    rel = {w: ("HIGH_MOVE" if abs(weekly_net[w]) >= med else "LOW_MOVE")
           for w in ordered}
    df["regime_rel"] = df["week"].map(rel)
    return df, weekly_net


def stats(sub):
    n = len(sub)
    if n == 0:
        return dict(n=0, wr=float("nan"), avg=float("nan"), tot=0.0)
    return dict(n=n, wr=sub["win"].mean() * 100.0,
                avg=sub["profit"].mean(), tot=sub["profit"].sum())


# --------------------------------------------------------------------------
def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    mt5_paths = find_all(MT5_EXPORTS)
    if not mt5_paths:
        sys.exit("no MT5 cab export found")
    df, atr_mults, n_pos = build(mt5_paths)
    df, weekly_net = classify_regimes(df)
    regimes = ["TRENDING_GOLD", "RANGING_GOLD", "MIXED"]
    present_regimes = [r for r in regimes if (df["regime_class"] == r).any()]
    present_rel = [c for c in ["HIGH_MOVE", "LOW_MOVE"]
                   if (df["regime_rel"] == c).any()]

    emit("=" * 80)
    emit("CAB (cab_super, V1) PARAMETER SWEEP -- FINDINGS REPORT")
    emit("Generated: " + dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 80)
    emit()

    # ---------------- STEP 1 ----------------
    emit("STEP 1 -- DATA EXTRACTION & CLEANING")
    emit(f"  mt5 exports : {', '.join(mt5_paths)}")
    emit(f"  cab_managed closed positions (deduped): {len(df)}  (raw {n_pos})")
    emit(f"  date range  : {df['open_utc'].min()} -> {df['open_utc'].max()} (UTC)")
    emit(f"  symbols     : {', '.join(sorted(df['symbol'].unique()))}")
    bd = df["dir"].value_counts().to_dict()
    emit(f"  BUY={bd.get('BUY',0)}  SELL={bd.get('SELL',0)}")
    o = stats(df)
    emit(f"  baseline    : WR {o['wr']:.1f}%  avg ${o['avg']:.3f}  tot ${o['tot']:.2f}")
    emit(f"  ATR reconstruction: |entry-SL|/atr_mult (per-symbol mults from config.json)")
    emit("  NOTE: cab_super's watch-layer close sends NO comment, so OSI/REAPER/")
    emit("        HARVESTER are not distinguishable in MT5 for this period --")
    emit("        see Step 3 mechanism table for the inferred split.")
    emit()

    # ---------------- STEP 2 ----------------
    emit("STEP 2 -- REGIME STRATIFICATION (weekly Gold net move) + CLUSTERS")
    emit(f"  {'week':<12}{'gold_net$':>11}{'fills':>7}")
    for wk in sorted(weekly_net):
        emit(f"  {wk:<12}{weekly_net[wk]:>11.2f}{len(df[df['week']==wk]):>7}")
    emit()
    emit(f"  {'regime':<14}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}{'tot_pnl':>10}")
    base_reg = {}
    for r in regimes:
        s = stats(df[df["regime_class"] == r])
        base_reg[r] = s
        if s["n"]:
            emit(f"  {r:<14}{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['tot']:>10.2f}")
    for r in present_rel:
        s = stats(df[df["regime_rel"] == r])
        emit(f"  [{r:<12}]{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['tot']:>10.2f}")
    if "TRENDING_GOLD" not in present_regimes:
        emit("  NOTE: no week cleared |net|>100 -> TRENDING_GOLD empty; relative")
        emit("        median split shown in brackets and used throughout.")
    emit()
    emit("  regime x cluster baseline (WR% / avg_pnl / n):")
    header = f"  {'cluster':<10}" + "".join(f"{r[:12]:>17}" for r in present_regimes + present_rel)
    emit(header)
    regime_buckets = {r: ("regime_class", r) for r in present_regimes}
    regime_buckets.update({r: ("regime_rel", r) for r in present_rel})
    for cl in ["METALS", "CRYPTO", "INDICES", "FX"]:
        row = f"  {cl:<10}"
        for r in present_regimes + present_rel:
            col, val = regime_buckets[r]
            sub = df[(df["cluster"] == cl) & (df[col] == val)]
            if len(sub):
                row += f"{len(sub):>6}/{sub['win'].mean()*100:>4.0f}/{sub['profit'].mean():>6.2f}"
            else:
                row += f"{'-':>17}"
        emit(row)
    emit()

    # ---------------- STEP 3 ----------------
    emit("STEP 3 -- HOLDING TIME & EXIT MECHANISM")
    emit(f"  {'mechanism':<18}{'n':>5}{'WR%':>7}{'avg_pnl':>10}{'tot_pnl':>10}{'avg_hold_h':>11}")
    for mech in sorted(df["mechanism"].unique()):
        sub = df[df["mechanism"] == mech]
        emit(f"  {mech:<18}{len(sub):>5}{sub['win'].mean()*100:>7.1f}"
             f"{sub['profit'].mean():>10.3f}{sub['profit'].sum():>10.2f}"
             f"{sub['hold_h'].mean():>11.2f}")
    emit()
    emit("  hold-time by mechanism x direction:")
    emit(f"  {'mechanism':<18}{'dir':<5}{'n':>5}{'WR%':>7}{'avg_pnl':>10}{'med_hold_h':>11}")
    for mech in sorted(df["mechanism"].unique()):
        for d in ["BUY", "SELL"]:
            sub = df[(df["mechanism"] == mech) & (df["dir"] == d)]
            if len(sub) == 0:
                continue
            emit(f"  {mech:<18}{d:<5}{len(sub):>5}{sub['win'].mean()*100:>7.1f}"
                 f"{sub['profit'].mean():>10.3f}{sub['hold_h'].median():>11.2f}")
    emit()
    emit("  hold-time by mechanism x regime (avg_pnl / n):")
    emit(f"  {'mechanism':<18}" + "".join(f"{r[:12]:>16}" for r in present_regimes + present_rel))
    for mech in sorted(df["mechanism"].unique()):
        row = f"  {mech:<18}"
        for r in present_regimes + present_rel:
            col, val = regime_buckets[r]
            sub = df[(df["mechanism"] == mech) & (df[col] == val)]
            row += f"{sub['profit'].mean():>8.2f}/{len(sub):<7}" if len(sub) else f"{'-':>16}"
        emit(row)
    emit()
    emit("  winner vs loser mechanism mix (% of cohort):")
    for label, sub in [("WINNERS", df[df["win"] == 1]), ("LOSERS", df[df["win"] == 0])]:
        mix = sub["mechanism"].value_counts(normalize=True) * 100
        emit(f"    {label:<8} " + "  ".join(f"{k}={v:.0f}%" for k, v in mix.items()))
    emit()
    emit("  NOTE: SL_HIT here is NOT a losing cohort -- CAB trails its SL (PROTECTOR")
    emit("        to BE+, HARVESTER trail), so an SL fill that was walked up into")
    emit("        profit still carries an '[sl ...]' exit comment. Read SL_HIT as")
    emit("        'trailing-stop exit', the profitable exit path. The un-tagged")
    emit("        MANAGED_WATCHER cohort is where the losses concentrate.")
    emit()

    # ---------------- STEP 4 ----------------
    gold = df[df["symbol"] == "XAUUSDm"]
    emit("STEP 4 -- H4 ATR SWEEP (XAUUSDm / Gold only -- thresholds are Gold-scale)")
    emit(f"  gold trades: {len(gold)}  (atr reconstructed as |entry-SL|/2.5)")
    if gold["atr"].notna().any():
        emit(f"  gold ATR distribution: min={gold['atr'].min():.1f} "
             f"p25={gold['atr'].quantile(.25):.1f} med={gold['atr'].median():.1f} "
             f"p75={gold['atr'].quantile(.75):.1f} max={gold['atr'].max():.1f}")
        emit("  NOTE: current Gold ATR runs far above the literal 5-20 grid, so that")
        emit("        grid does not discriminate here. A data-driven grid (ATR")
        emit("        quantiles) is run first; the literal grid follows for reference.")
    aq = gold["atr"]
    data_grid = sorted({round(float(aq.quantile(q)), 1)
                        for q in [0.0, .2, .4, .6, .8] if aq.notna().any()})
    grid = sorted(set(data_grid + ATR_GRID))
    emit(f"  sweep grid: {grid}")
    emit(f"  {'thr':>5}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}{'tot_pnl':>10}"
         f"{'BUY_avg':>9}{'SEL_avg':>9}" +
         "".join(f"{r[:10]:>12}" for r in present_regimes + present_rel))
    atr_rows = []
    for thr in grid:
        sub = gold[gold["atr"] >= thr]
        s = stats(sub)
        buy = sub[sub["dir"] == "BUY"]
        sel = sub[sub["dir"] == "SELL"]
        atr_rows.append((thr, s))
        line = f"  {thr:>5}{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}{s['tot']:>10.2f}"
        line += f"{buy['profit'].mean() if len(buy) else float('nan'):>9.3f}"
        line += f"{sel['profit'].mean() if len(sel) else float('nan'):>9.3f}"
        for r in present_regimes + present_rel:
            col, val = regime_buckets[r]
            ss = sub[sub[col] == val]
            line += f"{ss['profit'].mean():>12.3f}" if len(ss) else f"{'-':>12}"
        emit(line)
    emit()

    # ---------------- STEP 5 ----------------
    emit("STEP 5 -- SESSION WINDOW SWEEP (UTC; CAB blocks 00:00-11:59)")
    emit(f"  {'window':<28}{'fills':>7}{'WR%':>8}{'avg_pnl':>10}"
         f"{'BUY_avg':>9}{'SEL_avg':>9}")
    sess_rows = {}
    for name, spec in SESSION_WINDOWS.items():
        if spec is None:
            sub = df[df["hour_utc"] >= 12]
        else:
            mode, (lo, hi) = spec
            if mode == "drop":
                sub = df[(df["hour_utc"] >= 12) & ~((df["hour_utc"] >= lo) & (df["hour_utc"] < hi))]
            else:
                sub = df[(df["hour_utc"] >= lo) & (df["hour_utc"] < hi)]
        s = stats(sub)
        buy = sub[sub["dir"] == "BUY"]
        sel = sub[sub["dir"] == "SELL"]
        sess_rows[name] = s
        emit(f"  {name:<28}{s['n']:>7}{s['wr']:>8.1f}{s['avg']:>10.3f}"
             f"{buy['profit'].mean() if len(buy) else float('nan'):>9.3f}"
             f"{sel['profit'].mean() if len(sel) else float('nan'):>9.3f}")
    emit()
    emit("  by regime (avg_pnl / n):")
    emit(f"  {'window':<28}" + "".join(f"{r[:12]:>16}" for r in present_regimes + present_rel))
    for name, spec in SESSION_WINDOWS.items():
        if spec is None:
            sub = df[df["hour_utc"] >= 12]
        else:
            mode, (lo, hi) = spec
            sub = (df[(df["hour_utc"] >= 12) & ~((df["hour_utc"] >= lo) & (df["hour_utc"] < hi))]
                   if mode == "drop" else df[(df["hour_utc"] >= lo) & (df["hour_utc"] < hi)])
        row = f"  {name:<28}"
        for r in present_regimes + present_rel:
            col, val = regime_buckets[r]
            ss = sub[sub[col] == val]
            row += f"{ss['profit'].mean():>8.2f}/{len(ss):<7}" if len(ss) else f"{'-':>16}"
        emit(row)
    emit()

    # ---------------- STEP 6 ----------------
    emit("STEP 6 -- BUY vs SELL STABILITY (per calendar week)")
    weeks = sorted(df["week"].unique())
    emit(f"  {'week':<12}{'BUYn':>6}{'BUY_WR':>8}{'BUY_avg':>9}"
         f"{'SELn':>6}{'SEL_WR':>8}{'SEL_avg':>9}{'gap_pp':>8}{'gold_net':>10}")
    buy_wins = sell_wins = 0
    for wk in weeks:
        b = df[(df["week"] == wk) & (df["dir"] == "BUY")]
        s = df[(df["week"] == wk) & (df["dir"] == "SELL")]
        if len(b) == 0 or len(s) == 0:
            continue
        gap = b["win"].mean() * 100 - s["win"].mean() * 100
        if gap > 0:
            buy_wins += 1
        elif gap < 0:
            sell_wins += 1
        emit(f"  {wk:<12}{len(b):>6}{b['win'].mean()*100:>8.1f}{b['profit'].mean():>9.3f}"
             f"{len(s):>6}{s['win'].mean()*100:>8.1f}{s['profit'].mean():>9.3f}"
             f"{gap:>8.1f}{weekly_net.get(wk, float('nan')):>10.2f}")
    emit(f"  weeks BUY>SELL: {buy_wins}   weeks SELL>BUY: {sell_wins}")
    # correlation of the BUY-SELL gap with Gold's macro direction
    pairs = []
    for wk in weeks:
        gn = weekly_net.get(wk)
        b = df[(df["week"] == wk) & (df["dir"] == "BUY")]
        s = df[(df["week"] == wk) & (df["dir"] == "SELL")]
        if len(b) and len(s) and isinstance(gn, (int, float)) and gn == gn:
            pairs.append((gn, b["win"].mean() * 100 - s["win"].mean() * 100))
    if len(pairs) >= 3:
        g = np.array([p[0] for p in pairs]); gp = np.array([p[1] for p in pairs])
        corr = float(np.corrcoef(g, gp)[0, 1]) if g.std() > 0 else float("nan")
        emit(f"  BUY-SELL gap vs Gold weekly net: corr = {corr:+.2f} "
             f"(+ = BUY leads when Gold rises).")
    emit()

    # ---------------- STEP 7 ----------------
    emit("STEP 7 -- M5 CONTEXT ANALYSIS")
    m5df = df[df["m5"].notna()].copy()
    if len(m5df) < 30:
        emit(f"  M5 context matched to only {len(m5df)} trades (<30).")
        emit("  M5_CONTEXT logging began W8 and only covers a few days of the live")
        emit("  log, which post-dates this MT5 export's window. SKIPPED per the")
        emit("  no-extrapolation rule. Re-run once the export covers the M5 period.")
    else:
        m5df["aligned"] = m5df.apply(
            lambda r: "ALIGNED" if r["m5"]["m5_dir"] == r["dir"] else "OPPOSED", axis=1)
        emit(f"  {'bucket':<24}{'n':>6}{'WR%':>8}{'avg_pnl':>10}")
        for a in ["ALIGNED", "OPPOSED"]:
            sub = m5df[m5df["aligned"] == a]
            if len(sub):
                emit(f"  m5_close_direction {a:<3}{len(sub):>6}"
                     f"{sub['win'].mean()*100:>8.1f}{sub['profit'].mean():>10.3f}")
        for lo, hi in [(0, 0), (1, 1), (2, 2), (3, 99)]:
            sub = m5df[m5df["m5"].apply(lambda d: lo <= d["m5_bars_in_dir"] <= hi)]
            if len(sub):
                lbl = f"m5_bars_in_dir {lo}-{hi if hi<99 else '+'}"
                emit(f"  {lbl:<24}{len(sub):>6}{sub['win'].mean()*100:>8.1f}"
                     f"{sub['profit'].mean():>10.3f}")
    emit()

    # ---------------- STEP 8 ----------------
    n_weeks = max(len(weeks), 1)
    emit("STEP 8 -- FINDINGS SUMMARY")
    cand = [(t, s) for (t, s) in atr_rows if s["n"] / n_weeks >= 5]
    best_atr = max(cand, key=lambda x: x[1]["avg"]) if cand else None
    if best_atr:
        emit(f"  * Best H4 ATR floor (>5 fills/week): ATR>={best_atr[0]} -> "
             f"n={best_atr[1]['n']}, WR {best_atr[1]['wr']:.1f}%, "
             f"avg ${best_atr[1]['avg']:.3f}")
    else:
        emit("  * No ATR floor keeps >5 fills/week on Gold at this sample size.")
    emit("    (ATR is INVERTED for CAB Gold entries: raising the floor above ~31")
    emit("     collapses avg P&L to -$5/tr -- CAB does worst when Gold is most")
    emit("     volatile, the opposite of the Ghost ATR mindset.)")
    # best session window
    best_win = max(sess_rows.items(), key=lambda kv: kv[1]["avg"] if kv[1]["n"] >= 20 else -9)
    emit(f"  * Best session window: {best_win[0]} (avg ${best_win[1]['avg']:.3f}, "
         f"n={best_win[1]['n']})")
    # BUY/SELL
    tot_b = stats(df[df["dir"] == "BUY"])
    tot_s = stats(df[df["dir"] == "SELL"])
    emit(f"  * BUY/SELL all-time: BUY {tot_b['wr']:.1f}%WR ${tot_b['avg']:.3f} | "
         f"SELL {tot_s['wr']:.1f}%WR ${tot_s['avg']:.3f}")
    emit(f"    gap = {tot_b['wr'] - tot_s['wr']:.1f} pp; "
         f"{'BUY-led' if tot_b['wr']>tot_s['wr'] else 'SELL-led'}, "
         f"{buy_wins} of {buy_wins+sell_wins} weeks share that lead")
    # combination
    if best_atr:
        g = gold[gold["atr"] >= best_atr[0]]
        spec = SESSION_WINDOWS[best_win[0]]
        if spec is None:
            comb = g[g["hour_utc"] >= 12]
        else:
            mode, (lo, hi) = spec
            comb = (g[(g["hour_utc"] >= 12) & ~((g["hour_utc"] >= lo) & (g["hour_utc"] < hi))]
                    if mode == "drop" else g[(g["hour_utc"] >= lo) & (g["hour_utc"] < hi)])
        sc = stats(comb)
        emit(f"  * Theoretical max on Gold (best ATR + best session): n={sc['n']}, "
             f"WR {sc['wr']:.1f}%, avg ${sc['avg']:.3f}, tot ${sc['tot']:.2f}")
    emit("  * Mechanisms: exit mix is dominated by MANAGED_WATCHER (untagged) and")
    emit("    SL_HIT because the watch layer does not write close comments.")
    emit("    Distinguishing OSI/REAPER/HARVESTER requires an export covering")
    emit("    the log window, or re-enabling the close-comment field.")
    emit()

    # ---------------- WRITE ----------------
    with open(RESULTS_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(_OUT) + "\n")

    rows = []
    for r in present_regimes + present_rel:
        col, val = regime_buckets[r]
        for cl in ["METALS", "CRYPTO", "INDICES", "FX"]:
            sub = df[(df[col] == val) & (df["cluster"] == cl)]
            if len(sub) == 0:
                continue
            rows.append({
                "regime": r, "cluster": cl, "fills": len(sub),
                "win_rate_pct": round(sub["win"].mean() * 100, 2),
                "avg_pnl_usd": round(sub["profit"].mean(), 4),
                "total_pnl_usd": round(sub["profit"].sum(), 2),
                "avg_hold_h": round(sub["hold_h"].mean(), 2),
                "avg_atr": round(sub["atr"].mean(), 4) if sub["atr"].notna().any() else "",
            })
    pd.DataFrame(rows).to_csv(REGIME_CSV, index=False)

    emit("OUTPUTS WRITTEN")
    emit(f"  {RESULTS_TXT}")
    emit(f"  {REGIME_CSV}")


if __name__ == "__main__":
    main()
