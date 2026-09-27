"""
Ghost 202 Fire Quality Split Analysis
======================================
Standalone research script. Zero connection to running bot code.
Read-only on all files. No imports from the Super/ project modules.

Purpose: Determine whether Ghost 202 sweep quality at trigger time is
predictive of trade outcome. This is the causal mechanism validation gate.

Output: research/ghost_fire_quality_analysis.txt
        research/ghost_fire_quality_matched.csv
"""

import re
import os
import glob
import csv
import datetime as dt
import statistics
import random

# ── Config ──────────────────────────────────────────────────────────────────
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
LOG_DIRS = [
    os.path.join(SCRIPT_DIR, "logs"),
    os.path.join(SCRIPT_DIR, "logs", "old logs"),
]
MT5_FILES = [
    os.path.join(SCRIPT_DIR, "ReportHistory-474167713.html"),
    os.path.join(SCRIPT_DIR, "archive_20260816", "ReportHistory-474167713.html"),
]
OUTPUT_DIR = os.path.join(SCRIPT_DIR, "research")
OUTPUT_TXT = os.path.join(OUTPUT_DIR, "ghost_fire_quality_analysis.txt")
OUTPUT_CSV = os.path.join(OUTPUT_DIR, "ghost_fire_quality_matched.csv")

MATCH_WINDOW_SECONDS = 90
PERMUTATION_N = 1000
MAGIC_202 = "SNIPER_R"  # MT5 HTML export uses text label for magic 202

# Session boundaries (canonical ghost_sniper.get_session() hours UTC)
# ASIAN: 21-07, LONDON: 08-11, NY_OVERLAP: 12-15, NY_CLOSE: 16-20
def classify_session(utc_hour):
    if 8 <= utc_hour <= 11:
        return "LONDON"
    elif 12 <= utc_hour <= 15:
        return "NY_OVERLAP"
    elif 16 <= utc_hour <= 20:
        return "NY_CLOSE"
    else:
        return "ASIAN"


# ── STEP 1: Extract GHOST_FIRE_QUALITY events ──────────────────────────────

FIRE_PATTERN = re.compile(
    r"(\d{4}-\d{2}-\d{2}\s+\d{2}:\d{2}:\d{2},\d{3})"
    r".*GHOST_FIRE_QUALITY\s*\|\s*(UP_PROBE|DOWN_PROBE)"
    r"\s*\|\s*committed_reversal_bars=(\d+)/3"
    r"\s*\|\s*trigger_bar_body_ratio=([\d.]+)"
    r"\s*\|\s*atr=([\d.]+)"
)


def parse_timestamp(ts_str):
    """Parse '2026-09-21 06:26:02,265' -> datetime."""
    return dt.datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S,%f")


def extract_fire_events():
    """Scan all log files for GHOST_FIRE_QUALITY lines."""
    events = []
    seen_timestamps = set()

    for log_dir in LOG_DIRS:
        if not os.path.isdir(log_dir):
            continue
        for log_file in glob.glob(os.path.join(log_dir, "*.log*")):
            try:
                with open(log_file, encoding="utf-8", errors="replace") as f:
                    for line in f:
                        if "GHOST_FIRE_QUALITY" not in line:
                            continue
                        m = FIRE_PATTERN.search(line)
                        if not m:
                            continue
                        ts = parse_timestamp(m.group(1))
                        ts_key = ts.strftime("%Y-%m-%d %H:%M:%S,%f")
                        if ts_key in seen_timestamps:
                            continue
                        seen_timestamps.add(ts_key)
                        events.append({
                            "timestamp": ts,
                            "probe_direction": m.group(2),
                            "committed_reversal_bars": int(m.group(3)),
                            "trigger_bar_body_ratio": float(m.group(4)),
                            "atr_at_fire": float(m.group(5)),
                        })
            except Exception:
                continue

    events.sort(key=lambda e: e["timestamp"])
    return events


# ── STEP 2: Load MT5 HTML export (magic 202 positions) ─────────────────────

def load_mt5_positions():
    """Parse MT5 HTML export for magic 202 closed positions."""
    positions = []
    for html_path in MT5_FILES:
        if not os.path.isfile(html_path):
            continue
        try:
            with open(html_path, encoding="utf-16", errors="replace") as f:
                raw = f.read()
        except Exception:
            continue

        # Minimal HTML table parser (no BeautifulSoup dependency)
        # Find <table>...</table> content
        table_match = re.search(r"<table[^>]*>(.*?)</table>", raw, re.DOTALL | re.IGNORECASE)
        if not table_match:
            continue
        table_html = table_match.group(1)

        for tr_match in re.finditer(r"<tr[^>]*>(.*?)</tr>", table_html, re.DOTALL | re.IGNORECASE):
            cells = re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", tr_match.group(1), re.DOTALL | re.IGNORECASE)
            cells = [re.sub(r"<[^>]+>", "", c).strip() for c in cells]

            # Position rows: 14 columns, magic column == "202"
            if len(cells) == 14 and cells[4] == MAGIC_202:
                try:
                    positions.append({
                        "open_time": dt.datetime.strptime(cells[0], "%Y.%m.%d %H:%M:%S"),
                        "ticket": cells[1],
                        "symbol": cells[2],
                        "type": cells[3],
                        "volume": float(cells[5]),
                        "open_price": float(cells[6]),
                        "sl": float(cells[7]) if cells[7] else None,
                        "close_time": dt.datetime.strptime(cells[9], "%Y.%m.%d %H:%M:%S"),
                        "close_price": float(cells[10]) if cells[10] else None,
                        "profit": float(cells[13]),
                    })
                except (ValueError, IndexError):
                    continue

    # Dedupe by ticket
    seen = set()
    uniq = []
    for p in positions:
        if p["ticket"] in seen:
            continue
        seen.add(p["ticket"])
        uniq.append(p)
    return uniq


# ── STEP 3: Join fire events to MT5 positions ──────────────────────────────

def join_events_to_positions(events, positions):
    """Match fire events to MT5 positions by timestamp proximity."""
    matched = []
    unmatched_events = []
    unmatched_positions = list(positions)

    for ev in events:
        best_pos = None
        best_delta = None
        for pos in unmatched_positions:
            delta = abs((pos["open_time"] - ev["timestamp"]).total_seconds())
            if delta <= MATCH_WINDOW_SECONDS and (best_delta is None or delta < best_delta):
                best_pos = pos
                best_delta = delta
        if best_pos:
            hold_minutes = (best_pos["close_time"] - best_pos["open_time"]).total_seconds() / 60.0
            matched.append({
                "fire_timestamp": ev["timestamp"].strftime("%Y-%m-%d %H:%M:%S"),
                "probe_direction": ev["probe_direction"],
                "committed_reversal_bars": ev["committed_reversal_bars"],
                "trigger_bar_body_ratio": ev["trigger_bar_body_ratio"],
                "atr_at_fire": ev["atr_at_fire"],
                "mt5_ticket": best_pos["ticket"],
                "mt5_profit": best_pos["profit"],
                "mt5_hold_duration_minutes": round(hold_minutes, 1),
                "session": classify_session(ev["timestamp"].hour),
            })
            unmatched_positions.remove(best_pos)
        else:
            unmatched_events.append(ev)

    return matched, unmatched_events, unmatched_positions


# ── STEP 4: Analysis helpers ────────────────────────────────────────────────

def compute_stats(rows):
    """Compute n, WR%, avg_pnl, total_pnl, median_hold for a list of dicts."""
    if not rows:
        return {"n": 0, "wr": float("nan"), "avg_pnl": float("nan"),
                "total_pnl": 0.0, "median_hold": float("nan")}
    n = len(rows)
    wins = sum(1 for r in rows if r["mt5_profit"] > 0)
    total = sum(r["mt5_profit"] for r in rows)
    avg = total / n
    holds = [r["mt5_hold_duration_minutes"] for r in rows]
    med = statistics.median(holds) if holds else float("nan")
    return {"n": n, "wr": round(wins / n * 100, 1), "avg_pnl": round(avg, 3),
            "total_pnl": round(total, 2), "median_hold": round(med, 1)}


def permutation_test(group_a_pnls, group_b_pnls, n_perm=PERMUTATION_N):
    """Two-sample permutation test. Returns (observed_diff, p_value)."""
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


# ── MAIN ────────────────────────────────────────────────────────────────────

def main():
    os.makedirs(OUTPUT_DIR, exist_ok=True)
    out_lines = []

    def emit(s=""):
        out_lines.append(s)
        print(s)

    emit("=" * 78)
    emit("GHOST 202 FIRE QUALITY SPLIT ANALYSIS")
    emit(f"Generated: {dt.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    emit("=" * 78)

    # ── Step 1 ──
    emit("\nSTEP 1 -- EXTRACT GHOST_FIRE_QUALITY EVENTS")
    events = extract_fire_events()
    emit(f"  Total GHOST_FIRE_QUALITY events found: {len(events)}")
    if events:
        emit(f"  Date range: {events[0]['timestamp']} -> {events[-1]['timestamp']}")

    # Distribution of committed_reversal_bars
    bar_dist = {}
    for ev in events:
        b = ev["committed_reversal_bars"]
        bar_dist[b] = bar_dist.get(b, 0) + 1
    emit(f"  committed_reversal_bars distribution:")
    for b in sorted(bar_dist):
        emit(f"    {b} bars: {bar_dist[b]}")

    # Distribution of trigger_bar_body_ratio (quartiles)
    ratios = sorted([ev["trigger_bar_body_ratio"] for ev in events])
    if ratios:
        q1 = ratios[len(ratios) // 4]
        q2 = ratios[len(ratios) // 2]
        q3 = ratios[3 * len(ratios) // 4]
        emit(f"  trigger_bar_body_ratio quartiles:")
        emit(f"    min={ratios[0]:.3f}  Q1={q1:.3f}  median={q2:.3f}  Q3={q3:.3f}  max={ratios[-1]:.3f}")

    # ── Step 2 ──
    emit("\nSTEP 2 -- JOIN TO MT5 OUTCOMES")
    positions = load_mt5_positions()
    emit(f"  MT5 magic 202 closed positions loaded: {len(positions)}")
    if positions:
        emit(f"  Date range: {positions[0]['open_time']} -> {positions[-1]['open_time']}")

    matched, unmatched_ev, unmatched_pos = join_events_to_positions(events, positions)
    match_rate = len(matched) / len(events) * 100 if events else 0
    emit(f"  Matched pairs: {len(matched)}")
    emit(f"  Unmatched fire events: {len(unmatched_ev)}")
    emit(f"  Unmatched MT5 positions: {len(unmatched_pos)}")
    emit(f"  Match rate: {match_rate:.1f}%")

    if match_rate < 20:
        emit("\n  WARNING: Match rate < 20%. Likely cause: timestamp mismatch,")
        emit("  missing log window, or broker clock offset. Do not proceed.")
        _save_output(out_lines, OUTPUT_TXT)
        return
    if match_rate < 50:
        emit("\n  WARNING: Match rate < 50%. Results may be unreliable.")
        emit("  Check for broker clock offset between log timestamps and MT5 open times.")

    # ── Step 3 ──
    emit("\nSTEP 3 -- SWEEP QUALITY SPLIT ANALYSIS")

    # TABLE A -- By committed_reversal_bars
    emit("\n  TABLE A -- By committed_reversal_bars")
    emit(f"  {'bars':>4} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9} | {'total_pnl':>10} | {'med_hold':>8}")
    emit(f"  {'-'*4}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}-+-{'-'*10}-+-{'-'*8}")
    bar_groups = {}
    for b in sorted(bar_dist):
        rows = [r for r in matched if r["committed_reversal_bars"] == b]
        bar_groups[b] = rows
        s = compute_stats(rows)
        emit(f"  {b:>4} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f} | {s['total_pnl']:>10.2f} | {s['median_hold']:>7.1f}")

    # TABLE B -- By trigger_bar_body_ratio bucket
    emit("\n  TABLE B -- By trigger_bar_body_ratio bucket")
    emit(f"  {'bucket':>8} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9} | {'total_pnl':>10} | {'med_hold':>8}")
    emit(f"  {'-'*8}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}-+-{'-'*10}-+-{'-'*8}")

    def body_bucket(ratio):
        if ratio < 0.35:
            return "LOW"
        elif ratio <= 0.65:
            return "MID"
        else:
            return "HIGH"

    body_groups = {"LOW": [], "MID": [], "HIGH": []}
    for r in matched:
        body_groups[body_bucket(r["trigger_bar_body_ratio"])].append(r)

    for bucket in ["LOW", "MID", "HIGH"]:
        s = compute_stats(body_groups[bucket])
        emit(f"  {bucket:>8} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f} | {s['total_pnl']:>10.2f} | {s['median_hold']:>7.1f}")

    # ── Step 4 ──
    emit("\nSTEP 4 -- INTERACTION GRID")
    emit("  4 bar values x 3 body ratio buckets = 12 combinations\n")

    baseline = compute_stats(matched)
    emit(f"  BASELINE (all fills): n={baseline['n']}, WR={baseline['wr']:.1f}%, avg_pnl=${baseline['avg_pnl']:.3f}")

    emit(f"\n  {'bars':>4} x {'bucket':>4} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9}")
    emit(f"  {'-'*4}-+-{'-'*4}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}")

    positive_combos = []
    negative_combos = []

    for b in sorted(bar_dist):
        for bucket in ["LOW", "MID", "HIGH"]:
            rows = [r for r in matched if r["committed_reversal_bars"] == b
                    and body_bucket(r["trigger_bar_body_ratio"]) == bucket]
            s = compute_stats(rows)
            flag = ""
            if s["n"] >= 10:
                if s["avg_pnl"] > 0:
                    flag = " <<<< FLAGGED POSITIVE"
                    positive_combos.append((b, bucket, s))
                elif s["avg_pnl"] < -0.50:
                    flag = " <<<< FLAGGED NEGATIVE"
                    negative_combos.append((b, bucket, s))
            emit(f"  {b:>4} x {bucket:>4} | {s['n']:>4} | {s['wr']:>5.1f}% | {s['avg_pnl']:>9.3f}{flag}")

    # ── Step 5 ──
    emit("\nSTEP 5 -- REGIME INTERACTION")
    emit("  Top 2 quality combinations (highest avg_pnl, n>=10) split by session and direction\n")

    # Sort positive combos by avg_pnl, then take top 2
    all_combos = []
    for b in sorted(bar_dist):
        for bucket in ["LOW", "MID", "HIGH"]:
            rows = [r for r in matched if r["committed_reversal_bars"] == b
                    and body_bucket(r["trigger_bar_body_ratio"]) == bucket]
            s = compute_stats(rows)
            if s["n"] >= 10:
                all_combos.append((b, bucket, s, rows))
    all_combos.sort(key=lambda x: x[2]["avg_pnl"], reverse=True)

    top_combos = all_combos[:2]
    if not top_combos:
        emit("  No combination with n>=10 found. Skipping regime interaction.")
    else:
        for i, (b, bucket, s, rows) in enumerate(top_combos, 1):
            emit(f"  === Combination {i}: bars={b}, body={bucket} (n={s['n']}, avg=${s['avg_pnl']:.3f}) ===\n")

            # By session
            emit(f"  {'session':>12} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9}")
            emit(f"  {'-'*12}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}")
            for sess in ["ASIAN", "LONDON", "NY_OVERLAP", "NY_CLOSE"]:
                sess_rows = [r for r in rows if r["session"] == sess]
                ss = compute_stats(sess_rows)
                emit(f"  {sess:>12} | {ss['n']:>4} | {ss['wr']:>5.1f}% | {ss['avg_pnl']:>9.3f}")

            # By direction
            emit(f"\n  {'direction':>12} | {'n':>4} | {'WR%':>6} | {'avg_pnl':>9}")
            emit(f"  {'-'*12}-+-{'-'*4}-+-{'-'*6}-+-{'-'*9}")
            for d in ["UP_PROBE", "DOWN_PROBE"]:
                dir_rows = [r for r in rows if r["probe_direction"] == d]
                ds = compute_stats(dir_rows)
                emit(f"  {d:>12} | {ds['n']:>4} | {ds['wr']:>5.1f}% | {ds['avg_pnl']:>9.3f}")
            emit("")

    # ── Step 6 ──
    emit("\nSTEP 6 -- STATISTICAL SIGNIFICANCE CHECK")
    emit("  Primary split: committed_reversal_bars 0 vs 2+\n")

    group_0 = [r["mt5_profit"] for r in matched if r["committed_reversal_bars"] == 0]
    group_2plus = [r["mt5_profit"] for r in matched if r["committed_reversal_bars"] >= 2]

    if not group_0 or not group_2plus:
        emit("  Cannot run permutation test: one or both groups empty.")
        emit(f"    group 0 bars: n={len(group_0)}")
        emit(f"    group 2+ bars: n={len(group_2plus)}")
        obs_diff, p_val = float("nan"), float("nan")
    else:
        emit(f"  group 0 bars: n={len(group_0)}, avg=${statistics.mean(group_0):.3f}")
        emit(f"  group 2+ bars: n={len(group_2plus)}, avg=${statistics.mean(group_2plus):.3f}")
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
    emit("\nSTEP 7 -- FINDINGS SUMMARY")
    emit("=" * 78)

    # FINDING 1
    emit("\nFINDING 1: Is committed_reversal_bars predictive?")
    bar_avg = {}
    for b in sorted(bar_dist):
        rows = [r for r in matched if r["committed_reversal_bars"] == b]
        s = compute_stats(rows)
        bar_avg[b] = s
    best_bar = max(bar_avg.items(), key=lambda x: x[1]["avg_pnl"])
    worst_bar = min(bar_avg.items(), key=lambda x: x[1]["avg_pnl"])

    if len(bar_dist) >= 2:
        avg_range = best_bar[1]["avg_pnl"] - worst_bar[1]["avg_pnl"]
        if avg_range > 0.15:
            emit(f"  YES -- material difference across bar values (range ${avg_range:.3f})")
            emit(f"  Best: {best_bar[0]} bars (avg ${best_bar[1]['avg_pnl']:.3f}, n={best_bar[1]['n']})")
            emit(f"  Worst: {worst_bar[0]} bars (avg ${worst_bar[1]['avg_pnl']:.3f}, n={worst_bar[1]['n']})")
        else:
            emit(f"  INCONCLUSIVE -- small range across bar values (range ${avg_range:.3f})")
    else:
        emit(f"  INCONCLUSIVE -- only one bar value present")

    # FINDING 2
    emit("\nFINDING 2: Is trigger_bar_body_ratio predictive?")
    body_avg = {}
    for bucket in ["LOW", "MID", "HIGH"]:
        s = compute_stats(body_groups[bucket])
        body_avg[bucket] = s
    best_body = max(body_avg.items(), key=lambda x: x[1]["avg_pnl"])
    worst_body = min(body_avg.items(), key=lambda x: x[1]["avg_pnl"])

    body_range = best_body[1]["avg_pnl"] - worst_body[1]["avg_pnl"]
    if body_range > 0.15:
        emit(f"  YES -- material difference across body ratio buckets (range ${body_range:.3f})")
        emit(f"  Best: {best_body[0]} (avg ${best_body[1]['avg_pnl']:.3f}, n={best_body[1]['n']})")
        emit(f"  Worst: {worst_body[0]} (avg ${worst_body[1]['avg_pnl']:.3f}, n={worst_body[1]['n']})")
    else:
        emit(f"  INCONCLUSIVE -- small range across body ratio buckets (range ${body_range:.3f})")

    # FINDING 3
    emit("\nFINDING 3: Best observed quality combination")
    if top_combos:
        b, bucket, s, _ = top_combos[0]
        emit(f"  Best: bars={b}, body={bucket}")
        emit(f"  n={s['n']}, WR={s['wr']:.1f}%, avg_pnl=${s['avg_pnl']:.3f}")
        emit(f"  Baseline avg_pnl: ${baseline['avg_pnl']:.3f}")
        lift = s["avg_pnl"] - baseline["avg_pnl"]
        emit(f"  Lift over baseline: ${lift:.3f}")
    else:
        emit(f"  No combination with n>=10 found")

    # FINDING 4
    emit("\nFINDING 4: Does quality signal compound with session filter?")
    if top_combos:
        b, bucket, s, rows = top_combos[0]
        asla_rows = [r for r in rows if r["session"] in ("ASIAN", "LONDON")]
        ny_rows = [r for r in rows if r["session"] in ("NY_OVERLAP", "NY_CLOSE")]
        s_asla = compute_stats(asla_rows)
        s_ny = compute_stats(ny_rows)
        emit(f"  Best quality + ASIAN/LONDON: n={s_asla['n']}, avg=${s_asla['avg_pnl']:.3f}")
        emit(f"  Best quality + NY sessions: n={s_ny['n']}, avg=${s_ny['avg_pnl']:.3f}")
        if s_asla["n"] >= 10 and s_ny["n"] >= 10:
            if s_asla["avg_pnl"] > s_ny["avg_pnl"] and s_asla["avg_pnl"] > 0:
                emit(f"  YES -- ASIAN/LONDON amplifies the quality signal")
            elif s_asla["avg_pnl"] > s_ny["avg_pnl"]:
                emit(f"  PARTIAL -- ASIAN/LONDON is better but not positive")
            else:
                emit(f"  NO -- quality signal does not compound with session filter")
        else:
            emit(f"  INCONCLUSIVE -- insufficient n in one or both session groups")
    else:
        emit(f"  INCONCLUSIVE -- no top combination identified")

    # FINDING 5
    emit("\nFINDING 5: Phase 3 go/no-go recommendation")
    bars_2plus_avg = bar_avg.get(2, bar_avg.get(3, {}))
    if isinstance(bars_2plus_avg, dict) and bars_2plus_avg.get("avg_pnl") is not None:
        # Also check bars 2+ combined
        combined_2plus = [r["mt5_profit"] for r in matched if r["committed_reversal_bars"] >= 2]
        combined_avg = statistics.mean(combined_2plus) if combined_2plus else float("nan")
        combined_n = len(combined_2plus)

        emit(f"  committed_reversal_bars >= 2: n={combined_n}, avg_pnl=${combined_avg:.3f}")
        emit(f"  p-value: {p_val}")

        avg_positive = combined_avg > 0
        p_sig = not (p_val != p_val) and p_val < 0.10  # not NaN and < 0.10

        if avg_positive and p_sig:
            emit(f"\n  >>> PROCEED with Phase 3 rebuild")
            emit(f"  bars>=2 avg_pnl > $0 AND p-value < 0.10")
        elif avg_positive:
            emit(f"\n  >>> CONDITIONAL PROCEED -- avg_pnl > $0 but p-value >= 0.10")
            emit(f"  Signal exists but statistical confidence is weak. Consider more data.")
        elif p_sig:
            emit(f"\n  >>> PAUSE -- p-value < 0.10 but avg_pnl <= $0")
            emit(f"  Statistically significant but negative. Investigate at deeper level.")
        else:
            emit(f"\n  >>> PAUSE Phase 3 -- neither threshold met")
            emit(f"  committed_reversal_bars does not produce positive avg_pnl.")
            emit(f"  Investigate at deeper level before rebuild.")
    else:
        emit(f"\n  >>> PAUSE -- insufficient data for recommendation")

    emit("\n" + "=" * 78)

    # ── Save outputs ──
    _save_output(out_lines, OUTPUT_TXT)
    _save_matched_csv(matched, OUTPUT_CSV)

    print(f"\nOutputs saved to:")
    print(f"  {OUTPUT_TXT}")
    print(f"  {OUTPUT_CSV}")


def _save_output(lines, path):
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def _save_matched_csv(matched, path):
    if not matched:
        return
    fieldnames = ["fire_timestamp", "probe_direction", "committed_reversal_bars",
                  "trigger_bar_body_ratio", "atr_at_fire", "mt5_ticket",
                  "mt5_profit", "mt5_hold_duration_minutes", "session"]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(matched)


if __name__ == "__main__":
    main()
