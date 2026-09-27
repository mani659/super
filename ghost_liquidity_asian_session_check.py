"""
Ghost Liquidity Asian Session Check
====================================
Standalone script. Read-only. Save to research/ directory.

Purpose: Single clarification query on existing classified data.
Determine whether ASIAN should be included or excluded from the
Phase 3 entry gate when the liquidity gap filter (1.0-2.0 ATR)
is applied simultaneously.

Output: research/ghost_asian_session_check.txt (text only)
"""

import os
import csv
import datetime as dt
import statistics

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CLASSIFIED_CSV = os.path.join(SCRIPT_DIR, "research", "ghost_liquidity_map_classified.csv")
AUDIT_CSV = os.path.join(SCRIPT_DIR, "sniper_v51_live_audit.csv")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "ghost_asian_session_check.txt")

V1_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
MT5_CONNECT_TIMEOUT = 15000
INF = float("inf")


def parse_ts(ts_str):
    for fmt in ("%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts_str.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None


def fetch_mt5_positions():
    import MetaTrader5 as mt5
    if not mt5.initialize(path=V1_TERMINAL, timeout=MT5_CONNECT_TIMEOUT):
        return None, "MT5 initialize failed"
    try:
        info = mt5.account_info()
        if info is None or info.login != 474167713:
            mt5.shutdown()
            return None, "wrong account: %s" % (info.login if info else "none")
        deals = mt5.history_deals_get(dt.datetime(2026, 8, 1), dt.datetime.now())
        mt5.shutdown()
        if not deals:
            return None, "no deals returned"
        entries, exits = {}, []
        for d in deals:
            if d.magic != 202 or d.symbol != "XAUUSDm":
                continue
            if d.entry == 0:
                entries[d.position_id] = {
                    "open_time": dt.datetime.fromtimestamp(int(d.time)),
                }
            elif d.entry == 1:
                exits.append({
                    "position_id": d.position_id,
                    "profit": float(d.profit),
                })
        positions = []
        for ex in exits:
            entry = entries.get(ex["position_id"])
            if entry is None:
                continue
            positions.append({
                "open_time": entry["open_time"],
                "profit": ex["profit"],
            })
        return positions, None
    except Exception as e:
        try:
            mt5.shutdown()
        except Exception:
            pass
        return None, "MT5 deals error: %s" % str(e)


def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 78)
    emit("GHOST LIQUIDITY ASIAN SESSION CHECK")
    emit("Generated: %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 78)

    # ── STEP 1: load classified + join ──
    emit("\nSTEP 1 -- LOAD AND JOIN")
    arms = []
    with open(CLASSIFIED_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ts = parse_ts(r.get("arm_timestamp", ""))
            if ts is None:
                continue
            try:
                below = float(r.get("nearest_pool_below_dist_atr", ""))
                above = float(r.get("nearest_pool_above_dist_atr", ""))
            except (ValueError, TypeError):
                below, above = INF, INF
            arms.append({
                "arm_timestamp": ts,
                "session": r.get("session", ""),
                "h4_direction": r.get("h4_direction", ""),
                "liquidity_class": r.get("liquidity_class", ""),
                "below_dist": below,
                "above_dist": above,
            })
    arms.sort(key=lambda x: x["arm_timestamp"])
    emit("  Classified arms loaded: %d" % len(arms))

    fills = []
    with open(AUDIT_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("event_type") != "ORDER_FILL_V51" or r.get("magic") != "202":
                continue
            ts = parse_ts(r.get("timestamp", ""))
            if ts is None:
                continue
            fills.append({"timestamp": ts})
    fills.sort(key=lambda x: x["timestamp"])
    emit("  Audit fills (magic 202): %d" % len(fills))

    arm_fill = []
    for a in arms:
        best_fill, best_d = None, None
        for fl in fills:
            if fl["timestamp"] <= a["arm_timestamp"]:
                continue
            d = (fl["timestamp"] - a["arm_timestamp"]).total_seconds()
            if d > 120:
                break
            if best_d is None or d < best_d:
                best_d = d
                best_fill = fl
        arm_fill.append({"arm": a, "fill": best_fill})

    positions, err = fetch_mt5_positions()
    if err:
        emit("  ERROR: %s" % err)
        return
    emit("  MT5 closed positions: %d" % len(positions))

    triplets = []
    for m in arm_fill:
        if m["fill"] is None:
            continue
        fts = m["fill"]["timestamp"]
        best_pos, best_d = None, None
        for p in positions:
            d = abs((p["open_time"] - fts).total_seconds())
            if d <= 60 and (best_d is None or d < best_d):
                best_d = d
                best_pos = p
        if best_pos is not None:
            triplets.append({"arm": m["arm"], "profit": best_pos["profit"]})
    emit("  Matched triplets total: %d/%d (%.1f%%)" %
         (len(triplets), len(arms), len(triplets) / len(arms) * 100 if arms else 0))

    # ── STEP 2: gap 1.0-2.0 bucket by session ──
    emit("\nSTEP 2 -- GAP 1.0-2.0 ATR BUCKET BY SESSION")
    emit("  Filter: liquidity_class == REVERSAL_LIKELY AND 1.0 < gap <= 2.0")
    gap_rows = [t for t in triplets
                if t["arm"]["liquidity_class"] == "REVERSAL_LIKELY"
                and (t["arm"]["above_dist"] - t["arm"]["below_dist"]) > 1.0
                and (t["arm"]["above_dist"] - t["arm"]["below_dist"]) <= 2.0]
    emit("  Filtered subset: %d triplets" % len(gap_rows))

    def stats(rows):
        if not rows:
            return None
        pr = [r["profit"] for r in rows]
        w = sum(1 for p in pr if p > 0)
        return {"n": len(rows), "wr": w / len(rows) * 100,
                "avg": statistics.mean(pr), "tot": sum(pr)}

    emit("\n  Gap 1.0-2.0 subset by session:")
    emit("  %-14s %4s %6s %8s %10s" % ("session", "n", "WR%", "avg_pnl", "total_pnl"))
    emit("  " + "-" * 46)
    sess_stats = {}
    for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
        st = stats([t for t in gap_rows if t["arm"]["session"] == sess])
        sess_stats[sess] = st
        if st:
            emit("  %-14s %4d %5.1f%% %8.3f %10.3f" % (sess, st["n"], st["wr"], st["avg"], st["tot"]))
        else:
            emit("  %-14s no data" % sess)

    emit("\n  H4=UP within gap 1.0-2.0 subset by session:")
    emit("  %-14s %4s %6s %8s" % ("session", "n", "WR%", "avg_pnl"))
    emit("  " + "-" * 36)
    h4_stats = {}
    for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
        st = stats([t for t in gap_rows
                    if t["arm"]["session"] == sess and t["arm"]["h4_direction"] == "UP"])
        h4_stats[sess] = st
        if st:
            emit("  %-14s %4d %5.1f%% %8.3f" % (sess, st["n"], st["wr"], st["avg"]))
        else:
            emit("  %-14s no data" % sess)

    # ── STEP 3: findings ──
    emit("\nSTEP 3 -- FINDINGS")
    emit("=" * 78)
    a = sess_stats.get("ASIAN")
    emit("\nFINDING 1: Within gap 1.0-2.0 ATR, is ASIAN positive or negative?")
    if a:
        emit("  ASIAN: n=%d, WR=%.1f%%, avg_pnl=$%.3f, total=$%.3f" % (a["n"], a["wr"], a["avg"], a["tot"]))
        emit("  >>> ASIAN is %s in the gap bucket" % ("POSITIVE" if a["avg"] > 0 else "NEGATIVE"))
    else:
        emit("  ASIAN: no data in gap bucket")

    ah = h4_stats.get("ASIAN")
    emit("\nFINDING 2: Within gap 1.0-2.0 ATR + H4=UP, is ASIAN positive or negative?")
    if ah:
        emit("  ASIAN + H4=UP: n=%d, WR=%.1f%%, avg_pnl=$%.3f" % (ah["n"], ah["wr"], ah["avg"]))
        emit("  >>> ASIAN+H4=UP is %s in the gap bucket" % ("POSITIVE" if ah["avg"] > 0 else "NEGATIVE"))
    else:
        emit("  ASIAN + H4=UP: no data in gap bucket")

    emit("\nFINDING 3: Phase 3 session list recommendation")
    if a is None or a["n"] < 5:
        emit("  >>> INCONCLUSIVE: n=%d (< 5) — insufficient data for ASIAN verdict" % (a["n"] if a else 0))
    elif a["avg"] > 0:
        emit("  >>> INCLUDE ASIAN: avg_pnl=$%.3f > 0 (n=%d)" % (a["avg"], a["n"]))
    elif a["avg"] < -0.20:
        emit("  >>> EXCLUDE ASIAN: avg_pnl=$%.3f < -0.20 (n=%d)" % (a["avg"], a["n"]))
    else:
        emit("  >>> MARGINAL: avg_pnl=$%.3f between -0.20 and 0 (n=%d) — neither include nor hard-block; allow with reduced size" % (a["avg"], a["n"]))
    emit("\n" + "=" * 78)

    with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    print("\nOutput saved to:\n  %s" % OUTPUT_TXT)


if __name__ == "__main__":
    main()
