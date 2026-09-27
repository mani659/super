"""
SuperTrend Weekly Symbol Monitor (Gate 5 evaluation)
=====================================================
Standalone monitoring script. Zero connection to running bot code.
Read-only on all files. No imports from the Super/ project modules.

Purpose: per-symbol SuperTrend performance table for Gate 5 evaluation
after the decaying_tolerance_bars fix (1 -> 3, Sep 23 2026).

Run once per week, Friday after market close.

Output: research/st_weekly_monitor_YYYYMMDD.txt  (YYYYMMDD = WEEK_END)
        research/st_gate5_scorecard.csv           (appended, history kept)
"""

import os
import re
import csv
import glob
import json
import datetime as dt
import statistics

# ── PARAMETERS (edit at top of script) ──────────────────────────────────────
WEEK_START = "2026-09-22"   # Monday of current week
WEEK_END   = "2026-09-26"   # Friday of current week
ST_MAGICS  = [101234, 201567, 301890, 401213,
              402213, 403213, 404213, 405213,
              406213, 407213, 408213]

EXIT_FIX_DATE = dt.date(2026, 9, 23)  # decaying_tolerance 1 -> 3 live
CLEAN_DATA_START = dt.date(2026, 8, 17)

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_JSON = os.path.join(SCRIPT_DIR, "config", "config.json")
MATRIX_CSV = os.path.join(SCRIPT_DIR, "backtest_results",
                          "supertrend_symbol_matrix.csv")
LOG_DIR = os.path.join(SCRIPT_DIR, "logs")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
HTML_EXPORT = os.path.join(SCRIPT_DIR, "ReportHistory-474167713.html")

V1_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
MT5_CONNECT_TIMEOUT = 15000


def parse_log_ts(s):
    try:
        return dt.datetime.strptime(s.strip(), "%Y-%m-%d %H:%M:%S,%f")
    except ValueError:
        return None


# ── STEP 1: load week's closed positions ────────────────────────────────────

def load_magic_symbol_map():
    """magic -> symbol from config.json, plus USTECm fallback."""
    mapping = {}
    try:
        with open(CONFIG_JSON, encoding="utf-8") as f:
            cfg = json.load(f)
        for sym, sym_cfg in cfg.get("symbols", {}).items():
            magic = sym_cfg.get("magic_number")
            if magic:
                mapping[int(magic)] = sym
    except Exception:
        pass
    mapping.setdefault(404213, "USTECm")
    return mapping


def step1_mt5_positions(week_start, week_end_excl):
    """Fetch closed ST positions via MT5 API. Returns (positions, equity, err)."""
    try:
        import MetaTrader5 as mt5
    except ImportError:
        return None, None, "MetaTrader5 package not installed"
    if not mt5.initialize(path=V1_TERMINAL, timeout=MT5_CONNECT_TIMEOUT):
        return None, None, "MT5 initialize failed"
    try:
        info = mt5.account_info()
        equity = round(float(info.equity), 2) if info else None
        deals = mt5.history_deals_get(week_start, week_end_excl)
        mt5.shutdown()
        if not deals:
            return [], equity, None
        entries, exits = {}, []
        for d in deals:
            if d.magic not in ST_MAGICS:
                continue
            if d.entry == 0:  # DEAL_ENTRY_IN
                entries[d.position_id] = {
                    "open_time": dt.datetime.fromtimestamp(int(d.time)),
                    "type": int(d.type),  # 0 = BUY, 1 = SELL
                    "symbol": d.symbol,
                    "magic": int(d.magic),
                }
            elif d.entry == 1:  # DEAL_ENTRY_OUT
                exits.append({
                    "position_id": d.position_id,
                    "close_time": dt.datetime.fromtimestamp(int(d.time)),
                    "profit": float(d.profit),
                })
        positions = []
        for ex in exits:
            entry = entries.get(ex["position_id"])
            if entry is None:
                continue
            hold = (ex["close_time"] - entry["open_time"]).total_seconds() / 60.0
            positions.append({
                "symbol": entry["symbol"],
                "magic": entry["magic"],
                "direction": "BUY" if entry["type"] == 0 else "SELL",
                "open_time": entry["open_time"],
                "close_time": ex["close_time"],
                "profit": ex["profit"],
                "hold_minutes": round(hold, 1),
            })
        return positions, equity, None
    except Exception as e:
        try:
            mt5.shutdown()
        except Exception:
            pass
        return None, None, "MT5 error: %s" % str(e)


def step1_html_fallback(week_start, week_end_excl):
    """Best-effort fallback: SuperTrend rows from HTML export."""
    try:
        with open(HTML_EXPORT, encoding="utf-16") as f:
            content = f.read()
    except Exception as e:
        return None, "HTML fallback unreadable: %s" % e
    positions = []
    for row in re.findall(r"<tr[^>]*>(.*?)</tr>", content, re.DOTALL):
        if "SuperTrend" not in row or "<td" not in row:
            continue
        cells = [c.strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.DOTALL)]
        if len(cells) < 14:
            continue
        try:
            open_time = dt.datetime.strptime(cells[0].strip(), "%Y.%m.%d %H:%M:%S")
            close_time = dt.datetime.strptime(cells[9].strip(), "%Y.%m.%d %H:%M:%S")
        except (ValueError, IndexError):
            continue
        if not (week_start <= open_time < week_end_excl):
            continue
        try:
            profit = float(cells[13].strip())
        except (ValueError, IndexError):
            continue
        hold = (close_time - open_time).total_seconds() / 60.0
        positions.append({
            "symbol": cells[2].strip(),
            "magic": None,
            "direction": cells[3].strip().upper(),
            "open_time": open_time,
            "close_time": close_time,
            "profit": profit,
            "hold_minutes": round(hold, 1),
        })
    return positions, None


# ── STEP 3: exit reasons from logs ──────────────────────────────────────────

def step3_exit_reasons(week_start, week_end_excl):
    """Per-symbol Counter of exit reasons from CLOSED log lines in week."""
    per_symbol = {}
    for path in glob.glob(os.path.join(LOG_DIR, "supertrend_*.log")):
        base = os.path.basename(path)
        if base == "supertrend_runner.log":
            continue
        m = re.match(r"supertrend_(.+)\.log", base)
        if not m:
            continue
        symbol = m.group(1)
        try:
            f = open(path, encoding="utf-8", errors="replace")
        except Exception:
            continue
        with f:
            for line in f:
                mc = re.search(r"CLOSED #\d+ \| ([^|]+)", line)
                if not mc:
                    continue
                ts = parse_log_ts(line[:23])
                if ts is None or not (week_start <= ts < week_end_excl):
                    continue
                reason = mc.group(1).strip().split("|")[0].split(":")[0].strip()
                per_symbol.setdefault(symbol, {})
                per_symbol[symbol][reason] = per_symbol[symbol].get(reason, 0) + 1
    return per_symbol


# ── STEP 4: scorecard ───────────────────────────────────────────────────────

SCORECARD_FIELDS = ["symbol", "week", "trades", "win_rate_pct", "avg_pnl_usd",
                    "total_pnl_usd", "positive_weeks", "negative_weeks",
                    "postfix_negative_weeks", "all_time_avg_pnl",
                    "current_verdict"]


def load_matrix_weeks():
    """symbol -> list of {week(date), avg_pnl, total, trades}."""
    out = {}
    try:
        with open(MATRIX_CSV, encoding="utf-8") as f:
            for r in csv.DictReader(f):
                try:
                    wk = dt.datetime.strptime(r["week"].strip(), "%Y-%m-%d").date()
                    avg = float(r["avg_pnl_usd"])
                    tot = float(r["total_pnl_usd"])
                    n = int(float(r["trades"]))
                except (ValueError, TypeError, KeyError):
                    continue
                out.setdefault(r["symbol"].strip(), []).append(
                    {"week": wk, "avg": avg, "total": tot, "trades": n})
    except Exception:
        pass
    return out


def load_scorecard_rows(path):
    rows = []
    if os.path.exists(path):
        try:
            with open(path, encoding="utf-8") as f:
                for r in csv.DictReader(f):
                    try:
                        r["week"] = dt.datetime.strptime(
                            r["week"].strip(), "%Y-%m-%d").date()
                        r["avg_pnl_usd"] = float(r["avg_pnl_usd"])
                        r["total_pnl_usd"] = float(r["total_pnl_usd"])
                        r["trades"] = int(float(r["trades"]))
                    except (ValueError, TypeError, KeyError):
                        continue
                    rows.append(r)
        except Exception:
            pass
    return rows


def compute_verdict(week_avgs):
    """week_avgs: list of (week_date, avg_pnl, trades). Returns dict."""
    active = [(w, a) for (w, a, n) in week_avgs if n >= 1]
    pos = sum(1 for (_, a) in active if a > 0)
    neg = sum(1 for (_, a) in active if a < 0)
    postfix_neg = sum(1 for (w, a) in active
                      if a < 0 and w > EXIT_FIX_DATE)
    if active:
        tot_pnl = sum(a * n for (_, a, n) in week_avgs if n >= 1)
        tot_n = sum(n for (_, _, n) in week_avgs if n >= 1)
        all_avg = tot_pnl / tot_n if tot_n else 0.0
    else:
        all_avg = 0.0
    if pos >= 4 and all_avg > 0:
        verdict = "LOCK"
    elif neg >= 3 and postfix_neg >= 2:
        verdict = "DISABLE"
    elif pos > neg:
        verdict = "LEAN_POSITIVE"
    else:
        verdict = "WATCH"
    return {"positive_weeks": pos, "negative_weeks": neg,
            "postfix_negative_weeks": postfix_neg,
            "all_time_avg_pnl": round(all_avg, 4),
            "current_verdict": verdict}


# ── MAIN ────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    week_start = dt.datetime.strptime(WEEK_START, "%Y-%m-%d")
    week_end = dt.datetime.strptime(WEEK_END, "%Y-%m-%d")
    week_end_excl = week_end + dt.timedelta(days=1)
    week_label = week_start.date().isoformat()
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    # ── STEP 1 ──
    positions, equity, err = step1_mt5_positions(week_start, week_end_excl)
    source = "MT5 API"
    if err:
        emit("MT5 API unavailable (%s) — trying HTML fallback" % err)
        positions, herr = step1_html_fallback(week_start, week_end_excl)
        source = "HTML export (fallback)"
        if positions is None:
            emit("HTML fallback failed (%s)" % herr)
            positions = []
        equity = None
    positions = positions or []
    emit("Week positions loaded via %s: %d closed" % (source, len(positions)))

    # ── STEP 2 ──
    by_sym = {}
    for p in positions:
        by_sym.setdefault(p["symbol"], []).append(p)

    def sym_stats(rows):
        n = len(rows)
        if not n:
            return None
        pr = [r["profit"] for r in rows]
        holds = [r["hold_minutes"] for r in rows]
        return {
            "n": n,
            "wr": sum(1 for x in pr if x > 0) / n * 100,
            "avg": statistics.mean(pr),
            "tot": sum(pr),
            "avg_hold": statistics.mean(holds),
            "under_2h": sum(1 for h in holds if h < 120),
            "over_2h": sum(1 for h in holds if h >= 120),
        }

    # ── STEP 3 ──
    exit_reasons = step3_exit_reasons(week_start, week_end_excl)

    # ── STEP 4 ──
    matrix = load_matrix_weeks()
    scorecard_path = os.path.join(OUTPUT_DIR, "st_gate5_scorecard.csv")
    prior_rows = load_scorecard_rows(scorecard_path)
    prev_verdict = {}
    for r in prior_rows:
        prev_verdict[r["symbol"]] = r.get("current_verdict", "")

    week_stats = {}
    for sym, rows in by_sym.items():
        st = sym_stats(rows)
        if st:
            week_stats[sym] = st

    new_rows = []
    verdicts = {}
    for sym in sorted(set(list(matrix.keys()) + list(week_stats.keys()))):
        hist = [(w["week"], w["avg"], w["trades"]) for w in matrix.get(sym, [])]
        for r in prior_rows:
            if r["symbol"] == sym and r["week"].isoformat() != week_label:
                hist.append((r["week"], r["avg_pnl_usd"], r["trades"]))
        st = week_stats.get(sym)
        if st is not None:
            hist.append((week_start.date(), st["avg"], st["n"]))
        # dedupe by week (scorecard/live wins)
        dedup = {}
        for (w, a, n) in hist:
            dedup[w.isoformat()] = (w, a, n)
        v = compute_verdict(list(dedup.values()))
        verdicts[sym] = v
        if st is not None:
            new_rows.append({
                "symbol": sym, "week": week_label, "trades": st["n"],
                "win_rate_pct": round(st["wr"], 2),
                "avg_pnl_usd": round(st["avg"], 4),
                "total_pnl_usd": round(st["tot"], 2),
                "positive_weeks": v["positive_weeks"],
                "negative_weeks": v["negative_weeks"],
                "postfix_negative_weeks": v["postfix_negative_weeks"],
                "all_time_avg_pnl": v["all_time_avg_pnl"],
                "current_verdict": v["current_verdict"],
            })

    # upsert week rows, keep history
    kept = [r for r in prior_rows if r["week"].isoformat() != week_label]
    for r in kept:
        r["week"] = r["week"].isoformat()
    all_rows = kept + new_rows
    all_rows.sort(key=lambda r: (r["symbol"], r["week"]))
    with open(scorecard_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=SCORECARD_FIELDS)
        w.writeheader()
        w.writerows(all_rows)

    # ── STEP 5: output ──
    emit("=" * 78)
    emit("SUPERTREND WEEKLY SYMBOL MONITOR — Gate 5 evaluation")
    emit("Week: %s to %s (source: %s)" % (WEEK_START, WEEK_END, source))
    emit("Generated: %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("Exit fix (decaying_tolerance 1->3) live since %s" % EXIT_FIX_DATE.isoformat())
    if week_start.date() <= EXIT_FIX_DATE <= week_end.date():
        emit("NOTE: transition week — fix activated mid-week; pre/post attribution mixed")
    emit("Account equity at week close: %s" %
         ("$%.2f" % equity if equity is not None else "n/a"))
    emit("=" * 78)

    emit("\nSTEP 2 -- PER-SYMBOL TABLE (sorted by total_pnl desc)")
    emit("  %-10s %4s %6s %8s %10s %9s %8s %8s %8s" %
         ("symbol", "n", "WR%", "avg_pnl", "total_pnl", "avg_hold",
          "und_2h", "ovr_2h", "pct>2h"))
    emit("  " + "-" * 78)
    tot_n = tot_w = tot_p = ovr = 0
    for sym, st in sorted(week_stats.items(), key=lambda kv: kv[1]["tot"],
                          reverse=True):
        pct = st["over_2h"] / st["n"] * 100 if st["n"] else 0
        emit("  %-10s %4d %5.1f%% %8.3f %10.2f %8.1fm %8d %8d %7.1f%%" %
             (sym, st["n"], st["wr"], st["avg"], st["tot"],
              st["avg_hold"], st["under_2h"], st["over_2h"], pct))
        tot_n += st["n"]
        tot_w += sum(1 for r in by_sym[sym] if r["profit"] > 0)
        tot_p += st["tot"]
        ovr += st["over_2h"]
    if not week_stats:
        emit("  (no closed ST positions this week)")
    pct_all = ovr / tot_n * 100 if tot_n else 0
    emit("  " + "-" * 78)
    emit("  GLOBAL: n=%d WR=%.1f%% avg=$%.3f total=$%.2f pct_over_2h=%.1f%%" %
         (tot_n, tot_w / tot_n * 100 if tot_n else 0,
          tot_p / tot_n if tot_n else 0, tot_p, pct_all))

    # prior-week pct_over_2h from previous weekly txt
    prior_pct = None
    try:
        cands = sorted(glob.glob(os.path.join(OUTPUT_DIR, "st_weekly_monitor_*.txt")))
        cands = [c for c in cands
                 if os.path.basename(c)[19:27] < WEEK_END.replace("-", "")]
        if cands:
            txt = open(cands[-1], encoding="utf-8").read()
            m = re.search(r"pct_over_2h=([\d.]+)%", txt)
            if m:
                prior_pct = float(m.group(1))
    except Exception:
        pass
    if prior_pct is None:
        emit("  vs prior week pct_over_2h: n/a (first run)")
    else:
        emit("  vs prior week pct_over_2h: %.1f%% -> %.1f%% (%+.1fpp)" %
             (prior_pct, pct_all, pct_all - prior_pct))

    emit("\nSTEP 3 -- EXIT REASON BREAKDOWN (top 2 per symbol, this week)")
    if exit_reasons:
        for sym in sorted(exit_reasons):
            top = sorted(exit_reasons[sym].items(), key=lambda kv: kv[1],
                         reverse=True)[:2]
            emit("  %-10s %s" % (sym, ", ".join("%s=%d" % (k, v) for k, v in top)))
        dt_total = sum(v.get("DECAYING_TIMEOUT", 0) for v in exit_reasons.values())
        emit("  DECAYING_TIMEOUT closes this week: %d (watch trend vs pre-fix)" % dt_total)
    else:
        emit("  (no CLOSED log lines in range — logs unreadable or no closes)")

    emit("\nSTEP 4 -- GATE 5 RUNNING SCORECARD (all weeks since %s)" %
         CLEAN_DATA_START.isoformat())
    emit("  %-10s %4s %4s %4s %10s %-13s" %
         ("symbol", "pos", "neg", "pfix", "all_avg", "verdict"))
    emit("  " + "-" * 52)
    for sym in sorted(verdicts):
        v = verdicts[sym]
        emit("  %-10s %4d %4d %4d %10.4f %-13s" %
             (sym, v["positive_weeks"], v["negative_weeks"],
              v["postfix_negative_weeks"], v["all_time_avg_pnl"],
              v["current_verdict"]))

    newly_disable = sorted(s for s, v in verdicts.items()
                           if v["current_verdict"] == "DISABLE"
                           and prev_verdict.get(s) != "DISABLE")
    newly_lock = sorted(s for s, v in verdicts.items()
                        if v["current_verdict"] == "LOCK"
                        and prev_verdict.get(s) != "LOCK")
    emit("\n  Symbols newly meeting DISABLE criteria: %s" %
         (", ".join(newly_disable) if newly_disable else "NONE"))
    emit("  Symbols newly meeting LOCK criteria: %s" %
         (", ".join(newly_lock) if newly_lock else "NONE"))

    emit("\nSTEP 5 -- GLOBAL METRICS")
    emit("  Total ST trades this week: %d" % tot_n)
    emit("  Overall WR%%: %.1f%%" % (tot_w / tot_n * 100 if tot_n else 0))
    emit("  Overall avg_pnl: $%.3f" % (tot_p / tot_n if tot_n else 0))
    emit("  pct_over_2h: %.1f%% (key exit-fix metric; pre-fix baseline 8.7%%)" % pct_all)
    emit("=" * 78)

    txt_path = os.path.join(
        OUTPUT_DIR, "st_weekly_monitor_%s.txt" % WEEK_END.replace("-", ""))
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    print("\nOutputs saved to:")
    print("  %s" % txt_path)
    print("  %s (%d rows)" % (scorecard_path, len(all_rows)))


if __name__ == "__main__":
    main()
