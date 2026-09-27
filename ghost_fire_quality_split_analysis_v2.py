"""
Ghost 202 Fire Quality Split Analysis v2
==========================================
Standalone research script. Zero connection to running bot code.
Read-only on all files. No imports from the Super/ project modules.

v2 changes from v1:
  - Two-step join: fire events -> audit CSV -> MT5 outcomes
  - Clock offset detection if initial match rate is low
  - Parses specific log file paths (not glob patterns)
  - Distribution insights (Step 7) valid regardless of match outcome

Output: research/ghost_fire_quality_analysis_v2.txt
        research/ghost_fire_quality_matched_v2.csv
"""

import re
import os
import csv
import datetime as dt
import statistics
import random

# ── Config ──────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

LOG_FILES = [
    "logs/unified_runner.log",
    "logs/unified_runner.log.1",
    "logs/unified_runner.log.2",
    "logs/unified_runner.log.3",
    "logs/unified_runner.log.4",
    "logs/unified_runner.log.5",
    "logs/sniper_hunter.log",
    "logs/sniper_hunter.log.1",
    "logs/sniper_hunter.log.2",
    "logs/sniper_hunter.log.3",
    "logs/sniper_hunter.log.4",
    "logs/sniper_hunter.log.5",
]

AUDIT_CSV = "sniper_v51_live_audit.csv"
MT5_HTML = "ReportHistory-474167713.html"

OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "ghost_fire_quality_analysis_v2.txt")
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "ghost_fire_quality_matched_v2.csv")

FIRE_MATCH_WINDOW = 120   # seconds: fire event -> audit fill
MT5_MATCH_WINDOW = 30     # seconds: audit fill -> MT5 position open_time
PERMUTATION_N = 1000

# Session boundaries (canonical ghost_sniper.get_session() hours UTC)
def classify_session(utc_hour):
    if 8 <= utc_hour <= 11:
        return "LONDON"
    elif 12 <= utc_hour <= 15:
        return "NY_OVERLAP"
    elif 16 <= utc_hour <= 20:
        return "NY_CLOSE"
    else:
        return "ASIAN"


# ── Helpers ─────────────────────────────────────────────────────────────────

def parse_ts(ts_str):
    """Parse '2026-09-21 06:26:02,265' or '2026-09-21 06:26:02.265'."""
    for fmt in ("%Y-%m-%d %H:%M:%S,%f", "%Y-%m-%d %H:%M:%S.%f", "%Y-%m-%d %H:%M:%S"):
        try:
            return dt.datetime.strptime(ts_str.strip(), fmt)
        except ValueError:
            continue
    return None


def compute_stats(rows):
    if not rows:
        return {"n": 0, "wr": float("nan"), "avg_pnl": float("nan"),
                "total_pnl": 0.0, "median_hold": float("nan")}
    n = len(rows)
    wins = sum(1 for r in rows if r.get("mt5_profit", 0) > 0)
    total = sum(r.get("mt5_profit", 0) for r in rows)
    avg = total / n
    holds = [r["hold_minutes"] for r in rows if "hold_minutes" in r]
    med = statistics.median(holds) if holds else float("nan")
    return {"n": n, "wr": round(wins / n * 100, 1), "avg_pnl": round(avg, 3),
            "total_pnl": round(total, 2), "median_hold": round(med, 1)}


def permutation_test(group_a_pnls, group_b_pnls, n_perm=PERMUTATION_N):
    if not group_a_pnls or not group_b_pnls:
        return float("nan"), float("nan")
    observed = statistics.mean(group_a_pnls) - statistics.mean(group_b_pnls)
    combined = group_a_pnls + group_b_pnls
    n_a = len(group_a_pnls)
    count = 0
    for _ in range(n_perm):
        random.shuffle(combined)
        diff = statistics.mean(combined[:n_a]) - statistics.mean(combined[n_a:])
        if abs(diff) >= abs(observed):
            count += 1
    return observed, count / n_perm


# ── STEP 1: Extract GHOST_FIRE_QUALITY events ──────────────────────────────

FIRE_RE = re.compile(
    r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2}[,\.]\d{3})"
    r".*GHOST_FIRE_QUALITY\s*\|\s*(UP_PROBE|DOWN_PROBE)"
    r"\s*\|\s*committed_reversal_bars=(\d+)/3"
    r"\s*\|\s*trigger_bar_body_ratio=([\d.]+)"
    r"\s*\|\s*atr=([\d.]+)"
)


def step1_extract_fires():
    events = []
    per_file = {}
    seen = set()

    for rel_path in LOG_FILES:
        full_path = os.path.join(SCRIPT_DIR, rel_path)
        if not os.path.isfile(full_path):
            continue
        count = 0
        try:
            with open(full_path, encoding="utf-8", errors="replace") as f:
                for line in f:
                    if "GHOST_FIRE_QUALITY" not in line:
                        continue
                    m = FIRE_RE.search(line)
                    if not m:
                        continue
                    ts = parse_ts(m.group(1))
                    if ts is None:
                        continue
                    key = ts.strftime("%Y-%m-%d %H:%M:%S.%f")
                    if key in seen:
                        continue
                    seen.add(key)
                    events.append({
                        "log_timestamp": ts,
                        "probe_direction": m.group(2),
                        "committed_reversal_bars": int(m.group(3)),
                        "trigger_bar_body_ratio": float(m.group(4)),
                        "atr_at_fire": float(m.group(5)),
                    })
                    count += 1
        except Exception:
            continue
        if count > 0:
            per_file[rel_path] = count

    events.sort(key=lambda e: e["log_timestamp"])
    return events, per_file


# ── STEP 2: Join fire events to audit CSV ──────────────────────────────────

def step2_load_audit():
    full_path = os.path.join(SCRIPT_DIR, AUDIT_CSV)
    rows = []
    if not os.path.isfile(full_path):
        return rows
    with open(full_path, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("event_type") == "ORDER_FILL_V51" and r.get("magic") == "202":
                ts = parse_ts(r.get("timestamp", ""))
                if ts is None:
                    continue
                r["_ts"] = ts
                try:
                    r["_price"] = float(r.get("price", 0))
                except (ValueError, TypeError):
                    r["_price"] = 0.0
                rows.append(r)
    rows.sort(key=lambda r: r["_ts"])
    return rows


def step2_join(events, audit_rows, offset_seconds=0):
    """Match fire events to audit fills within FIRE_MATCH_WINDOW."""
    matched = []
    unmatched_fires = []
    used_fill_indices = set()

    for ev in events:
        adjusted_ts = ev["log_timestamp"] + dt.timedelta(seconds=offset_seconds)
        best_idx = None
        best_delta = None
        for i, fill in enumerate(audit_rows):
            if i in used_fill_indices:
                continue
            delta = abs((fill["_ts"] - adjusted_ts).total_seconds())
            if delta <= FIRE_MATCH_WINDOW and (best_delta is None or delta < best_delta):
                best_idx = i
                best_delta = delta
        if best_idx is not None:
            used_fill_indices.add(best_idx)
            matched.append({"fire": ev, "fill": audit_rows[best_idx], "offset": offset_seconds})
        else:
            unmatched_fires.append(ev)

    return matched, unmatched_fires


def step2_detect_offset(events, audit_rows):
    """Try offsets 0, +1h, +2h, +3h, -1h, -2h and return the best one."""
    offsets = [0, 3600, 7200, 10800, -3600, -7200]
    best_offset = 0
    best_rate = 0
    for off in offsets:
        matched, _ = step2_join(events, audit_rows, offset_seconds=off)
        rate = len(matched) / len(events) * 100 if events else 0
        if rate > best_rate:
            best_rate = rate
            best_offset = off
    return best_offset, best_rate


# ── STEP 3: Join audit fills to MT5 outcomes ───────────────────────────────

def step3_load_mt5():
    full_path = os.path.join(SCRIPT_DIR, MT5_HTML)
    positions = []
    if not os.path.isfile(full_path):
        return positions
    try:
        with open(full_path, encoding="utf-16", errors="replace") as f:
            raw = f.read()
    except Exception:
        return positions

    table_match = re.search(r"<table[^>]*>(.*?)</table>", raw, re.DOTALL | re.IGNORECASE)
    if not table_match:
        return positions
    table_html = table_match.group(1)

    for tr_match in re.finditer(r"<tr[^>]*>(.*?)</tr>", table_html, re.DOTALL | re.IGNORECASE):
        cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr_match.group(1), re.DOTALL | re.IGNORECASE)
        cells = [re.sub(r"<[^>]+>", "", c).strip() for c in cells]
        if len(cells) == 14 and cells[4] == "SNIPER_R":
            try:
                ot = dt.datetime.strptime(cells[0], "%Y.%m.%d %H:%M:%S")
                ct = dt.datetime.strptime(cells[9], "%Y.%m.%d %H:%M:%S")
                positions.append({
                    "open_time": ot,
                    "ticket": cells[1],
                    "symbol": cells[2],
                    "volume": float(cells[5]),
                    "open_price": float(cells[6]),
                    "close_time": ct,
                    "close_price": float(cells[10]) if cells[10] else None,
                    "profit": float(cells[13]),
                })
            except (ValueError, IndexError):
                continue

    seen = set()
    uniq = []
    for p in positions:
        if p["ticket"] in seen:
            continue
        seen.add(p["ticket"])
        uniq.append(p)
    return uniq


def step3_join(matched_fills, mt5_positions):
    """Match audit fills to MT5 positions by open_time proximity + price."""
    triplets = []
    unmatched_mt5 = list(mt5_positions)

    for pair in matched_fills:
        fill = pair["fill"]
        fill_ts = fill["_ts"]
        fill_price = fill["_price"]

        best_pos = None
        best_score = None
        for pos in unmatched_mt5:
            time_delta = abs((pos["open_time"] - fill_ts).total_seconds())
            if time_delta > MT5_MATCH_WINDOW:
                continue
            price_delta = abs(pos["open_price"] - fill_price)
            # Score: lower is better (time_delta + small price tolerance)
            score = time_delta + price_delta * 10
            if best_score is None or score < best_score:
                best_pos = pos
                best_score = score

        ev = pair["fire"]
        hold_minutes = (best_pos["close_time"] - best_pos["open_time"]).total_seconds() / 60.0 if best_pos else None

        triplet = {
            "fire_timestamp": ev["log_timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
            "probe_direction": ev["probe_direction"],
            "committed_reversal_bars": ev["committed_reversal_bars"],
            "trigger_bar_body_ratio": ev["trigger_bar_body_ratio"],
            "atr_at_fire": ev["atr_at_fire"],
            "audit_fill_price": fill_price,
            "mt5_profit": best_pos["profit"] if best_pos else None,
            "mt5_hold_minutes": round(hold_minutes, 1) if hold_minutes is not None else None,
            "session": classify_session(ev["log_timestamp"].hour),
            "matched_to_mt5": best_pos is not None,
        }
        triplets.append(triplet)
        if best_pos:
            unmatched_mt5.remove(best_pos)

    return triplets, unmatched_mt5


# ── MAIN ────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out = []

    def emit(s=""):
        out.append(s)
        print(s)

    emit("=" * 78)
    emit("GHOST 202 FIRE QUALITY SPLIT ANALYSIS v2")
    emit(f"Generated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    emit("=" * 78)

    # ── Step 1 ──
    emit("\nSTEP 1 -- EXTRACT ALL GHOST_FIRE_QUALITY EVENTS")
    events, per_file = step1_extract_fires()
    emit(f"\n  Events per log file:")
    for fn, c in sorted(per_file.items()):
        emit(f"    {fn}: {c}")
    emit(f"\n  Total after deduplication: {len(events)}")
    if events:
        emit(f"  Date range: {events[0]['log_timestamp']} -> {events[-1]['log_timestamp']}")

    bar_dist = {}
    for ev in events:
        b = ev["committed_reversal_bars"]
        bar_dist[b] = bar_dist.get(b, 0) + 1
    emit(f"\n  committed_reversal_bars distribution:")
    for b in sorted(bar_dist):
        pct = bar_dist[b] / len(events) * 100
        emit(f"    {b} bars: {bar_dist[b]} ({pct:.1f}%)")

    ratios = sorted([ev["trigger_bar_body_ratio"] for ev in events])
    if ratios:
        q1 = ratios[len(ratios) // 4]
        q2 = ratios[len(ratios) // 2]
        q3 = ratios[3 * len(ratios) // 4]
        emit(f"\n  trigger_bar_body_ratio quartiles:")
        emit(f"    min={ratios[0]:.3f}  Q1={q1:.3f}  median={q2:.3f}  Q3={q3:.3f}  max={ratios[-1]:.3f}")

    atrs = [ev["atr_at_fire"] for ev in events]
    if atrs:
        emit(f"\n  atr_at_fire: min={min(atrs):.3f}  median={statistics.median(atrs):.3f}  max={max(atrs):.3f}")

    # ── Step 2 ──
    emit("\nSTEP 2 -- JOIN FIRE EVENTS TO AUDIT CSV")
    audit_rows = step2_load_audit()
    emit(f"  Audit fills for magic 202: {len(audit_rows)}")
    if audit_rows:
        emit(f"  Date range: {audit_rows[0]['_ts']} -> {audit_rows[-1]['_ts']}")

    if not events:
        emit("\n  No fire events found. Cannot proceed.")
        _save(out, OUTPUT_TXT)
        return

    # Detect clock offset
    best_offset, best_rate = step2_detect_offset(events, audit_rows)
    matched_fills, unmatched_fires = step2_join(events, audit_rows, offset_seconds=best_offset)

    offset_h = best_offset / 3600
    emit(f"\n  Clock offset used: {offset_h:+.0f}h (match rate {best_rate:.1f}%)")
    emit(f"  Matched fire-to-fill pairs: {len(matched_fills)}")
    emit(f"  Unmatched fires: {len(unmatched_fires)}")
    emit(f"  Match rate: {len(matched_fills)/len(events)*100:.1f}%")

    # ── Step 3 ──
    emit("\nSTEP 3 -- JOIN AUDIT FILLS TO MT5 OUTCOMES")
    mt5_positions = step3_load_mt5()
    emit(f"  MT5 SNIPER_R positions loaded: {len(mt5_positions)}")
    if mt5_positions:
        emit(f"  Date range: {min(p['open_time'] for p in mt5_positions)} -> {max(p['open_time'] for p in mt5_positions)}")

    triplets, unmatched_mt5 = step3_join(matched_fills, mt5_positions)
    final = [t for t in triplets if t["matched_to_mt5"]]
    still_open = [t for t in triplets if not t["matched_to_mt5"]]

    emit(f"\n  Triplets matched end-to-end: {len(final)}")
    emit(f"  Still open (no MT5 outcome yet): {len(still_open)}")
    emit(f"  Final analysis set: {len(final)}")

    if len(final) < 30:
        emit(f"\n  WARNING: analysis set < 30. Low confidence in statistical tests.")

    # ── Step 4 ──
    emit("\nSTEP 4 -- QUALITY SPLIT TABLES")

    def body_bucket(ratio):
        if ratio < 0.35:
            return "LOW"
        elif ratio <= 0.65:
            return "MID"
        else:
            return "HIGH"

    # TABLE A
    emit("\n  TABLE A -- By committed_reversal_bars")
    emit(f"  {'bars':>4} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9} | {'total_pnl':>10} | {'med_hold':>8}")
    emit(f"  {'-'*4}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}-+-{'-'*10}-+-{'-'*8}")
    for b in sorted(bar_dist):
        rows = [r for r in final if r["committed_reversal_bars"] == b]
        s = compute_stats(rows)
        emit(f"  {b:>4} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f} | {s['total_pnl']:>10.2f} | {s['median_hold']:>7.1f}")

    baseline = compute_stats(final)
    emit(f"\n  BASELINE (all): n={baseline['n']}, WR={baseline['wr']:.1f}%, avg=${baseline['avg_pnl']:.3f}")

    # TABLE B
    emit("\n  TABLE B -- By trigger_bar_body_ratio bucket")
    emit(f"  {'bucket':>8} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9} | {'total_pnl':>10} | {'med_hold':>8}")
    emit(f"  {'-'*8}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}-+-{'-'*10}-+-{'-'*8}")
    body_groups = {"LOW": [], "MID": [], "HIGH": []}
    for r in final:
        body_groups[body_bucket(r["trigger_bar_body_ratio"])].append(r)
    for bucket in ["LOW", "MID", "HIGH"]:
        s = compute_stats(body_groups[bucket])
        emit(f"  {bucket:>8} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f} | {s['total_pnl']:>10.2f} | {s['median_hold']:>7.1f}")

    # TABLE C
    emit("\n  TABLE C -- Interaction grid (avg_pnl)")
    emit(f"  {'bars':>4} x {'bucket':>4} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9}")
    emit(f"  {'-'*4}-+-{'-'*4}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}")
    all_combos = []
    for b in sorted(bar_dist):
        for bucket in ["LOW", "MID", "HIGH"]:
            rows = [r for r in final if r["committed_reversal_bars"] == b
                    and body_bucket(r["trigger_bar_body_ratio"]) == bucket]
            s = compute_stats(rows)
            flag = ""
            if s["n"] >= 5:
                if s["avg_pnl"] > 0:
                    flag = " <<<< POSITIVE"
                elif s["avg_pnl"] < -0.50:
                    flag = " <<<< NEGATIVE"
            emit(f"  {b:>4} x {bucket:>4} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f}{flag}")
            all_combos.append((b, bucket, s, rows))

    # ── Step 5 ──
    emit("\nSTEP 5 -- SESSION AND DIRECTION SPLIT")
    emit("  Focus: committed_reversal_bars >= 2 vs 0-1\n")

    high_quality = [r for r in final if r["committed_reversal_bars"] >= 2]
    low_quality = [r for r in final if r["committed_reversal_bars"] <= 1]

    emit(f"  High quality (bars>=2): n={len(high_quality)}")
    emit(f"  Low quality (bars<=1): n={len(low_quality)}")

    for label, subset in [("HIGH QUALITY (bars>=2)", high_quality), ("LOW QUALITY (bars<=1)", low_quality)]:
        emit(f"\n  --- {label} ---")
        emit(f"  {'session':>12} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9}")
        emit(f"  {'-'*12}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}")
        for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
            rows = [r for r in subset if r["session"] == sess]
            s = compute_stats(rows)
            emit(f"  {sess:>12} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f}")

        emit(f"\n  {'direction':>12} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9}")
        emit(f"  {'-'*12}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}")
        for d in ["UP_PROBE", "DOWN_PROBE"]:
            rows = [r for r in subset if r["probe_direction"] == d]
            s = compute_stats(rows)
            emit(f"  {d:>12} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f}")

    # ── Step 6 ──
    emit("\nSTEP 6 -- STATISTICAL SIGNIFICANCE CHECK")
    emit("  Primary split: committed_reversal_bars 0 vs 2+\n")

    group_0 = [r["mt5_profit"] for r in final if r["committed_reversal_bars"] == 0 and r["mt5_profit"] is not None]
    group_2plus = [r["mt5_profit"] for r in final if r["committed_reversal_bars"] >= 2 and r["mt5_profit"] is not None]

    if not group_0 or not group_2plus:
        emit(f"  Cannot run permutation test: one or both groups empty.")
        emit(f"    group 0 bars: n={len(group_0)}")
        emit(f"    group 2+ bars: n={len(group_2plus)}")
        obs_diff, p_val = float("nan"), float("nan")
    else:
        emit(f"  group 0 bars: n={len(group_0)}, avg=${statistics.mean(group_0):.3f}")
        emit(f"  group 2+ bars: n={len(group_2plus)}, avg=${statistics.mean(group_2plus):.3f}")
        if len(group_0) < 20 or len(group_2plus) < 20:
            emit(f"  NOTE: n < 20 in one or both groups. Test has low power. Treat as indicative only.")
        obs_diff, p_val = permutation_test(group_0, group_2plus)
        emit(f"\n  Observed difference (2+ minus 0): ${obs_diff:.3f}")
        emit(f"  Permutation p-value: {p_val:.4f} ({p_val*100:.1f}%)")
        if p_val < 0.05:
            emit(f"  INTERPRETATION: Statistically significant (p < 0.05). Not likely noise.")
        elif p_val < 0.10:
            emit(f"  INTERPRETATION: Marginally significant (0.05 <= p < 0.10). Weak signal.")
        else:
            emit(f"  INTERPRETATION: NOT significant (p >= 0.10). May be sampling noise.")

    # ── Step 7 ──
    emit("\nSTEP 7 -- DISTRIBUTION INSIGHT (valid regardless of match outcome)")
    emit("=" * 78)

    total = len(events)
    bars_2plus = sum(1 for e in events if e["committed_reversal_bars"] >= 2)
    body_low = sum(1 for e in events if e["trigger_bar_body_ratio"] < 0.35)
    both = sum(1 for e in events if e["committed_reversal_bars"] >= 2 and e["trigger_bar_body_ratio"] < 0.35)

    emit(f"\n  a) committed_reversal_bars >= 2: {bars_2plus}/{total} = {bars_2plus/total*100:.1f}%")
    emit(f"     (Fraction of fires with genuine sweep confirmation)")

    emit(f"\n  b) trigger_bar_body_ratio < 0.35: {body_low}/{total} = {body_low/total*100:.1f}%")
    emit(f"     (Fraction with genuine wick-sweep candle)")

    emit(f"\n  c) BOTH >= 2 bars AND body_ratio < 0.35: {both}/{total} = {both/total*100:.1f}%")
    emit(f"     (High-confidence sweep subset)")

    # Typical fire profile
    most_common_bar = max(bar_dist.items(), key=lambda x: x[1])
    med_ratio = statistics.median(ratios) if ratios else 0
    med_atr = statistics.median(atrs) if atrs else 0

    emit(f"\n  d) Typical Ghost 202 fire profile:")
    emit(f"     Most common bar count: {most_common_bar[0]} bars ({most_common_bar[1]}/{total} fires)")
    emit(f"     Median body ratio: {med_ratio:.3f}")
    emit(f"     Median ATR at fire: {med_atr:.3f}")
    emit(f"     Most common direction: {max(set(e['probe_direction'] for e in events), key=lambda d: sum(1 for e in events if e['probe_direction']==d))}")

    # ── Step 8 ──
    emit("\nSTEP 8 -- FINDINGS SUMMARY")
    emit("=" * 78)

    # FINDING 1
    emit("\nFINDING 1: Is committed_reversal_bars predictive?")
    bar_avgs = {}
    for b in sorted(bar_dist):
        rows = [r for r in final if r["committed_reversal_bars"] == b]
        s = compute_stats(rows)
        bar_avgs[b] = s
    if bar_avgs:
        best_b = max(bar_avgs.items(), key=lambda x: x[1]["avg_pnl"])
        worst_b = min(bar_avgs.items(), key=lambda x: x[1]["avg_pnl"])
        b_range = best_b[1]["avg_pnl"] - worst_b[1]["avg_pnl"]
        if b_range > 0.15 and len(final) >= 30:
            emit(f"  YES -- material difference (range ${b_range:.3f})")
            emit(f"  Best: {best_b[0]} bars (avg ${best_b[1]['avg_pnl']:.3f}, n={best_b[1]['n']})")
            emit(f"  Worst: {worst_b[0]} bars (avg ${worst_b[1]['avg_pnl']:.3f}, n={worst_b[1]['n']})")
        elif len(final) < 30:
            emit(f"  INCONCLUSIVE -- analysis set too small (n={len(final)})")
        else:
            emit(f"  INCONCLUSIVE -- small range across bar values (range ${b_range:.3f})")
    else:
        emit(f"  INCONCLUSIVE -- no data")

    # FINDING 2
    emit("\nFINDING 2: Is trigger_bar_body_ratio predictive?")
    body_avgs = {}
    for bucket in ["LOW", "MID", "HIGH"]:
        s = compute_stats(body_groups[bucket])
        body_avgs[bucket] = s
    best_body = max(body_avgs.items(), key=lambda x: x[1]["avg_pnl"])
    worst_body = min(body_avgs.items(), key=lambda x: x[1]["avg_pnl"])
    body_range = best_body[1]["avg_pnl"] - worst_body[1]["avg_pnl"]
    if body_range > 0.15 and len(final) >= 30:
        emit(f"  YES -- material difference (range ${body_range:.3f})")
        emit(f"  Best: {best_body[0]} (avg ${best_body[1]['avg_pnl']:.3f}, n={best_body[1]['n']})")
        emit(f"  Worst: {worst_body[0]} (avg ${worst_body[1]['avg_pnl']:.3f}, n={worst_body[1]['n']})")
    elif len(final) < 30:
        emit(f"  INCONCLUSIVE -- analysis set too small (n={len(final)})")
    else:
        emit(f"  INCONCLUSIVE -- small range (range ${body_range:.3f})")

    # FINDING 3
    emit("\nFINDING 3: Best quality combination observed")
    valid_combos = [(b, bt, s, r) for b, bt, s, r in all_combos if s["n"] >= 5]
    if valid_combos:
        valid_combos.sort(key=lambda x: x[2]["avg_pnl"], reverse=True)
        b, bt, s, _ = valid_combos[0]
        emit(f"  Best: bars={b}, body={bt}")
        emit(f"  n={s['n']}, WR={s['wr']:.1f}%, avg_pnl=${s['avg_pnl']:.3f}")
        lift = s["avg_pnl"] - baseline["avg_pnl"]
        emit(f"  Lift over baseline: ${lift:.3f}")
    else:
        emit(f"  No combination with n>=5 found")

    # FINDING 4
    emit("\nFINDING 4: Session interaction with quality signal")
    if high_quality:
        hq_asla = [r for r in high_quality if r["session"] in ("ASIAN", "LONDON")]
        hq_ny = [r for r in high_quality if r["session"] in ("NY_OVERLAP", "NY_CLOSE")]
        s_asla = compute_stats(hq_asla)
        s_ny = compute_stats(hq_ny)
        emit(f"  High quality + ASIAN/LONDON: n={s_asla['n']}, avg=${s_asla['avg_pnl']:.3f}")
        emit(f"  High quality + NY sessions: n={s_ny['n']}, avg=${s_ny['avg_pnl']:.3f}")
        if s_asla["n"] >= 5 and s_ny["n"] >= 5:
            if s_asla["avg_pnl"] > s_ny["avg_pnl"]:
                emit(f"  -> ASIAN/LONDON amplifies quality signal")
            else:
                emit(f"  -> Quality signal does not compound with session filter")
        else:
            emit(f"  -> INCONCLUSIVE (insufficient n)")
    else:
        emit(f"  INCONCLUSIVE -- no high quality (bars>=2) fills in analysis set")

    # FINDING 5
    emit("\nFINDING 5: Distribution of fire quality across all events")
    emit(f"  {bars_2plus}/{total} ({bars_2plus/total*100:.1f}%) fires have bars>=2")
    emit(f"  {body_low}/{total} ({body_low/total*100:.1f}%) fires have body_ratio<0.35")
    emit(f"  {both}/{total} ({both/total*100:.1f}%) fires have BOTH (high-confidence sweeps)")
    emit(f"  Most common profile: {most_common_bar[0]} bars, body_ratio median {med_ratio:.3f}")

    # FINDING 6
    emit("\nFINDING 6: Phase 3 go/no-go recommendation")
    combined_2plus = [r["mt5_profit"] for r in final if r["committed_reversal_bars"] >= 2 and r["mt5_profit"] is not None]
    combined_avg = statistics.mean(combined_2plus) if combined_2plus else float("nan")
    combined_n = len(combined_2plus)

    emit(f"  committed_reversal_bars >= 2: n={combined_n}, avg_pnl=${combined_avg:.3f}")
    emit(f"  p-value: {p_val}")

    avg_positive = combined_avg > 0 if combined_avg == combined_avg else False
    p_sig = p_val == p_val and p_val < 0.10

    if avg_positive and p_sig:
        emit(f"\n  >>> PROCEED with Phase 3 rebuild")
        emit(f"  bars>=2 avg_pnl > $0 AND p-value < 0.10")
    elif avg_positive:
        emit(f"\n  >>> PROCEED WITH CAUTION")
        emit(f"  avg_pnl > $0 but p-value >= 0.10. Signal exists but weak statistical confidence.")
    elif p_sig:
        emit(f"\n  >>> PAUSE -- p-value < 0.10 but avg_pnl <= $0")
        emit(f"  Statistically significant but negative. Investigate at deeper level.")
    else:
        emit(f"\n  >>> PAUSE Phase 3")
        emit(f"  No meaningful difference between quality buckets. Investigate at deeper level first.")

    emit("\n" + "=" * 78)

    # ── Save ──
    _save(out, OUTPUT_TXT)
    _save_csv(final + still_open, OUTPUT_CSV)

    print(f"\nOutputs saved to:")
    print(f"  {OUTPUT_TXT}")
    print(f"  {OUTPUT_CSV}")


def _save(lines, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _save_csv(rows, path):
    if not rows:
        return
    fields = ["fire_timestamp", "probe_direction", "committed_reversal_bars",
              "trigger_bar_body_ratio", "atr_at_fire", "audit_fill_price",
              "mt5_profit", "mt5_hold_minutes", "session", "matched_to_mt5"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
