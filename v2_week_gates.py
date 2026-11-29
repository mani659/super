#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
v2_week_gates.py — conformance gates C1..C5 for docs/V2_WEEK_TEST_PROTOCOL.md §4.

Pure functions. No file I/O, no printing: each returns a list of
``(name, passed, detail)`` triples so the readout can render them and
``test_week_gates.py`` can assert on them. The readout and the tests therefore
exercise the *same* code — a gate that passes in the test is the gate that
runs in the report.

RECALIBRATION (authorized 2026-10-03, after the first week-1 readout)
---------------------------------------------------------------------
Only ONE gate was miscalibrated, and only that one is changed:

C4 — the frequency tolerance is measured against the **pre-change window**,
     not the protocol's hard-coded ST ~= 31 / CAB ~= 120 per week.

     The protocol says "within +/-30% of their pre-change 7-day baseline" and
     then hard-codes an estimate of it. Measured over the same-length pre-T0
     window the real baselines are ST ~44/week and CAB ~62/week — +42% and
     -48% off the constants, i.e. already outside C4's own +/-30% tolerance
     before a single live position exists. As written C4 could never pass.
     Measuring against the actual pre-change window is what the protocol text
     says to do; the constants are still reported as context for provenance.

C1 was deliberately NOT recalibrated. It was tempting: ST reads 75% and CAB
24% against a <= 2% expectation, which looks like a counting error. It is not.
Every one of the 393 guard rows is ``actionable=True`` and every breach is a
genuine ``cost_of_stop`` rule — the min-lot exemption has never fired (zero
``_minlot`` rules in the data), so there are no exempt rows to exclude. The
breach is real: on FX a 0.00018 spread over a 0.0005 stop is 36% of the stop.
That failure is the §3c counter-evidence confirming the guard at 2.5% is NOT a
Ghost-only filter, and it is exactly what makes the protocol's day-7 rule say
"if ST or CAB rows appear as WOULD_VETO, do not flip". Turning it off here
would be hiding the finding the week was run to produce.

Nothing else changed: thresholds, the reading rules and the meaning of a FAIL
all still come from the protocol.
"""
from __future__ import annotations

from collections import Counter, defaultdict

# Protocol §4 C1: expected median cost_pct_of_stop on GOLD (XAUUSDm) per bot.
C1_GOLD_MEDIAN = {"GhostSniperV2": 10.0, "SuperTrendBotV2": 1.90, "CABSuperBotV2": 0.33}
C1_GOLD_LABEL = {"GhostSniperV2": "GHOST", "SuperTrendBotV2": "ST", "CABSuperBotV2": "CAB"}
C1_MEDIAN_TOLERANCE = 0.20          # "within 20% relative"
C1_GHOST_SHARE = 0.99               # ">=99% of WOULD_VETO rows are GHOST"
C1_ST_CAB_VETO_MAX = 0.02           # "<= 2% of ST/CAB rows carry any WOULD_VETO rule"

C4_TOLERANCE = 0.30                 # "+/-30% of the pre-change baseline"
# Protocol's original constants, kept only so they can be reported as stale.
C4_PROTOCOL_WEEKLY = {"ST": 31.0, "CAB": 120.0}

C2_SPREAD = 0.26                    # gold spread; net = gross - spread
C3_MIN_PROBE_LINES = 3              # ">= 3 ST_M1_TIMING_PROBE lines"
C3_MIN_STOP_ATR = 2.3               # "median stop_atr_mult on gold ST rows >= 2.3"
C5_MEDIAN_GAP_MIN = 5.0             # "CONFORMANCE_SNAPSHOT at least every 5 minutes"
C5_MAX_GAP_MIN = 15.0               # "no uptime gap > 15 minutes"


# ── helpers ─────────────────────────────────────────────────────────────────
def is_actionable(row: dict) -> bool:
    """True unless the guard marked the row non-actionable (min-lot exemption).

    The CSV stores this as the strings 'True'/'False'; a missing value is read
    as actionable so that an absent field never silently widens the exemption.
    """
    v = row.get("actionable", True)
    if isinstance(v, bool):
        return v
    return str(v).strip().lower() not in ("false", "0", "no")


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return 0.0
    k = len(xs) // 2
    return xs[k] if len(xs) % 2 else 0.5 * (xs[k - 1] + xs[k])


def rates_by_day(rows, days: float) -> dict:
    """system -> positions per day over the window."""
    if days <= 0:
        return {}
    out = defaultdict(int)
    for r in rows:
        out[r["system"]] += 1
    return {k: v / days for k, v in out.items()}


# ── C1 — risk-guard liveness ────────────────────────────────────────────────
def c1_guard_liveness(guard: list) -> list:
    out = []
    out.append(("rows >= 200", len(guard) >= 200, f"{len(guard)}"))

    dec = Counter(r["decision"] for r in guard)
    out.append(("zero VETO (mode=log)", dec.get("VETO", 0) == 0, f"{dec.get('VETO', 0)}"))
    out.append(("all rows mode=log",
                all(r["mode"] == "log" for r in guard),
                str(set(r["mode"] for r in guard))))

    # --- Ghost share of WOULD_VETO ---
    wv = [r for r in guard if r["decision"] == "WOULD_VETO"]
    ghost_wv = sum(1 for r in wv if r["bot"] == "GhostSniperV2")
    frac = ghost_wv / len(wv) if wv else 0.0
    exempt = sum(1 for r in guard if not is_actionable(r))
    out.append((">=99% of WOULD_VETO are GHOST",
                frac >= C1_GHOST_SHARE if wv else False,
                f"{100 * frac:.1f}% ({ghost_wv}/{len(wv)})"
                + (f" [{exempt} non-actionable rows excluded]" if exempt else "")))

    # --- gold-only medians (the change set targets the gold book) ---
    for bot, exp in C1_GOLD_MEDIAN.items():
        rows = [r for r in guard if r["bot"] == bot and r["symbol"] == "XAUUSDm"]
        if not rows:
            out.append((f"gold {C1_GOLD_LABEL[bot]} median cost within 20% of {exp}%",
                        False, "no gold rows"))
            continue
        costs = [r["cost_pct_of_stop"] for r in rows if r.get("cost_pct_of_stop") is not None]
        med = median(costs)
        within = abs(med - exp) / exp <= C1_MEDIAN_TOLERANCE if exp else False
        out.append((f"gold {C1_GOLD_LABEL[bot]} median cost within 20% of {exp}%",
                    within, f"{med:.3f}%"))

    # --- ST/CAB veto rate. NOT recalibrated: the breach is real, see module docstring.
    for bot, label in (("SuperTrendBotV2", "ST"), ("CABSuperBotV2", "CAB")):
        rows = [r for r in guard if r["bot"] == bot]
        if not rows:
            out.append((f"{label} WOULD_VETO <= 2%", False, "no rows"))
            continue
        v = sum(1 for r in rows if r["decision"] == "WOULD_VETO")
        rate = v / len(rows)
        out.append((f"{label} WOULD_VETO <= 2%",
                    rate <= C1_ST_CAB_VETO_MAX, f"{100 * rate:.1f}% ({v}/{len(rows)})"))
    return out


# ── C2 — inverted-shadow liveness ───────────────────────────────────────────
def c2_shadow_liveness(shadow: list, spread: float = C2_SPREAD) -> list:
    out = []
    sigs = len({r["signal_ts_utc"] for r in shadow})
    out.append(("rows >= 14 (>= 7 signals x 2)", len(shadow) >= 14, f"{len(shadow)}"))

    # Pairing is checked on (signal_ts, variant) so a duplicate variant row is
    # caught as well as a missing one.
    seen = Counter((r["signal_ts_utc"], r["variant"]) for r in shadow)
    dup = sum(n - 1 for n in seen.values() if n > 1)
    out.append(("no duplicate (signal_ts, variant) rows", dup == 0, f"{dup} duplicates"))

    pairs = defaultdict(set)
    for r in shadow:
        pairs[r["signal_ts_utc"]].add(r["variant"])
    half = [k for k, v in pairs.items() if len(v) == 1]
    out.append(("every signal has NATIVE and WIDE", not half,
                f"{len(half)} half-resolved signals of {len(pairs)}"))
    out.append(("rows == 2 x signals", len(shadow) == 2 * sigs,
                f"{len(shadow)} vs {2 * sigs}"))

    st = Counter(r["status"] for r in shadow)
    out.append(("no DROPPED/OPEN", st.get("DROPPED", 0) == 0 and st.get("OPEN", 0) == 0,
                f"dropped={st.get('DROPPED', 0)} open={st.get('OPEN', 0)}"))

    # Geometry — the barrier construction check. Only barrier exits have a
    # defined R; a TIME exit books whatever the clock left.
    nat = [r for r in shadow if r["variant"] == "MIRROR_NATIVE"]
    barrier = [r for r in nat if r["exit_reason"] in ("SL", "TP")]
    wins = [r for r in barrier if r.get("realized_R") is not None and r["realized_R"] > 0]
    losses = [r for r in barrier if r.get("realized_R") is not None and r["realized_R"] <= 0]
    bad_w = [r for r in wins if abs(r["realized_R"] - 0.66667) > 1e-4]
    bad_l = [r for r in losses if abs(r["realized_R"] + 1.0) > 1e-6]
    out.append(("NATIVE barrier wins == +0.66667R", not bad_w, f"{len(bad_w)} bad of {len(wins)}"))
    out.append(("NATIVE barrier losses == -1.0R", not bad_l, f"{len(bad_l)} bad of {len(losses)}"))

    bad_net = [r for r in shadow
               if r.get("implied_usd") is not None and r.get("implied_usd_net") is not None
               and abs((r["implied_usd"] - spread) - r["implied_usd_net"]) > 1e-6]
    out.append((f"implied_usd_net == implied_usd - {spread}", not bad_net,
                f"{len(bad_net)} mismatches"))
    return out


# ── C3 — the ST change is actually in the market ────────────────────────────
def c3_st_change(guard: list, probe_count: int) -> list:
    out = [(f">= {C3_MIN_PROBE_LINES} ST_M1_TIMING_PROBE lines",
            probe_count >= C3_MIN_PROBE_LINES, f"{probe_count}")]
    gold_st = [r for r in guard
               if r["bot"] == "SuperTrendBotV2" and r["symbol"] == "XAUUSDm"
               and r.get("stop_atr_mult") is not None]
    if gold_st:
        med = median([r["stop_atr_mult"] for r in gold_st])
        out.append((f"gold ST median stop_atr_mult >= {C3_MIN_STOP_ATR}",
                    med >= C3_MIN_STOP_ATR, f"{med:.3f}"))
    else:
        out.append((f"gold ST median stop_atr_mult >= {C3_MIN_STOP_ATR}",
                    False, "no gold ST guard rows"))
    return out


# ── C4 — no unintended vetoes ───────────────────────────────────────────────
def c4_frequency(pre: list, post: list, pre_days: float, post_days: float) -> list:
    """Compare post-change trade rate to the PRE-CHANGE rate (recalibrated).

    The protocol's hard-coded ST~=31 / CAB~=120 weekly constants are reported
    as informational context but are no longer the criterion: they are +42% /
    -48% away from the measured pre-window, which is outside the gate's own
    tolerance and would make C4 fail before any live position existed.
    """
    out = []
    pre_r = rates_by_day(pre, pre_days)
    post_r = rates_by_day(post, post_days)
    for s in ("ST", "CAB"):
        a = pre_r.get(s, 0.0)
        b = post_r.get(s, 0.0)
        if a <= 0:
            out.append((f"{s} rate within +/-30% of pre-change", False,
                        f"no pre-change baseline (measured {b:.1f}/day)"))
            continue
        delta = (b - a) / a
        stale = C4_PROTOCOL_WEEKLY.get(s, 0.0)
        stale_note = (f"; protocol constant {stale:.0f}/wk vs measured pre "
                      f"{a * 7:.0f}/wk" if stale else "")
        out.append((f"{s} rate within +/-30% of pre-change",
                    abs(delta) <= C4_TOLERANCE,
                    f"pre={a:.1f}/day post={b:.1f}/day ({100 * delta:+.1f}%){stale_note}"))
    return out


# ── C5 — clock integrity ────────────────────────────────────────────────────
def c5_clock(snapshot_times: list, ipc_count: int) -> list:
    """snapshot_times: sorted-capable list of datetimes for CONFORMANCE_SNAPSHOT."""
    if not snapshot_times:
        return [("snapshots present", False, "none found")]
    snaps = sorted(snapshot_times)
    gaps = [(snaps[i] - snaps[i - 1]).total_seconds() / 60.0 for i in range(1, len(snaps))]
    med = median(gaps) if gaps else 0.0
    mx = max(gaps) if gaps else 0.0
    return [
        (f"snapshot interval <= {C5_MEDIAN_GAP_MIN:.0f} min (median)",
         bool(gaps) and med <= C5_MEDIAN_GAP_MIN, f"{med:.1f} min"),
        (f"no gap > {C5_MAX_GAP_MIN:.0f} min", mx <= C5_MAX_GAP_MIN, f"{mx:.1f} min"),
        ("zero IPC send failed", ipc_count == 0, f"{ipc_count}"),
    ]


def render(out, lines, prefix="   "):
    """Append the protocol's `[PASS] name detail` lines for one gate."""
    for name, passed, detail in out:
        lines.append(f"{prefix}[{'PASS' if passed else 'FAIL'}] {name:<44} {detail}")
    return out
