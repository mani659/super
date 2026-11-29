#!/usr/bin/env python3
"""
ghost_shadow_resolver.py — W12-T3 offline shadow outcome resolver.
====================================================================
READ-ONLY against live state (reads logs/ghost_shadow_fills.csv + MT5
M1 history). Writes nothing except stdout.

For each shadow row with gate_202 true: walk M1 bars forward up to
240 min from ts_utc; first touch of sl_guarded or tp_1p5R decides,
ties go to SL first (conservative). P&L net of the logged spread,
$ at 0.01 lot (gold: $1 per $1 of price).

Output: n, WR, mean net, bootstrap 95% CI (10,000 resamples, seed 42),
split by logged session.

Assumptions (documented, not hidden):
- tp_1p5R replicates price +/- risk*1.5 with NO stops-level guard
  (watcher-side _set_leg_tp may guard live; resolver uses the CSV value).
- SL/TP touched on bar high/low (wick touch counts).
- Volume fixed 0.01 (LOT_SIZE); spread charged once at entry.

If the MT5 API is unavailable: print instructions for supplying an
M1 CSV export and exit 0 without failing.
  Expected CSV: SYMBOL_M1.csv with columns time,open,high,low,close
  (time format "%Y-%m-%d %H:%M:%S", UTC), then rerun with --m1 SYMBOL_M1.csv.
"""

import argparse
import csv
import os
import random
import statistics
import sys
from datetime import datetime, timedelta, timezone

CSV_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "..", "logs", "ghost_shadow_fills.csv")
HOLD_MIN = 240


def parse_ts(s):
    try:
        return datetime.strptime(s.strip(), "%Y-%m-%d %H:%M:%S").replace(
            tzinfo=timezone.utc)
    except (ValueError, AttributeError):
        return None


def load_rows():
    if not os.path.isfile(CSV_PATH):
        return None
    out = []
    with open(CSV_PATH, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if str(r.get("gate_202", "")).strip().lower() != "true":
                continue
            try:
                out.append({
                    "ts": parse_ts(r["ts_utc"]),
                    "side": (r.get("side") or "").strip().upper(),
                    "entry": float(r["price"]),
                    "sl": float(r["sl_guarded"]),
                    "tp": float(r["tp_1p5R"]),
                    "spread": float(r.get("spread") or 0.0),
                    "session": (r.get("session") or "UNKNOWN").strip() or "UNKNOWN",
                })
            except (ValueError, TypeError, KeyError):
                continue
    return [r for r in out if r["ts"] is not None]


def fetch_m1_mt5(symbol, start, end):
    try:
        import MetaTrader5 as mt5
    except ImportError:
        return None
    try:
        if not mt5.initialize(timeout=10000):
            return None
        if not mt5.symbol_select(symbol, True):
            return None
        rates = mt5.copy_rates_range(symbol, mt5.TIMEFRAME_M1, start, end)
        mt5.shutdown()
    except Exception:
        try:
            mt5.shutdown()
        except Exception:
            pass
        return None
    if rates is None or len(rates) == 0:
        return None
    return [{"t": datetime.fromtimestamp(int(x["time"]), tz=timezone.utc),
             "h": float(x["high"]), "l": float(x["low"]),
             "c": float(x["close"])} for x in rates]


def fetch_m1_csv(path):
    bars = []
    with open(path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            try:
                bars.append({
                    "t": datetime.strptime(r["time"].strip(),
                                           "%Y-%m-%d %H:%M:%S").replace(
                                               tzinfo=timezone.utc),
                    "h": float(r["high"]), "l": float(r["low"]),
                    "c": float(r["close"])})
            except (ValueError, TypeError, KeyError):
                continue
    return sorted(bars, key=lambda b: b["t"])


def resolve(row, bars):
    """First touch of SL or TP within HOLD_MIN; ties -> SL first."""
    is_buy = (row["side"] == "BUY")
    end = row["ts"] + timedelta(minutes=HOLD_MIN)
    for b in bars:
        if b["t"] <= row["ts"] or b["t"] > end:
            continue
        if is_buy:
            hit_sl = b["l"] <= row["sl"]
            hit_tp = b["h"] >= row["tp"]
            if hit_sl:
                return -abs(row["entry"] - row["sl"]), b["t"], "SL"
            if hit_tp:
                return abs(row["tp"] - row["entry"]), b["t"], "TP"
        else:
            hit_sl = b["h"] >= row["sl"]
            hit_tp = b["l"] <= row["tp"]
            if hit_sl:
                return -abs(row["sl"] - row["entry"]), b["t"], "SL"
            if hit_tp:
                return abs(row["entry"] - row["tp"]), b["t"], "TP"
    return 0.0, None, "TIME"


def bootstrap_ci(vals, n=10000, seed=42):
    if len(vals) < 2:
        return (float("nan"), float("nan"))
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(vals) for _ in vals) / len(vals)
                   for _ in range(n))
    return (means[int(0.025 * n)], means[int(0.975 * n)])


def main():
    global CSV_PATH
    ap = argparse.ArgumentParser(description="Resolve ghost shadow fills")
    ap.add_argument("--m1", default=None,
                    help="M1 CSV fallback (see header for format)")
    ap.add_argument("--csv", default=CSV_PATH)
    args = ap.parse_args()

    CSV_PATH = args.csv
    rows = load_rows()
    if not rows:
        print("No gate_202=true rows in %s — nothing to resolve." % CSV_PATH)
        return 0
    print(f"Resolving {len(rows)} gate_202=true shadow fills...")

    sym = "XAUUSDm"  # ghost_sniper SYMBOL; shadow is gold-only
    if args.m1:
        bars = fetch_m1_csv(args.m1)
        src = "csv"
    else:
        t0 = min(r["ts"] for r in rows)
        t1 = max(r["ts"] for r in rows) + timedelta(minutes=HOLD_MIN)
        bars = fetch_m1_mt5(sym, t0, t1)
        src = "mt5"
    if not bars:
        print("MT5 API unavailable and no --m1 given.")
        print("Supply an M1 CSV export and rerun:")
        print("  python research/ghost_shadow_resolver.py --m1 SYMBOL_M1.csv")
        print("Format: time,open,high,low,close ; time '%Y-%m-%d %H:%M:%S' UTC.")
        return 0
    print(f"M1 bars via {src}: {len(bars)}")

    res = []
    for r in rows:
        gross, t_exit, how = resolve(r, bars)
        net = gross - r["spread"]
        res.append({**r, "gross": gross, "net": net, "how": how,
                    "exit": t_exit.strftime("%Y-%m-%d %H:%M")
                    if t_exit else "TIME"})
    nets = [x["net"] for x in res]
    wins = sum(1 for x in nets if x > 0)
    lo, hi = bootstrap_ci(nets)
    print(f"\nALL  n={len(nets)} WR={wins/len(nets)*100:.1f}% "
          f"mean_net=${statistics.mean(nets):+.2f} "
          f"CI95=(${lo:+.2f}, ${hi:+.2f})")
    print(f"exits: {dict(__import__('collections').Counter(x['how'] for x in res))}")
    by_sess = {}
    for x in res:
        by_sess.setdefault(x["session"], []).append(x["net"])
    for s in sorted(by_sess):
        v = by_sess[s]
        w = sum(1 for x in v if x > 0)
        lo_s, hi_s = bootstrap_ci(v)
        print(f"  {s:<10} n={len(v):>3} WR={w/len(v)*100:>5.1f}% "
              f"mean=${statistics.mean(v):+7.2f} CI95=(${lo_s:+.2f}, ${hi_s:+.2f})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
