"""
Ghost Liquidity Map Analysis
=============================
Standalone research script. Zero connection to running bot code.
Read-only on all files. No imports from the Super/ project modules.

Purpose: Test the core SMC liquidity mechanic directly. After a sweep of
buy-side liquidity (UP_PROBE), price should reverse down only if the
nearest significant liquidity pool is BELOW current price.

Output: research/ghost_liquidity_map_results.txt
        research/ghost_liquidity_map_classified.csv
"""

import os
import csv
import datetime as dt
import statistics

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
CLASSIFICATIONS_CSV = os.path.join(SCRIPT_DIR, "research", "ghost_swing_classifications.csv")
AUDIT_CSV = os.path.join(SCRIPT_DIR, "sniper_v51_live_audit.csv")
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "ghost_liquidity_map_results.txt")
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "ghost_liquidity_map_classified.csv")

V1_TERMINAL = r"C:\Program Files\MetaTrader 5 EXNESS\terminal64.exe"
MT5_CONNECT_TIMEOUT = 15000
MAP_LOOKBACK = 100
SWING_N = 5
EQUAL_TOL_ATR = 0.5
BALANCED_TOL_ATR = 0.2
INF = float("inf")


def parse_ts(ts_str):
    for fmt in ("%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f",
                "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts_str.strip(), fmt)
        except (ValueError, AttributeError):
            continue
    return None


# ── M1 fetch ────────────────────────────────────────────────────────────────

def fetch_m1_bulk(start, end):
    import MetaTrader5 as mt5
    if not mt5.initialize(path=V1_TERMINAL, timeout=MT5_CONNECT_TIMEOUT):
        return None, "MT5 initialize failed"
    try:
        if not mt5.symbol_select("XAUUSDm", True):
            return None, "symbol_select XAUUSDm failed"
        all_bars = []
        chunk_start = start
        while chunk_start < end:
            chunk_end = min(chunk_start + dt.timedelta(days=3), end)
            rates = mt5.copy_rates_range("XAUUSDm", mt5.TIMEFRAME_M1,
                                          chunk_start, chunk_end)
            if rates is not None and len(rates) > 0:
                for r in rates:
                    all_bars.append({
                        "time": dt.datetime.fromtimestamp(int(r["time"])),
                        "high": float(r["high"]),
                        "low": float(r["low"]),
                    })
            chunk_start = chunk_end
        mt5.shutdown()
        if not all_bars:
            return None, "no M1 bars returned"
        seen = set()
        unique = []
        for b in all_bars:
            key = b["time"].strftime("%Y-%m-%d %H:%M")
            if key not in seen:
                seen.add(key)
                unique.append(b)
        unique.sort(key=lambda x: x["time"])
        return unique, None
    except Exception as e:
        try:
            mt5.shutdown()
        except Exception:
            pass
        return None, "MT5 fetch error: %s" % str(e)


# ── MT5 deal history ────────────────────────────────────────────────────────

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
                    "open_price": float(d.price),
                }
            elif d.entry == 1:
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
                "open_time": entry["open_time"],
                "close_time": ex["close_time"],
                "profit": ex["profit"],
                "hold_minutes": round(hold, 1),
            })
        return positions, None
    except Exception as e:
        try:
            mt5.shutdown()
        except Exception:
            pass
        return None, "MT5 deals error: %s" % str(e)


# ── Swing + liquidity map ───────────────────────────────────────────────────

def detect_swings(pre, n):
    """pre: list of bars ending just before arm. Return (highs, lows) as
    lists of {'price','age'} where age = bars between swing and arm.
    Only fully-confirmed swings (N bars each side inside pre-arm data)."""
    highs, lows = [], []
    L = len(pre)
    for i in range(n, L - n):
        hi = pre[i]["high"]
        ok = True
        for j in range(1, n + 1):
            if hi <= pre[i - j]["high"] or hi <= pre[i + j]["high"]:
                ok = False
                break
        if ok:
            highs.append({"price": hi, "age": (L - 1 - i) + 1})
        lo = pre[i]["low"]
        ok = True
        for j in range(1, n + 1):
            if lo >= pre[i - j]["low"] or lo >= pre[i + j]["low"]:
                ok = False
                break
        if ok:
            lows.append({"price": lo, "age": (L - 1 - i) + 1})
    return highs, lows


def paired_indices(pools, tol):
    """Indices of pools that have at least one other pool within tol (price units)."""
    paired = set()
    for i in range(len(pools)):
        for j in range(i + 1, len(pools)):
            if abs(pools[i]["price"] - pools[j]["price"]) <= tol:
                paired.add(i)
                paired.add(j)
    return paired


def build_liquidity_map(arm, bars, arm_idx):
    arm_price = arm["arm_price"]
    atr = arm["atr_at_arm"]
    start = max(0, arm_idx - MAP_LOOKBACK - SWING_N)
    pre = bars[start:arm_idx]
    if len(pre) < 2 * SWING_N + 1 or atr <= 0:
        return None
    highs, lows = detect_swings(pre, SWING_N)
    # Only swings formed within 100 bars before arm
    highs = [h for h in highs if 1 <= h["age"] <= MAP_LOOKBACK]
    lows = [l for l in lows if 1 <= l["age"] <= MAP_LOOKBACK]

    above = [h for h in highs if h["price"] > arm_price]
    below = [l for l in lows if l["price"] < arm_price]
    for p in above:
        p["dist_atr"] = abs(p["price"] - arm_price) / atr
    for p in below:
        p["dist_atr"] = abs(p["price"] - arm_price) / atr
    above.sort(key=lambda p: p["dist_atr"])
    below.sort(key=lambda p: p["dist_atr"])

    tol = EQUAL_TOL_ATR * atr
    above_paired = paired_indices(above, tol)
    below_paired = paired_indices(below, tol)

    if above:
        nearest_above = above[0]
        above_dist = nearest_above["dist_atr"]
        eq_high = 0 in above_paired
    else:
        above_dist = INF
        eq_high = False
    if below:
        nearest_below = below[0]
        below_dist = nearest_below["dist_atr"]
        eq_low = 0 in below_paired
    else:
        below_dist = INF
        eq_low = False

    if above_dist == INF and below_dist == INF:
        liq_class = "UNCLASSIFIED"
    elif abs(below_dist - above_dist) <= BALANCED_TOL_ATR:
        liq_class = "BALANCED"
    elif below_dist < above_dist:
        liq_class = "REVERSAL_LIKELY"
    else:
        liq_class = "CONTINUATION_RISK"

    return {
        "liquidity_class": liq_class,
        "nearest_pool_below_dist_atr": below_dist,
        "nearest_pool_above_dist_atr": above_dist,
        "nearest_equal_low_below": eq_low,
        "nearest_equal_high_above": eq_high,
    }


# ── Main ────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 78)
    emit("GHOST LIQUIDITY MAP ANALYSIS")
    emit("Generated: %s" % dt.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    emit("=" * 78)

    # Load classifications
    arms = []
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
            if arm_price <= 0 or atr <= 0:
                continue
            arms.append({
                "arm_timestamp": ts,
                "arm_price": arm_price,
                "atr_at_arm": atr,
                "session": r.get("session", ""),
                "h4_direction": r.get("h4_direction", ""),
                "classification_N5": r.get("classification_N5", ""),
            })
    arms.sort(key=lambda x: x["arm_timestamp"])
    emit("\nSTEP 1 -- BUILD LIQUIDITY MAP AT ARM TIME")
    emit("  Arm events loaded: %d" % len(arms))
    if arms:
        emit("  Date range: %s -> %s" % (arms[0]["arm_timestamp"], arms[-1]["arm_timestamp"]))

    # Fetch M1
    m_start = min(a["arm_timestamp"] for a in arms) - dt.timedelta(days=7)
    m_end = max(a["arm_timestamp"] for a in arms) + dt.timedelta(hours=1)
    bars, err = fetch_m1_bulk(m_start, m_end)
    if err:
        emit("  ERROR: %s" % err)
        return
    emit("  M1 bars fetched: %d (%s -> %s)" % (len(bars), bars[0]["time"], bars[-1]["time"]))

    # arm -> bar index (last bar at or before arm)
    classified = []
    times = [b["time"] for b in bars]
    for arm in arms:
        lo, hi_idx, best = 0, len(times) - 1, None
        while lo <= hi_idx:
            mid = (lo + hi_idx) // 2
            if times[mid] <= arm["arm_timestamp"]:
                best = mid
                lo = mid + 1
            else:
                hi_idx = mid - 1
        if best is None:
            continue
        m = build_liquidity_map(arm, bars, best)
        if m is None:
            continue
        classified.append({**arm, **m})

    counts = {}
    for c in classified:
        counts[c["liquidity_class"]] = counts.get(c["liquidity_class"], 0) + 1
    total = len(classified)
    emit("  Total arm events classified: %d" % total)
    for cl in ["REVERSAL_LIKELY", "CONTINUATION_RISK", "BALANCED", "UNCLASSIFIED"]:
        n = counts.get(cl, 0)
        emit("  %s: %d (%.1f%%)" % (cl, n, n / total * 100 if total else 0))

    # ── STEP 2: join to outcomes ──
    emit("\nSTEP 2 -- JOIN TO OUTCOMES")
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
    for c in classified:
        best_fill, best_delta = None, None
        for fl in fills:
            if fl["timestamp"] <= c["arm_timestamp"]:
                continue
            d = (fl["timestamp"] - c["arm_timestamp"]).total_seconds()
            if d > 120:
                break
            if best_delta is None or d < best_delta:
                best_delta = d
                best_fill = fl
        arm_fill.append({"cls": c, "fill": best_fill})

    positions, err = fetch_mt5_positions()
    if err:
        emit("  ERROR: %s" % err)
        return
    emit("  MT5 closed positions: %d" % len(positions))

    triplets = []
    for m in arm_fill:
        if m["fill"] is None:
            triplets.append({**m, "mt5": None})
            continue
        fts = m["fill"]["timestamp"]
        best_pos, best_d = None, None
        for p in positions:
            d = abs((p["open_time"] - fts).total_seconds())
            if d <= 60 and (best_d is None or d < best_d):
                best_d = d
                best_pos = p
        triplets.append({**m, "mt5": best_pos})

    matched = [t for t in triplets if t["mt5"] is not None]
    emit("  Matched triplets: %d/%d (%.1f%%)" %
         (len(matched), len(triplets), len(matched) / len(triplets) * 100 if triplets else 0))

    # ── STEP 3: tables ──
    emit("\nSTEP 3 -- OUTCOME TABLE BY LIQUIDITY CLASS")

    def ot(rows):
        if not rows:
            return {}
        pr = [r["mt5"]["profit"] for r in rows]
        w = sum(1 for p in pr if p > 0)
        return {"n": len(rows), "wr": w / len(rows) * 100,
                "avg": statistics.mean(pr), "tot": sum(pr)}

    emit("\n  TABLE A -- Primary split")
    emit("  %-18s %4s %6s %8s %10s" % ("class", "n", "WR%", "avg_pnl", "total_pnl"))
    emit("  " + "-" * 52)
    for cl in ["REVERSAL_LIKELY", "CONTINUATION_RISK", "BALANCED"]:
        s = ot([t for t in matched if t["cls"]["liquidity_class"] == cl])
        if s:
            emit("  %-18s %4d %5.1f%% %8.3f %10.3f" % (cl, s["n"], s["wr"], s["avg"], s["tot"]))
    s = ot(matched)
    if s:
        emit("  %-18s %4d %5.1f%% %8.3f %10.3f" % ("BASELINE (all)", s["n"], s["wr"], s["avg"], s["tot"]))

    rev = [t for t in matched if t["cls"]["liquidity_class"] == "REVERSAL_LIKELY"]
    if rev:
        emit("\n  TABLE B -- REVERSAL_LIKELY by session")
        emit("  %-14s %4s %6s %8s" % ("session", "n", "WR%", "avg_pnl"))
        emit("  " + "-" * 36)
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            st = ot([t for t in rev if t["cls"]["session"] == sess])
            if st:
                emit("  %-14s %4d %5.1f%% %8.3f" % (sess, st["n"], st["wr"], st["avg"]))

        emit("\n  TABLE C -- REVERSAL_LIKELY by h4_direction")
        emit("  %-14s %4s %6s %8s" % ("direction", "n", "WR%", "avg_pnl"))
        emit("  " + "-" * 36)
        for h4 in ["UP", "DOWN"]:
            st = ot([t for t in rev if t["cls"]["h4_direction"] == h4])
            if st:
                emit("  %-14s %4d %5.1f%% %8.3f" % (h4, st["n"], st["wr"], st["avg"]))

        emit("\n  TABLE D -- Distance gradient (REVERSAL_LIKELY only)")
        emit("  gap = above_dist - below_dist (ATR)")
        emit("  %-14s %4s %6s %8s" % ("gap_bucket", "n", "WR%", "avg_pnl"))
        emit("  " + "-" * 36)
        buckets = [("0-0.5", 0, 0.5), ("0.5-1.0", 0.5, 1.0),
                   ("1.0-2.0", 1.0, 2.0), ("2.0+", 2.0, INF)]
        for label, lo, hi in buckets:
            rows = []
            for t in rev:
                gap = t["cls"]["nearest_pool_above_dist_atr"] - t["cls"]["nearest_pool_below_dist_atr"]
                if gap > lo and gap <= hi:
                    rows.append(t)
            st = ot(rows)
            if st:
                emit("  %-14s %4d %5.1f%% %8.3f" % (label, st["n"], st["wr"], st["avg"]))

    # ── STEP 4: equal low premium ──
    emit("\nSTEP 4 -- EQUAL HIGH/LOW PREMIUM (within REVERSAL_LIKELY)")
    eq_rows = [t for t in rev if t["cls"]["nearest_equal_low_below"]]
    iso_rows = [t for t in rev if not t["cls"]["nearest_equal_low_below"]]
    se, si = ot(eq_rows), ot(iso_rows)
    if se:
        emit("  Nearest pool below is EQUAL LOW: n=%d, WR=%.1f%%, avg_pnl=$%.3f" % (se["n"], se["wr"], se["avg"]))
    else:
        emit("  Nearest pool below is EQUAL LOW: no data")
    if si:
        emit("  Nearest pool below is isolated:  n=%d, WR=%.1f%%, avg_pnl=$%.3f" % (si["n"], si["wr"], si["avg"]))
    else:
        emit("  Nearest pool below is isolated: no data")

    # ── STEP 5: findings ──
    emit("\nSTEP 5 -- FINDINGS")
    emit("=" * 78)
    sr = ot([t for t in matched if t["cls"]["liquidity_class"] == "REVERSAL_LIKELY"])
    sc = ot([t for t in matched if t["cls"]["liquidity_class"] == "CONTINUATION_RISK"])
    emit("\nFINDING 1: Does REVERSAL_LIKELY outperform CONTINUATION_RISK?")
    if sr and sc:
        diff = sr["avg"] - sc["avg"]
        emit("  REVERSAL_LIKELY:   n=%d, WR=%.1f%%, avg_pnl=$%.3f" % (sr["n"], sr["wr"], sr["avg"]))
        emit("  CONTINUATION_RISK: n=%d, WR=%.1f%%, avg_pnl=$%.3f" % (sc["n"], sc["wr"], sc["avg"]))
        emit("  Difference: $%.3f/trade" % diff)
        if diff > 0.20 and sr["n"] >= 30 and sc["n"] >= 30:
            emit("  >>> MECHANISM CONFIRMED — liquidity direction predicts outcome")
        else:
            emit("  >>> MECHANISM NOT CONFIRMED — investigate further")
    else:
        emit("  INCONCLUSIVE: one or both groups empty")

    emit("\nFINDING 2: Distance gradient — does conviction level matter?")
    if rev:
        grad = []
        for label, lo, hi in [("0-0.5", 0, 0.5), ("0.5-1.0", 0.5, 1.0),
                              ("1.0-2.0", 1.0, 2.0), ("2.0+", 2.0, INF)]:
            rows = [t for t in rev
                    if (t["cls"]["nearest_pool_above_dist_atr"] - t["cls"]["nearest_pool_below_dist_atr"]) > lo
                    and (t["cls"]["nearest_pool_above_dist_atr"] - t["cls"]["nearest_pool_below_dist_atr"]) <= hi]
            st = ot(rows)
            if st:
                grad.append((label, st))
                emit("  gap %s: n=%d, WR=%.1f%%, avg=$%.3f" % (label, st["n"], st["wr"], st["avg"]))
        if len(grad) >= 2:
            avgs = [g[1]["avg"] for g in grad]
            if avgs[-1] > avgs[0] + 0.10:
                emit("  >>> Stronger conviction (bigger gap) improves outcomes")
            elif avgs[-1] < avgs[0] - 0.10:
                emit("  >>> Stronger conviction WORSENS outcomes — inverse gradient")
            else:
                emit("  >>> No clear gradient — conviction level does not matter")
    else:
        emit("  No REVERSAL_LIKELY trades to analyze")

    emit("\nFINDING 3: Equal low premium")
    if se and si:
        d = se["avg"] - si["avg"]
        emit("  Equal low: n=%d, avg=$%.3f | Isolated: n=%d, avg=$%.3f | diff=$%.3f" %
             (se["n"], se["avg"], si["n"], si["avg"], d))
        if d > 0.10:
            emit("  >>> Equal lows carry a premium — prioritize stop-cluster magnets")
        elif d < -0.10:
            emit("  >>> Equal lows UNDERPERFORM isolated levels")
        else:
            emit("  >>> No meaningful equal-low premium")
    else:
        emit("  INCONCLUSIVE: insufficient data for one or both groups")

    emit("\nFINDING 4: Best combination (REVERSAL_LIKELY + session + H4)")
    best, best_avg = None, None
    if rev:
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            for h4 in ["UP", "DOWN"]:
                rows = [t for t in rev if t["cls"]["session"] == sess and t["cls"]["h4_direction"] == h4]
                st = ot(rows)
                if st and st["n"] >= 3 and (best_avg is None or st["avg"] > best_avg):
                    best_avg = st["avg"]
                    best = (sess, h4, st)
        if best:
            emit("  Best: REVERSAL_LIKELY + %s + H4=%s (n=%d, WR=%.1f%%, avg_pnl=$%.3f)" %
                 (best[0], best[1], best[2]["n"], best[2]["wr"], best[2]["avg"]))
        else:
            emit("  No combination with n>=3 found")
    else:
        emit("  No REVERSAL_LIKELY trades to analyze")

    emit("\nFINDING 5: Revised Ghost 202 entry rule (Phase 3 gate specification)")
    rule_parts = ["liquidity_class == REVERSAL_LIKELY (nearest sell-side pool strictly closer than nearest buy-side pool, N=5 swings, 100-bar map)"]
    if rev:
        sess_avgs = {}
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            st = ot([t for t in rev if t["cls"]["session"] == sess])
            if st and st["n"] >= 5:
                sess_avgs[sess] = st["avg"]
        good_sess = sorted([s for s, a in sess_avgs.items() if a > 0])
        bad_sess = sorted([s for s, a in sess_avgs.items() if a <= -0.20])
        if good_sess:
            rule_parts.append("session in {%s} (positive-expectancy sessions)" % ", ".join(good_sess))
        if bad_sess:
            rule_parts.append(" hard-block sessions {%s}" % ", ".join(bad_sess))
        h4_avgs = {}
        for h4 in ["UP", "DOWN"]:
            st = ot([t for t in rev if t["cls"]["h4_direction"] == h4])
            if st and st["n"] >= 5:
                h4_avgs[h4] = st["avg"]
        good_h4 = sorted([h for h, a in h4_avgs.items() if a > 0])
        if good_h4:
            rule_parts.append("H4 in {%s}" % ", ".join(good_h4))
        if se and si and se["avg"] > si["avg"] + 0.10 and se["n"] >= 5:
            rule_parts.append("prefer nearest-below pool == EQUAL LOW (stop-cluster magnet)")
        # gap bucket
        buck_best, buck_best_avg = None, None
        for label, lo, hi in [("0.5-1.0", 0.5, 1.0), ("1.0-2.0", 1.0, 2.0), ("2.0+", 2.0, INF)]:
            rows = [t for t in rev
                    if (t["cls"]["nearest_pool_above_dist_atr"] - t["cls"]["nearest_pool_below_dist_atr"]) > lo
                    and (t["cls"]["nearest_pool_above_dist_atr"] - t["cls"]["nearest_pool_below_dist_atr"]) <= hi]
            st = ot(rows)
            if st and st["n"] >= 5 and (buck_best_avg is None or st["avg"] > buck_best_avg):
                buck_best_avg = st["avg"]
                buck_best = (label, st)
        if buck_best and buck_best[1]["avg"] > 0:
            rule_parts.append("require pool-distance gap in %s ATR bucket (conviction filter)" % buck_best[0])
    rule_parts.append("probe_direction == UP_PROBE (Ghost 202 SELL reversal only)")
    emit("  Fire Ghost 202 SELL only when: " + "; ".join(rule_parts) + ".")
    emit("\n" + "=" * 78)

    # ── Save ──
    with open(OUTPUT_TXT, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")

    # CSV: one row per classified arm (all), mt5_profit blank if unmatched
    triplet_by_arm = {id(m["cls"]): m for m in triplets}
    fields = ["arm_timestamp", "arm_price", "atr_at_arm", "session",
              "h4_direction", "liquidity_class",
              "nearest_pool_below_dist_atr", "nearest_pool_above_dist_atr",
              "nearest_equal_low_below", "nearest_equal_high_above",
              "mt5_profit"]
    with open(OUTPUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for m in triplets:
            c = m["cls"]
            bd = c["nearest_pool_below_dist_atr"]
            ad = c["nearest_pool_above_dist_atr"]
            w.writerow({
                "arm_timestamp": c["arm_timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                "arm_price": c["arm_price"],
                "atr_at_arm": c["atr_at_arm"],
                "session": c["session"],
                "h4_direction": c["h4_direction"],
                "liquidity_class": c["liquidity_class"],
                "nearest_pool_below_dist_atr": "" if bd == INF else round(bd, 3),
                "nearest_pool_above_dist_atr": "" if ad == INF else round(ad, 3),
                "nearest_equal_low_below": c["nearest_equal_low_below"],
                "nearest_equal_high_above": c["nearest_equal_high_above"],
                "mt5_profit": "" if m["mt5"] is None else m["mt5"]["profit"],
            })

    print("\nOutputs saved to:")
    print("  %s" % OUTPUT_TXT)
    print("  %s" % OUTPUT_CSV)


if __name__ == "__main__":
    main()
