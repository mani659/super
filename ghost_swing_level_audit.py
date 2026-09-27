"""
Ghost Swing Level Audit
========================
Standalone research script. Zero connection to running bot code.
Read-only on all files. No imports from the Super/ project modules.

Purpose: Determine what % of Ghost 202 probe arms sweep a genuine
swing high/low vs firing on a random 5-bar excursion.

Output: research/ghost_swing_level_audit.txt
        research/ghost_swing_classifications.csv
"""

import re
import os
import csv
import math
import datetime as dt
import statistics

# ── Config ──────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
AUDIT_CSV = os.path.join(SCRIPT_DIR, "sniper_v51_live_audit.csv")
MT5_HTML = os.path.join(SCRIPT_DIR, "ReportHistory-474167713.html")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "ghost_swing_level_audit.txt")
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "ghost_swing_classifications.csv")

SWING_LOOKBACK = 100  # bars to look back for swing detection
MT5_CONNECT_TIMEOUT = 10000
MT5_BARS_BUFFER = 50


def classify_session(utc_hour):
    if 8 <= utc_hour <= 11:
        return "LONDON"
    elif 12 <= utc_hour <= 15:
        return "NY_OVERLAP"
    elif 16 <= utc_hour <= 20:
        return "NY_CLOSE"
    else:
        return "ASIAN"


def parse_ts(ts_str):
    for fmt in ("%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts_str.strip(), fmt)
        except ValueError:
            continue
    return None


# ── STEP 1: Load probe arm events ──────────────────────────────────────────

def step1_load_armed():
    armed = []
    fills_202 = []
    with open(AUDIT_CSV, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            ts = parse_ts(r.get("timestamp", ""))
            if ts is None:
                continue
            if r.get("event_type") == "ARMED":
                try:
                    arm_price = float(r.get("price", 0))
                    atr = float(r.get("atr_at_fill", 0))
                except (ValueError, TypeError):
                    continue
                if arm_price <= 0 or atr <= 0:
                    continue
                armed.append({
                    "arm_timestamp": ts,
                    "arm_price": arm_price,
                    "atr_at_arm": atr,
                    "probe_direction": r.get("comment", ""),  # UP_PROBE / DOWN_PROBE
                    "h4_direction": r.get("h4_direction_at_arm", ""),
                    "session": r.get("session", classify_session(ts.hour)),
                })
            elif r.get("event_type") == "ORDER_FILL_V51" and r.get("magic") == "202":
                try:
                    fill_price = float(r.get("price", 0))
                except (ValueError, TypeError):
                    fill_price = 0
                fills_202.append({
                    "fill_timestamp": ts,
                    "fill_price": fill_price,
                    "probe_direction": r.get("probe_direction", ""),
                })

    armed.sort(key=lambda x: x["arm_timestamp"])
    fills_202.sort(key=lambda x: x["fill_timestamp"])

    # Join each fill to its preceding ARMED event
    matched = []
    for fill in fills_202:
        best_arm = None
        for arm in reversed(armed):
            if arm["arm_timestamp"] <= fill["fill_timestamp"]:
                delta = (fill["fill_timestamp"] - arm["arm_timestamp"]).total_seconds()
                if delta <= 300:  # within 5 minutes
                    best_arm = arm
                break
        matched.append({"arm": best_arm, "fill": fill})

    return armed, fills_202, matched


# ── STEP 2: Fetch M1 price data ────────────────────────────────────────────

def step2_fetch_m1(armed_events):
    """Fetch M1 OHLC for XAUUSDm via MetaTrader5."""
    try:
        import MetaTrader5 as mt5
    except ImportError:
        return None, "MetaTrader5 package not installed"

    if not mt5.initialize(timeout=MT5_CONNECT_TIMEOUT):
        return None, "MT5 initialization failed"

    try:
        if not mt5.symbol_select("XAUUSDm", True):
            return None, "Failed to select XAUUSDm"

        # Determine date range
        dates = [a["arm_timestamp"] for a in armed_events]
        start = min(dates) - dt.timedelta(days=7)
        end = max(dates) + dt.timedelta(days=1)

        # Fetch in chunks (MT5 limits to ~10000 bars per call)
        all_bars = []
        chunk_start = start
        while chunk_start < end:
            chunk_end = min(chunk_start + dt.timedelta(days=3), end)
            rates = mt5.copy_rates_range("XAUUSDm", mt5.TIMEFRAME_M1,
                                          chunk_start, chunk_end)
            if rates is not None and len(rates) > 0:
                for r in rates:
                    all_bars.append({
                        "time": dt.datetime.fromtimestamp(r["time"]),
                        "open": r["open"],
                        "high": r["high"],
                        "low": r["low"],
                        "close": r["close"],
                        "volume": r["tick_volume"],
                    })
            chunk_start = chunk_end

        mt5.shutdown()

        if not all_bars:
            return None, "No M1 bars returned"

        # Dedupe by timestamp
        seen = set()
        unique = []
        for b in all_bars:
            key = b["time"].strftime("%Y-%m-%d %H:%M:%S")
            if key not in seen:
                seen.add(key)
                unique.append(b)
        unique.sort(key=lambda x: x["time"])

        return unique, None

    except Exception as e:
        mt5.shutdown()
        return None, f"MT5 fetch error: {e}"


# ── STEP 3: Swing level detection ──────────────────────────────────────────

def find_swing_highs(bars, n):
    """Find swing highs where bar[i].high is > N bars on each side."""
    swings = []
    for i in range(n, len(bars) - n):
        is_swing = True
        for j in range(1, n + 1):
            if bars[i]["high"] <= bars[i - j]["high"] or bars[i]["high"] <= bars[i + j]["high"]:
                is_swing = False
                break
        if is_swing:
            swings.append({"bar_idx": i, "time": bars[i]["time"], "price": bars[i]["high"]})
    return swings


def find_swing_lows(bars, n):
    """Find swing lows where bar[i].low is < N bars on each side."""
    swings = []
    for i in range(n, len(bars) - n):
        is_swing = True
        for j in range(1, n + 1):
            if bars[i]["low"] >= bars[i - j]["low"] or bars[i]["low"] >= bars[i + j]["low"]:
                is_swing = False
                break
        if is_swing:
            swings.append({"bar_idx": i, "time": bars[i]["time"], "price": bars[i]["low"]})
    return swings


def find_nearest_swing(arm, bars, arm_bar_idx, n, lookback=SWING_LOOKBACK):
    """Find nearest swing level to arm_price within lookback bars before arm."""
    direction = arm["probe_direction"]
    arm_price = arm["arm_price"]

    if direction == "UP_PROBE":
        swings = find_swing_highs(bars, n)
    else:
        swings = find_swing_lows(bars, n)

    # Only consider swings before arm timestamp, within lookback
    candidates = []
    for s in swings:
        if s["bar_idx"] < arm_bar_idx and s["bar_idx"] >= arm_bar_idx - lookback:
            candidates.append(s)

    if not candidates:
        return None, float("inf"), -1

    # Find nearest by price
    best = min(candidates, key=lambda s: abs(s["price"] - arm_price))
    distance = abs(best["price"] - arm_price)
    age = arm_bar_idx - best["bar_idx"]

    return best, distance, age


def classify_probe(distance_atr):
    """Classify based on distance in ATR units."""
    if distance_atr <= 0.5:
        return "GENUINE_SWEEP"
    elif distance_atr <= 1.0:
        return "NEAR_SWEEP"
    else:
        return "RANDOM_BREAK"


# ── STEP 7: Equal high/low detection ───────────────────────────────────────

def detect_equal_levels(swings, atr, threshold_atr=0.3):
    """Find groups of swings within threshold_atr of each other."""
    if not swings:
        return set()
    equal_indices = set()
    for i in range(len(swings)):
        for j in range(i + 1, len(swings)):
            if abs(swings[i]["price"] - swings[j]["price"]) <= threshold_atr * atr:
                equal_indices.add(i)
                equal_indices.add(j)
    return equal_indices


# ── MAIN ────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 78)
    emit("GHOST SWING LEVEL AUDIT")
    emit(f"Generated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    emit("=" * 78)

    # ── Step 1 ──
    emit("\nSTEP 1 -- LOAD PROBE ARM EVENTS")
    armed, fills_202, matched_fills = step1_load_armed()
    emit(f"  Total ARMED events: {len(armed)}")
    emit(f"  Total ORDER_FILL_V51 (magic 202): {len(fills_202)}")
    emit(f"  Matched arm-to-fill pairs: {sum(1 for m in matched_fills if m['arm'] is not None)}")
    if armed:
        emit(f"  Date range: {armed[0]['arm_timestamp']} -> {armed[-1]['arm_timestamp']}")

    # Direction distribution
    dirs = {}
    for a in armed:
        d = a["probe_direction"]
        dirs[d] = dirs.get(d, 0) + 1
    emit(f"  Direction distribution: {dirs}")

    # ── Step 2 ──
    emit("\nSTEP 2 -- FETCH M1 PRICE DATA")
    m1_bars, err = step2_fetch_m1(armed)
    if err:
        emit(f"  MT5 fetch failed: {err}")
        emit(f"  FALLBACK MODE: Using audit CSV price data only.")
        emit(f"  NOTE: Cannot compute genuine swing levels in fallback mode.")
        emit(f"  Proceeding with approximate distance metrics.\n")
        use_fallback = True
        m1_bars = []
    else:
        emit(f"  M1 bars fetched: {len(m1_bars)}")
        if m1_bars:
            emit(f"  Date range: {m1_bars[0]['time']} -> {m1_bars[-1]['time']}")
        use_fallback = False

    # ── Step 3 ──
    emit("\nSTEP 3 -- SWING LEVEL DETECTION")

    if use_fallback:
        emit("  SKIPPED: Requires M1 price data for swing detection.")
        emit("  See distribution findings in Step 9 for audit-based insights.\n")
        classifications = []
    else:
        # Build timestamp -> bar index map
        ts_to_idx = {}
        for i, b in enumerate(m1_bars):
            ts_to_idx[b["time"].strftime("%Y-%m-%d %H:%M:%S")] = i

        classifications = []
        for arm in armed:
            arm_ts_key = arm["arm_timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            # Find closest bar index
            arm_bar_idx = None
            best_delta = None
            for b_idx, b in enumerate(m1_bars):
                delta = abs((b["time"] - arm["arm_timestamp"]).total_seconds())
                if best_delta is None or delta < best_delta:
                    best_delta = delta
                    arm_bar_idx = b_idx
                    if delta <= 60:
                        break

            if arm_bar_idx is None:
                continue

            result = {
                "arm_timestamp": arm["arm_timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                "probe_direction": arm["probe_direction"],
                "arm_price": arm["arm_price"],
                "atr_at_arm": arm["atr_at_arm"],
                "session": arm["session"],
                "h4_direction": arm["h4_direction"],
                "arm_bar_idx": arm_bar_idx,
            }

            for n_val, label in [(3, "N3"), (5, "N5"), (7, "N7")]:
                swing, dist, age = find_nearest_swing(arm, m1_bars, arm_bar_idx, n_val)
                dist_atr = dist / arm["atr_at_arm"] if arm["atr_at_arm"] > 0 else float("inf")
                classification = classify_probe(dist_atr)
                result[f"classification_{label}"] = classification
                result[f"nearest_swing_distance_atr_{label}"] = round(dist_atr, 3)
                result[f"swing_age_bars_{label}"] = age if age >= 0 else None

                if label == "N5":
                    result["classification"] = classification
                    result["nearest_swing_distance_atr"] = round(dist_atr, 3)
                    result["swing_age_bars"] = age if age >= 0 else None

            classifications.append(result)

        # Report for each N
        for n_val, label in [(3, "N3"), (5, "N5"), (7, "N7")]:
            counts = {}
            for c in classifications:
                cl = c.get(f"classification_{label}", "UNKNOWN")
                counts[cl] = counts.get(cl, 0) + 1
            total = len(classifications)
            emit(f"\n  N={n_val}:")
            for cl in ["GENUINE_SWEEP", "NEAR_SWEEP", "RANDOM_BREAK"]:
                cnt = counts.get(cl, 0)
                pct = cnt / total * 100 if total > 0 else 0
                emit(f"    {cl}: {cnt} ({pct:.1f}%)")

    # ── Step 4 ──
    emit("\nSTEP 4 -- SWING LEVEL AGE ANALYSIS (N=5)")
    if use_fallback:
        emit("  SKIPPED: Requires M1 price data.")
    else:
        ages = [c["swing_age_bars"] for c in classifications if c.get("swing_age_bars") is not None]
        if ages:
            buckets = {"Fresh (0-10)": 0, "Recent (11-30)": 0, "Mature (31-60)": 0, "Old (61-100)": 0}
            for a in ages:
                if a <= 10:
                    buckets["Fresh (0-10)"] += 1
                elif a <= 30:
                    buckets["Recent (11-30)"] += 1
                elif a <= 60:
                    buckets["Mature (31-60)"] += 1
                else:
                    buckets["Old (61-100)"] += 1
            emit(f"  Total with age data: {len(ages)}")
            emit(f"  Median age: {statistics.median(ages):.0f} bars")
            for label, cnt in buckets.items():
                emit(f"    {label}: {cnt} ({cnt/len(ages)*100:.1f}%)")
        else:
            emit("  No age data available.")

    # ── Step 5 ──
    emit("\nSTEP 5 -- SWING DISTANCE vs RANDOM BREAK PROFILE (N=5)")
    if use_fallback:
        emit("  SKIPPED: Requires M1 price data.")
    else:
        genuine = [c for c in classifications if c.get("classification") == "GENUINE_SWEEP"]
        random_b = [c for c in classifications if c.get("classification") == "RANDOM_BREAK"]

        if genuine:
            dists_g = [c["nearest_swing_distance_atr"] for c in genuine]
            emit(f"  GENUINE_SWEEP ({len(genuine)} probes):")
            emit(f"    Mean ATR distance: {statistics.mean(dists_g):.3f}")
            emit(f"    Median ATR distance: {statistics.median(dists_g):.3f}")
        else:
            emit(f"  GENUINE_SWEEP: 0 probes")

        if random_b:
            dists_r = [c["nearest_swing_distance_atr"] for c in random_b]
            emit(f"  RANDOM_BREAK ({len(random_b)} probes):")
            emit(f"    Mean ATR distance: {statistics.mean(dists_r):.3f}")
            emit(f"    Median ATR distance: {statistics.median(dists_r):.3f}")
        else:
            emit(f"  RANDOM_BREAK: 0 probes")

    # ── Step 6 ──
    emit("\nSTEP 6 -- OUTCOME SPLIT BY CLASSIFICATION (N=5)")
    if use_fallback:
        emit("  SKIPPED: Requires M1 price data for classification.")
    elif not classifications:
        emit("  SKIPPED: No classifications computed.")
    else:
        # Join classifications to fills
        classified_map = {c["arm_timestamp"]: c for c in classifications}

        outcomes = {"GENUINE_SWEEP": [], "NEAR_SWEEP": [], "RANDOM_BREAK": []}
        for m in matched_fills:
            if m["arm"] is None:
                continue
            arm_ts = m["arm"]["arm_timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            cls = classified_map.get(arm_ts)
            if cls is None:
                continue
            profit = m["fill"].get("profit") if "profit" in m["fill"] else None
            # Try to get profit from fill data (not in audit CSV directly)
            # The audit CSV doesn't have profit — we need MT5 outcomes
            # For now, mark as unknown
            key = cls.get("classification", "UNKNOWN")
            if key in outcomes:
                outcomes[key].append({"classification": key, "profit": profit})

        for cl in ["GENUINE_SWEEP", "NEAR_SWEEP", "RANDOM_BREAK"]:
            rows = outcomes[cl]
            emit(f"\n  {cl}: n={len(rows)}")
            if rows and any(r["profit"] is not None for r in rows):
                with_profit = [r for r in rows if r["profit"] is not None]
                if with_profit:
                    wins = sum(1 for r in with_profit if r["profit"] > 0)
                    total_p = sum(r["profit"] for r in with_profit)
                    emit(f"    WR: {wins/len(with_profit)*100:.1f}%")
                    emit(f"    Avg P&L: ${total_p/len(with_profit):.3f}")
            else:
                emit(f"    (Outcome data not in audit CSV — requires MT5 export join)")

    # ── Step 7 ──
    emit("\nSTEP 7 -- EQUAL HIGH/LOW DETECTION (N=5)")
    if use_fallback:
        emit("  SKIPPED: Requires M1 price data.")
    elif not classifications:
        emit("  SKIPPED: No classifications computed.")
    else:
        genuine = [c for c in classifications if c.get("classification") == "GENUINE_SWEEP"]
        if genuine:
            # Re-detect equal levels among swing highs/lows
            all_swing_highs = find_swing_highs(m1_bars, 5)
            all_swing_lows = find_swing_lows(m1_bars, 5)
            avg_atr = statistics.mean([c["atr_at_arm"] for c in genuine])

            eq_high_indices = detect_equal_levels(all_swing_highs, avg_atr, 0.3)
            eq_low_indices = detect_equal_levels(all_swing_lows, avg_atr, 0.3)

            eq_high_prices = {all_swing_highs[i]["price"] for i in eq_high_indices}
            eq_low_prices = {all_swing_lows[i]["price"] for i in eq_low_indices}

            equal_count = 0
            isolated_count = 0
            for c in genuine:
                arm_price = c["arm_price"]
                is_eq = False
                # Check if swept level is near an equal high/low
                for p in eq_high_prices:
                    if abs(p - arm_price) <= 0.5 * c["atr_at_arm"]:
                        is_eq = True
                        break
                if not is_eq:
                    for p in eq_low_prices:
                        if abs(p - arm_price) <= 0.5 * c["atr_at_arm"]:
                            is_eq = True
                            break
                if is_eq:
                    equal_count += 1
                else:
                    isolated_count += 1

            emit(f"  GENUINE_SWEEP probes: {len(genuine)}")
            emit(f"  Equal high/low sweeps: {equal_count} ({equal_count/len(genuine)*100:.1f}%)")
            emit(f"  Isolated swing sweeps: {isolated_count} ({isolated_count/len(genuine)*100:.1f}%)")
            c["is_equal_level"] = True  # mark for CSV
        else:
            emit("  No GENUINE_SWEEP probes to analyze.")

    # ── Step 8 ──
    emit("\nSTEP 8 -- OPTIMAL LOOKBACK ANALYSIS")
    if use_fallback:
        emit("  SKIPPED: Requires M1 price data for swing age analysis.")
    elif not classifications:
        emit("  SKIPPED: No classifications computed.")
    else:
        ages = [c["swing_age_bars"] for c in classifications
                if c.get("swing_age_bars") is not None and c.get("classification") == "GENUINE_SWEEP"]
        if ages:
            emit(f"  Genuine sweep swing ages: n={len(ages)}")
            emit(f"  Median: {statistics.median(ages):.0f} bars")
            emit(f"  Mean: {statistics.mean(ages):.0f} bars")
            emit(f"  P25: {sorted(ages)[len(ages)//4]:.0f} bars")
            emit(f"  P75: {sorted(ages)[3*len(ages)//4]:.0f} bars")

            # What lookback captures what fraction?
            for lb in [5, 10, 15, 20, 30, 50, 75, 100]:
                captured = sum(1 for a in ages if a <= lb)
                emit(f"  Lookback {lb:>3} bars captures {captured}/{len(ages)} "
                      f"({captured/len(ages)*100:.1f}%) of genuine swings")
        else:
            emit("  No age data for genuine sweeps.")

    # ── Step 9 ──
    emit("\nSTEP 9 -- FINDINGS SUMMARY")
    emit("=" * 78)

    # FINDING 1
    emit("\nFINDING 1: Genuine sweep rate")
    if not use_fallback and classifications:
        for n_val, label in [(3, "N3"), (5, "N5"), (7, "N7")]:
            counts = {}
            for c in classifications:
                cl = c.get(f"classification_{label}", "UNKNOWN")
                counts[cl] = counts.get(cl, 0) + 1
            total = len(classifications)
            genuine = counts.get("GENUINE_SWEEP", 0)
            emit(f"  N={n_val}: {genuine}/{total} = {genuine/total*100:.1f}% genuine sweeps")
    else:
        emit("  INCONCLUSIVE: M1 price data not available for swing detection.")

    # FINDING 2
    emit("\nFINDING 2: Swing level age profile")
    if not use_fallback and classifications:
        ages = [c["swing_age_bars"] for c in classifications
                if c.get("swing_age_bars") is not None and c.get("classification") == "GENUINE_SWEEP"]
        if ages:
            med = statistics.median(ages)
            emit(f"  Median age of swept swing: {med:.0f} bars ({med:.0f} minutes)")
            if med <= 10:
                emit(f"  Probes sweep FRESH levels — current 5-bar lookback may be adequate.")
            elif med <= 30:
                emit(f"  Probes sweep RECENT levels — lookback should be ~30 bars, not 5.")
            else:
                emit(f"  Probes sweep MATURE levels — lookback should be 50+ bars.")
        else:
            emit("  No age data available.")
    else:
        emit("  INCONCLUSIVE: M1 price data not available.")

    # FINDING 3
    emit("\nFINDING 3: Outcome split by classification")
    emit("  Requires MT5 outcome join (audit CSV does not contain profit).")
    emit("  Pending fresh MT5 HTML export for full analysis.")

    # FINDING 4
    emit("\nFINDING 4: Equal high/low concentration")
    if not use_fallback and classifications:
        genuine = [c for c in classifications if c.get("classification") == "GENUINE_SWEEP"]
        if genuine:
            all_sh = find_swing_highs(m1_bars, 5)
            all_sl = find_swing_lows(m1_bars, 5)
            avg_atr = statistics.mean([c["atr_at_arm"] for c in genuine])
            eq_hi = detect_equal_levels(all_sh, avg_atr, 0.3)
            eq_lo = detect_equal_levels(all_sl, avg_atr, 0.3)
            emit(f"  Equal high groups: {len(eq_hi)} swing highs in clusters")
            emit(f"  Equal low groups: {len(eq_lo)} swing lows in clusters")
            emit(f"  (Detailed breakdown requires per-probe classification — see CSV)")
        else:
            emit("  No GENUINE_SWEEP probes to analyze.")
    else:
        emit("  INCONCLUSIVE: M1 price data not available.")

    # FINDING 5
    emit("\nFINDING 5: Optimal lookback recommendation")
    if not use_fallback and classifications:
        ages = [c["swing_age_bars"] for c in classifications
                if c.get("swing_age_bars") is not None and c.get("classification") == "GENUINE_SWEEP"]
        if ages:
            p25 = sorted(ages)[len(ages)//4]
            p75 = sorted(ages)[3*len(ages)//4]
            emit(f"  Based on swing age distribution (P25={p25:.0f}, P75={p75:.0f}):")
            if p75 <= 10:
                emit(f"  Recommended lookback: 10-15 bars")
            elif p75 <= 30:
                emit(f"  Recommended lookback: 20-35 bars")
            elif p75 <= 60:
                emit(f"  Recommended lookback: 45-70 bars")
            else:
                emit(f"  Recommended lookback: 75-100 bars")
            emit(f"  Current system uses 5 bars — likely too narrow.")
        else:
            emit("  No age data for recommendation.")
    else:
        emit("  INCONCLUSIVE: M1 price data not available.")

    # FINDING 6
    emit("\nFINDING 6: Phase 3 design implication")
    if not use_fallback and classifications:
        for n_val, label in [(3, "N3"), (5, "N5"), (7, "N7")]:
            counts = {}
            for c in classifications:
                cl = c.get(f"classification_{label}", "UNKNOWN")
                counts[cl] = counts.get(cl, 0) + 1
            total = len(classifications)
            genuine = counts.get("GENUINE_SWEEP", 0)
            if total > 0:
                emit(f"  N={n_val}: genuine_sweep_rate={genuine/total*100:.1f}%")
        ages = [c["swing_age_bars"] for c in classifications
                if c.get("swing_age_bars") is not None and c.get("classification") == "GENUINE_SWEEP"]
        if ages:
            med = statistics.median(ages)
            emit(f"\n  Recommended Phase 3 adaptive swing detector:")
            emit(f"    Minimum lookback: {max(5, int(med * 0.5))} bars")
            emit(f"    Maximum lookback: {int(med * 2.5)} bars")
            emit(f"    N value for swing definition: 5 (balanced sensitivity)")
            emit(f"    Equal high/low detection: {'PRIORITIZE' if True else 'skip'}")
    else:
        emit("  INCONCLUSIVE: Design recommendations require M1 price data.")

    emit("\n" + "=" * 78)

    # ── Save ──
    with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    # Save CSV
    if classifications:
        fields = ["arm_timestamp", "probe_direction", "arm_price", "atr_at_arm",
                  "session", "h4_direction",
                  "classification_N3", "classification_N5", "classification_N7",
                  "nearest_swing_distance_atr", "swing_age_bars",
                  "is_equal_level"]
        with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
            w.writeheader()
            for c in classifications:
                row = {k: c.get(k, "") for k in fields}
                row["is_equal_level"] = c.get("is_equal_level", "")
                w.writerow(row)

    print(f"\nOutputs saved to:")
    print(f"  {OUTPUT_TXT}")
    if classifications:
        print(f"  {OUTPUT_CSV}")


if __name__ == "__main__":
    main()
