"""
Ghost Swing Outcome Join (MT5 API version)
===========================================
Standalone script. Read-only. Save to research/ directory.

Purpose: Join swing level classifications to MT5 trade outcomes
to determine if GENUINE_SWEEP produces better outcomes than RANDOM_BREAK.

Uses MetaTrader5 package to fetch live trade history from V1 terminal
instead of stale HTML export.

Output: research/ghost_swing_outcome_table.txt
        research/ghost_swing_outcome_matched.csv
"""

import os
import csv
import datetime as dt
import statistics

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CLASSIFICATIONS_CSV = os.path.join(SCRIPT_DIR, "research", "ghost_swing_classifications.csv")
AUDIT_CSV = os.path.join(SCRIPT_DIR, "sniper_v51_live_audit.csv")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "ghost_swing_outcome_table.txt")
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "ghost_swing_outcome_matched.csv")

V1_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
MT5_CONNECT_TIMEOUT = 15000


def parse_ts(ts_str):
    for fmt in ("%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts_str.strip(), fmt)
        except ValueError:
            continue
    return None


# ── STEP 1: Join classifications to audit fills ────────────────────────────

def step1_join_classifications_to_fills(classifications, audit_fills):
    fills_sorted = sorted(audit_fills, key=lambda x: x["timestamp"])
    matched = []

    for cls in classifications:
        arm_ts = cls["arm_timestamp"]
        best_fill = None
        best_delta = None

        for fill in fills_sorted:
            if fill["timestamp"] <= arm_ts:
                continue
            delta = (fill["timestamp"] - arm_ts).total_seconds()
            if delta > 120:
                break
            if best_delta is None or delta < best_delta:
                best_delta = delta
                best_fill = fill

        matched.append({"cls": cls, "fill": best_fill, "delta": best_delta})

    matched_count = sum(1 for m in matched if m["fill"] is not None)
    return matched, matched_count


def test_offsets(classifications, audit_fills):
    best_offset = 0
    best_count = 0
    fills_sorted = sorted(audit_fills, key=lambda x: x["timestamp"])

    for offset_h in [0, 1, 2, 3]:
        count = 0
        for cls in classifications:
            arm_ts = cls["arm_timestamp"]
            for fill in fills_sorted:
                if fill["timestamp"] <= arm_ts:
                    continue
                delta = (fill["timestamp"] - arm_ts).total_seconds()
                if delta > 120:
                    break
                count += 1
                break
        if count > best_count:
            best_count = count
            best_offset = offset_h

    return best_offset, best_count


# ── STEP 2: Fetch MT5 deal history via API ─────────────────────────────────

def step2_fetch_mt5_deals():
    """Fetch closed SNIPER_R XAUUSDm positions from V1 terminal via MT5 API."""
    try:
        import MetaTrader5 as mt5
    except ImportError:
        return [], "MetaTrader5 package not installed"

    if not mt5.initialize(path=V1_TERMINAL, timeout=MT5_CONNECT_TIMEOUT):
        return [], "MT5 initialization failed"

    try:
        info = mt5.account_info()
        if info is None:
            return [], "No account info"
        if info.login != 474167713:
            return [], "Connected to wrong account: %d" % info.login

        start = dt.datetime(2026, 8, 1)
        end = dt.datetime.now()
        deals = mt5.history_deals_get(start, end)
        mt5.shutdown()

        if not deals:
            return [], "No deals returned"

        # Filter magic 202, XAUUSDm, entry=IN (open) and entry=OUT (close)
        entries = {}  # position_id -> entry deal
        exits = []    # exit deals with profit

        for d in deals:
            if d.magic != 202 or d.symbol != "XAUUSDm":
                continue
            if d.entry == 0:  # DEAL_ENTRY_IN
                entries[d.position_id] = {
                    "position_id": d.position_id,
                    "open_time": dt.datetime.fromtimestamp(d.time),
                    "open_price": d.price,
                    "type": d.type,
                    "comment": d.comment,
                }
            elif d.entry == 1:  # DEAL_ENTRY_OUT
                exits.append({
                    "position_id": d.position_id,
                    "close_time": dt.datetime.fromtimestamp(d.time),
                    "close_price": d.price,
                    "profit": d.profit,
                    "swap": d.swap,
                    "commission": d.commission,
                })

        # Join entries to exits
        positions = []
        for ex in exits:
            entry = entries.get(ex["position_id"])
            if entry is None:
                continue
            hold_min = (ex["close_time"] - entry["open_time"]).total_seconds() / 60.0
            positions.append({
                "position_id": ex["position_id"],
                "open_time": entry["open_time"],
                "close_time": ex["close_time"],
                "open_price": entry["open_price"],
                "close_price": ex["close_price"],
                "profit": ex["profit"],
                "net_pnl": ex["profit"] + ex["swap"] + ex["commission"],
                "hold_minutes": round(hold_min, 1),
                "type": entry["type"],
                "comment": entry["comment"],
            })

        return positions, None

    except Exception as e:
        mt5.shutdown()
        return [], "MT5 error: %s" % str(e)


# ── STEP 3: Join fills to MT5 outcomes ─────────────────────────────────────

def step3_join_to_mt5(matched_pairs, mt5_positions):
    final = []
    for m in matched_pairs:
        if m["fill"] is None:
            final.append({**m, "mt5_position": None})
            continue

        fill_ts = m["fill"]["timestamp"]
        best_pos = None
        best_delta = None

        for pos in mt5_positions:
            delta = abs((pos["open_time"] - fill_ts).total_seconds())
            if delta <= 120:  # within 2 minutes
                if best_delta is None or delta < best_delta:
                    best_delta = delta
                    best_pos = pos

        final.append({**m, "mt5_position": best_pos})

    return final


# ── MAIN ────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 78)
    emit("GHOST SWING OUTCOME JOIN (MT5 API)")
    emit("Generated: %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 78)

    # ── Load classifications ──
    emit("\nSTEP 1 -- JOIN CLASSIFICATIONS TO FILLS")
    classifications = []
    with open(CLASSIFICATIONS_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ts = parse_ts(r.get("arm_timestamp", ""))
            if ts is None:
                continue
            try:
                arm_price = float(r.get("arm_price", 0))
                atr = float(r.get("atr_at_arm", 0))
            except (ValueError, TypeError):
                continue
            classifications.append({
                "arm_timestamp": ts,
                "arm_price": arm_price,
                "atr_at_arm": atr,
                "probe_direction": r.get("probe_direction", ""),
                "session": r.get("session", ""),
                "h4_direction": r.get("h4_direction", ""),
                "classification_N5": r.get("classification_N5", ""),
                "nearest_swing_distance_atr": float(r.get("nearest_swing_distance_atr", 0)),
                "swing_age_bars": r.get("swing_age_bars", ""),
                "is_equal_level": r.get("is_equal_level", ""),
            })

    emit("  Classifications loaded: %d" % len(classifications))
    if classifications:
        dates = [c["arm_timestamp"] for c in classifications]
        emit("  Date range: %s -> %s" % (min(dates), max(dates)))

    # ── Load audit fills ──
    audit_fills = []
    with open(AUDIT_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("event_type") != "ORDER_FILL_V51" or r.get("magic") != "202":
                continue
            ts = parse_ts(r.get("timestamp", ""))
            if ts is None:
                continue
            try:
                price = float(r.get("price", 0))
            except (ValueError, TypeError):
                continue
            audit_fills.append({"timestamp": ts, "price": price})

    emit("  Audit fills (magic 202): %d" % len(audit_fills))

    # Test offsets
    best_offset, best_count = test_offsets(classifications, audit_fills)
    emit("  Best offset: +%dh (match rate: %d/%d = %.1f%%)" %
         (best_offset, best_count, len(classifications),
          best_count / len(classifications) * 100 if classifications else 0))

    # Apply offset
    if best_offset > 0:
        for c in classifications:
            c["arm_timestamp"] += dt.timedelta(hours=best_offset)
        for f in audit_fills:
            f["timestamp"] += dt.timedelta(hours=best_offset)

    matched, matched_count = step1_join_classifications_to_fills(classifications, audit_fills)
    emit("  Matched arm-to-fill pairs: %d/%d (%.1f%%)" %
         (matched_count, len(classifications),
          matched_count / len(classifications) * 100 if classifications else 0))

    # ── Fetch MT5 deals ──
    emit("\nSTEP 2 -- FETCH MT5 DEAL HISTORY (V1 terminal)")
    mt5_positions, err = step2_fetch_mt5_deals()
    if err:
        emit("  ERROR: %s" % err)
        emit("  Cannot proceed without MT5 data.")
        return
    emit("  Closed positions fetched: %d" % len(mt5_positions))
    if mt5_positions:
        dates = [p["open_time"] for p in mt5_positions]
        emit("  Date range: %s -> %s" % (min(dates), max(dates)))
        # Summary by type
        sells = sum(1 for p in mt5_positions if p["type"] == 1)
        buys = sum(1 for p in mt5_positions if p["type"] == 0)
        emit("  SELL entries: %d, BUY entries: %d" % (sells, buys))

    # ── Join to MT5 ──
    final = step3_join_to_mt5(matched, mt5_positions)
    triplets = [f for f in final if f["mt5_position"] is not None]
    emit("  Final matched triplets: %d" % len(triplets))
    emit("  Unmatched (no MT5 outcome): %d" % (len(final) - len(triplets)))

    # ── STEP 3: Outcome tables ──
    emit("\nSTEP 3 -- OUTCOME TABLE BY CLASSIFICATION")

    def outcome_table(rows):
        if not rows:
            return {}
        profits = [r["mt5_position"]["profit"] for r in rows]
        net_pnls = [r["mt5_position"]["net_pnl"] for r in rows]
        wins = sum(1 for p in profits if p > 0)
        holds = [r["mt5_position"]["hold_minutes"] for r in rows]
        return {
            "n": len(rows),
            "wr": wins / len(rows) * 100,
            "avg_pnl": statistics.mean(profits),
            "avg_net": statistics.mean(net_pnls),
            "total_pnl": sum(profits),
            "total_net": sum(net_pnls),
            "median_hold": statistics.median(holds),
        }

    # By classification
    emit("\n  TABLE A -- By classification (N=5)")
    emit("  %-18s %4s %6s %8s %10s %8s" % ("classification", "n", "WR%", "avg_pnl", "total_pnl", "med_hold"))
    emit("  " + "-" * 60)

    for cl in ["GENUINE_SWEEP", "NEAR_SWEEP", "RANDOM_BREAK"]:
        rows = [t for t in triplets if t["cls"]["classification_N5"] == cl]
        stats = outcome_table(rows)
        if stats:
            emit("  %-18s %4d %5.1f%% %8.3f %10.3f %7.1fm" %
                 (cl, stats["n"], stats["wr"], stats["avg_pnl"],
                  stats["total_pnl"], stats["median_hold"]))

    all_stats = outcome_table(triplets)
    if all_stats:
        emit("  %-18s %4d %5.1f%% %8.3f %10.3f %7.1fm" %
             ("BASELINE (all)", all_stats["n"], all_stats["wr"],
              all_stats["avg_pnl"], all_stats["total_pnl"], all_stats["median_hold"]))

    # GENUINE_SWEEP by session
    genuine_triplets = [t for t in triplets if t["cls"]["classification_N5"] == "GENUINE_SWEEP"]
    if genuine_triplets:
        emit("\n  TABLE B -- GENUINE_SWEEP by session")
        emit("  %-14s %4s %6s %8s %10s %8s" % ("session", "n", "WR%", "avg_pnl", "total_pnl", "med_hold"))
        emit("  " + "-" * 56)
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            rows = [t for t in genuine_triplets if t["cls"]["session"] == sess]
            stats = outcome_table(rows)
            if stats:
                emit("  %-14s %4d %5.1f%% %8.3f %10.3f %7.1fm" %
                     (sess, stats["n"], stats["wr"], stats["avg_pnl"],
                      stats["total_pnl"], stats["median_hold"]))

        # GENUINE_SWEEP by h4_direction
        emit("\n  TABLE C -- GENUINE_SWEEP by h4_direction")
        emit("  %-14s %4s %6s %8s %10s %8s" % ("h4_direction", "n", "WR%", "avg_pnl", "total_pnl", "med_hold"))
        emit("  " + "-" * 56)
        for h4 in ["UP", "DOWN"]:
            rows = [t for t in genuine_triplets if t["cls"]["h4_direction"] == h4]
            stats = outcome_table(rows)
            if stats:
                emit("  %-14s %4d %5.1f%% %8.3f %10.3f %7.1fm" %
                     (h4, stats["n"], stats["wr"], stats["avg_pnl"],
                      stats["total_pnl"], stats["median_hold"]))

        # GENUINE_SWEEP by swing age bucket
        emit("\n  TABLE D -- GENUINE_SWEEP by swing_age_bars")
        emit("  %-18s %4s %6s %8s %10s %8s" % ("age_bucket", "n", "WR%", "avg_pnl", "total_pnl", "med_hold"))
        emit("  " + "-" * 60)
        age_buckets = {"Fresh (0-10)": (0, 10), "Recent (11-30)": (11, 30),
                       "Mature (31-60)": (31, 60), "Old (61+)": (61, 999)}
        for label, (lo, hi) in age_buckets.items():
            rows = []
            for t in genuine_triplets:
                try:
                    age = int(t["cls"]["swing_age_bars"])
                    if lo <= age <= hi:
                        rows.append(t)
                except (ValueError, TypeError):
                    pass
            stats = outcome_table(rows)
            if stats:
                emit("  %-18s %4d %5.1f%% %8.3f %10.3f %7.1fm" %
                     (label, stats["n"], stats["wr"], stats["avg_pnl"],
                      stats["total_pnl"], stats["median_hold"]))

        # GENUINE_SWEEP by session x h4
        emit("\n  TABLE E -- GENUINE_SWEEP interaction grid (avg_pnl)")
        emit("  %-14s %-10s %4s %8s" % ("session", "h4_dir", "n", "avg_pnl"))
        emit("  " + "-" * 40)
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            for h4 in ["UP", "DOWN"]:
                rows = [t for t in genuine_triplets
                        if t["cls"]["session"] == sess and t["cls"]["h4_direction"] == h4]
                stats = outcome_table(rows)
                if stats:
                    emit("  %-14s %-10s %4d %8.3f" %
                         (sess, h4, stats["n"], stats["avg_pnl"]))

    # By net P&L (including swap + commission)
    emit("\n  TABLE F -- By classification (NET P&L including swap+commission)")
    emit("  %-18s %4s %8s %10s" % ("classification", "n", "avg_net", "total_net"))
    emit("  " + "-" * 44)
    for cl in ["GENUINE_SWEEP", "NEAR_SWEEP", "RANDOM_BREAK"]:
        rows = [t for t in triplets if t["cls"]["classification_N5"] == cl]
        stats = outcome_table(rows)
        if stats:
            emit("  %-18s %4d %8.3f %10.3f" %
                 (cl, stats["n"], stats["avg_net"], stats["total_net"]))

    # ── STEP 4: Findings ──
    emit("\nSTEP 4 -- FINDINGS")
    emit("=" * 78)

    genuine_stats = outcome_table([t for t in triplets if t["cls"]["classification_N5"] == "GENUINE_SWEEP"])
    random_stats = outcome_table([t for t in triplets if t["cls"]["classification_N5"] == "RANDOM_BREAK"])
    near_stats = outcome_table([t for t in triplets if t["cls"]["classification_N5"] == "NEAR_SWEEP"])

    emit("\nFINDING 1: Does GENUINE_SWEEP outperform RANDOM_BREAK?")
    if genuine_stats and random_stats:
        diff = genuine_stats["avg_pnl"] - random_stats["avg_pnl"]
        emit("  GENUINE_SWEEP: n=%d, WR=%.1f%%, avg_pnl=$%.3f" %
             (genuine_stats["n"], genuine_stats["wr"], genuine_stats["avg_pnl"]))
        emit("  NEAR_SWEEP:    n=%d, WR=%.1f%%, avg_pnl=$%.3f" %
             (near_stats["n"], near_stats["wr"], near_stats["avg_pnl"]) if near_stats else "  NEAR_SWEEP: no data")
        emit("  RANDOM_BREAK:  n=%d, WR=%.1f%%, avg_pnl=$%.3f" %
             (random_stats["n"], random_stats["wr"], random_stats["avg_pnl"]))
        emit("  GENUINE vs RANDOM difference: $%.3f/trade" % diff)
        if diff > 0.10:
            emit("  >>> Phase 3 GO: GENUINE_SWEEP outperforms by $%.3f > $0.10 threshold" % diff)
        elif diff > 0:
            emit("  >>> POSITIVE but below threshold: $%.3f < $0.10" % diff)
        else:
            emit("  >>> NEGATIVE: GENUINE_SWEEP underperforms by $%.3f" % abs(diff))
    else:
        emit("  INCONCLUSIVE: Insufficient data")

    emit("\nFINDING 2: Best performing subset within GENUINE_SWEEP")
    if genuine_triplets:
        best_combo = None
        best_avg = None
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            for h4 in ["UP", "DOWN"]:
                rows = [t for t in genuine_triplets
                        if t["cls"]["session"] == sess and t["cls"]["h4_direction"] == h4]
                stats = outcome_table(rows)
                if stats and stats["n"] >= 3:
                    if best_avg is None or stats["avg_pnl"] > best_avg:
                        best_avg = stats["avg_pnl"]
                        best_combo = (sess, h4, stats)
        if best_combo:
            emit("  Best: %s x %s (n=%d, WR=%.1f%%, avg_pnl=$%.3f)" %
                 (best_combo[0], best_combo[1], best_combo[2]["n"],
                  best_combo[2]["wr"], best_combo[2]["avg_pnl"]))
        else:
            emit("  No combination with n>=3 found")

    emit("\nFINDING 3: Fresh vs Mature swing sweeps")
    fresh_rows = []
    mature_rows = []
    old_rows = []
    for t in genuine_triplets:
        try:
            age = int(t["cls"]["swing_age_bars"])
            if age <= 10:
                fresh_rows.append(t)
            elif age >= 31:
                mature_rows.append(t)
        except (ValueError, TypeError):
            pass
    fresh_stats = outcome_table(fresh_rows)
    mature_stats = outcome_table(mature_rows)

    if fresh_stats:
        emit("  Fresh (0-10 bars): n=%d, WR=%.1f%%, avg_pnl=$%.3f" %
             (fresh_stats["n"], fresh_stats["wr"], fresh_stats["avg_pnl"]))
    else:
        emit("  Fresh (0-10 bars): no data")

    if mature_stats:
        emit("  Mature (31+ bars): n=%d, WR=%.1f%%, avg_pnl=$%.3f" %
             (mature_stats["n"], mature_stats["wr"], mature_stats["avg_pnl"]))
    else:
        emit("  Mature (31+ bars): no data")

    if fresh_stats and mature_stats:
        diff = fresh_stats["avg_pnl"] - mature_stats["avg_pnl"]
        if diff > 0.05:
            emit("  >>> Fresh sweeps outperform mature by $%.3f" % diff)
        elif diff < -0.05:
            emit("  >>> Mature sweeps outperform fresh by $%.3f" % abs(diff))
        else:
            emit("  >>> No significant difference")

    emit("\n" + "=" * 78)

    # ── Save outputs ──
    with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    # CSV
    fields = ["arm_timestamp", "probe_direction", "arm_price", "atr_at_arm",
              "session", "h4_direction", "classification_N5",
              "nearest_swing_distance_atr", "swing_age_bars", "is_equal_level",
              "mt5_profit", "hold_minutes"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        for t in triplets:
            pos = t["mt5_position"]
            row = {k: t["cls"].get(k, "") for k in fields}
            row["mt5_profit"] = pos["profit"] if pos else ""
            row["hold_minutes"] = pos["hold_minutes"] if pos else ""
            w.writerow(row)

    print("\nOutputs saved to:")
    print("  %s" % OUTPUT_TXT)
    print("  %s" % OUTPUT_CSV)


if __name__ == "__main__":
    main()
