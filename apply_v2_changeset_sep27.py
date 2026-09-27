"""
Apply the authorized Sep 27 2026 V2 change-set blocks to config/config.json.

WHY A SCRIPT AND NOT AN EDIT
----------------------------
config/config.json is gitignored (.gitignore:78) and therefore invisible to the
repository's file tooling, and it is the live control surface for a running book.
This script is the auditable record of exactly which keys were added, it takes a
timestamped backup first, and it is idempotent — re-running it is a no-op.

It only ADDS keys. It never removes or reorders anything and never touches
accounts, symbols' existing values, or the switches block.

Usage:
    python apply_v2_changeset_sep27.py --dry-run    # show the diff, write nothing
    python apply_v2_changeset_sep27.py              # take backup, apply
"""

import argparse
import json
import os
import shutil
import sys
import tempfile
from datetime import datetime

CONFIG = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "config", "config.json")


def _atomic_write_json(path, data):
    """Crash-safe write: temp file in the same directory + os.replace, so
    readers (V1/V2 runtimes re-read this file live) can never observe a
    torn half-written config. (Audit Sep 28 2026: config.json is shared
    mutable state; plain open('w') leaves a torn file if the process dies
    mid-write. os.replace is atomic on both NTFS and POSIX. Concurrent
    human edits still need coordination — backups + merge-never-overwrites
    cover recovery, not lost-update.)"""
    d = os.path.dirname(os.path.abspath(path))
    fd, tmp = tempfile.mkstemp(dir=d, prefix=".tmp_config_",
                               suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise

GOLD = "XAUUSDm"

# ── R3: cost-aware risk guard ────────────────────────────────────────────────
# mode starts at "log": evaluate and record every verdict, veto nothing. The
# operator flips it to "enforce" by editing this one value; the guard re-reads
# the file on every call, so no restart is needed.
RISK_GUARD = {
    "_comment": (
        "Sep 27 2026 (V2 change R3). Passive entry veto: refuses NEW entries "
        "whose stop is too small relative to the live spread, or whose risk "
        "breaches the per-trade / per-symbol caps. It NEVER modifies order math. "
        "Modes: off = no-op; log = measure every verdict, veto nothing; "
        "enforce = veto. Every verdict is appended to logs/v2_risk_guard.csv."
    ),
    "mode": "log",
    "_mode_note": (
        "log = measure-only. Flip to 'enforce' to act on it; the guard re-reads "
        "config.json on every signal, so the change lands with no redeploy."
    ),
    "max_cost_fraction": 0.025,
    "_max_cost_fraction_note": (
        "Exness gold spread measured a $0.26 median (n=1598 ENTRY rows of "
        "data/trade_ledger.csv). At this limit the minimum workable stop is "
        "$0.26/0.025 = $10.40. Ghost's M1 stop is $2.60 = 10.0% of risk, which is "
        "why 67% of its realised loss is spread. Ghost is the only bot that "
        "breaches this; ST gold (1.9%) and CAB gold (0.33%) pass comfortably."
    ),
    "min_stop_distance": 0.0,
    "min_stop_atr_mult": 0.0,
    "_unused_rules_note": (
        "min_stop_distance and min_stop_atr_mult are 0.0 = OFF on purpose. Only "
        "the cost rule and the two risk caps are allowed to fire, so the guard's "
        "blast radius is known before it is switched to enforce."
    ),
    "max_risk_per_trade_pct": 1.0,
    "max_symbol_risk_pct": 1.5,
    "_max_symbol_risk_note": (
        "One XAGUSDm position in v2_exit_ledger.csv carried $106.45 of risk on a "
        "~$4,018 account = 2.6% of equity in a single trade."
    ),
    "_min_lot_exemption_note": (
        "At the symbol's minimum lot the volume cannot be reduced, so a per-trade "
        "or per-symbol risk breach there is UNACTIONABLE: vetoing would silently "
        "disable the symbol rather than correct anything. Those breaches are "
        "recorded with the *_minlot rule name (and at_min_lot/actionable columns) "
        "but never block. This matters on a ~$4k account: XAG at 0.01 lots with a "
        "$1.00 stop is already 1.24% of equity, so without the exemption the guard "
        "would have switched XAG off on day one and the week would have measured "
        "the guard instead of the strategy."
    ),
    "apply_to": ["*"],
}

# ── R1: inverted-Ghost shadow ────────────────────────────────────────────────
INVERTED_SHADOW = {
    "_comment": (
        "Sep 27 2026 (V2 change R1). Mirrors every Ghost magic-202 fire signal "
        "and tracks the OPPOSITE trade to resolution. Places no orders and "
        "touches no position. Writes logs/v2_shadow_inverted_ghost.csv."
    ),
    "enabled": True,
    "_enabled_note": (
        "Hooked at the SIGNAL point, before the router's vetoes and before the "
        "Ghost leg/spread gates, so the shadow sample is not filtered by the "
        "risk_guard mode or the switches block."
    ),
    "wide_mult": 4.0,
    "_wide_mult_note": (
        "MIRROR_WIDE scales both barriers by this. The mirror's gross edge scales "
        "with barrier size while the spread does not, so a wider bracket is the "
        "only place the edge could become material - but only if the bias is "
        "scale-invariant, which is the open question. MIRROR_NATIVE (mult 1.0) is "
        "recorded alongside it for free."
    ),
    "min_stop_distance": 10.4,
    "_min_stop_distance_note": (
        "Stop floor on the WIDE variant only = the $0.26 spread / 2.5% cost budget, "
        "i.e. the same minimum workable stop the risk_guard enforces. MIRROR_NATIVE "
        "is deliberately NOT floored, so it stays an exact mirror and measures the "
        "sign of the bias and nothing else. The floor raises the shared barrier "
        "unit and both barriers derive from it, so risk:reward stays exactly 1.5:1.0."
    ),
    "max_hold_minutes": 240.0,
    "price_to_usd": 1.0,
    "_price_to_usd_note": "Gold at 0.01 lots = 1 oz, so $1 of price = $1 of P&L.",
    "spread_cost": 0.26,
    "_spread_cost_note": (
        "The shadow places no order and so pays no spread. implied_usd is a GROSS "
        "number; implied_usd_net subtracts this. Read the net column, or subtract "
        "$0.26 per trade yourself - otherwise the inversion's value is overstated."
    ),
}

# ── R2: gold-scoped ST changes (opt-in keys read by v2_unified_runner) ───────
# st_sl_multiplier deliberately does NOT reuse the existing `sl_multiplier` key:
# V1 does not read `sl_multiplier` for SuperTrend, so binding it would widen
# BTC/ETH/XAG stops to 3.0xATR and their TP to 6.0xATR with no evidence behind it.
GOLD_KEYS = {
    "st_sl_multiplier": 2.5,
    "_st_sl_multiplier_note": (
        "Sep 27 2026 (V2 change R2). Gold ST stop = 2.5 x ATR(M15) instead of the "
        "2.0xATR(M15) dataclass default. The ATR is M15, not M30 - the ENTRY log "
        "line tags the stop `SL_ATR=M15`. In dollars that is ~$17 instead of the "
        "~$13.69 the book had been running (V1 ST gold log median $17.20 -> $21.50), "
        "so the stop is ~25% wider at equal ATR and the $0.26 spread falls from "
        "1.51-1.90% of risk to 1.21-1.52%. Gold-scoped deliberately: on the same "
        "instrument and window the M1 "
        "signal (Ghost magic 202) netted -$819.89 over 2034 trades at a 10.00% "
        "spread-of-stop cost ratio, while the ST and CAB legs netted +$135.73 over "
        "89 trades at 1.90% / 0.33%."
    ),
    "time_stop_hours": 0.0,
    "_time_stop_note": (
        "0.0 = OFF, and OFF is the intended setting. The 2-6h bleed that motivated "
        "a time stop is a CAB-book result (392 of 907 CAB trades, 10.5% hit rate). "
        "On ST's own book the 2-6h bucket is its BEST (n=31, +$5.02/trade) and the "
        "0-2h bucket is the weak one (-$0.41/trade, n=327). A time stop here would "
        "cut the profitable cohort."
    ),
    "m1_timing_probe": True,
    "_m1_timing_probe_note": (
        "MEASURE-ONLY. Logs ST_M1_TIMING_PROBE on every gold entry: what an M1 "
        "pullback entry would have saved or cost versus the immediate market fill. "
        "Changes no execution. Week 1 measures the offset; week 2 decides whether "
        "an entry-delay state machine is worth building."
    ),
}

# ── weekly conformance instrumentation ───────────────────────────────────────
WEEK_TEST = {
    "_comment": (
        "Sep 27 2026. Read-only metadata for the pre-registered week-1 conformance "
        "test. Consulted by no trading logic; it exists so the acceptance window "
        "and thresholds are recorded next to the config they apply to."
    ),
    "window_start_utc": datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),
    "window_days": 7,
    "protocol_doc": "docs/V2_WEEK_TEST_PROTOCOL.md",
    "_authorized_by": "user, Sep 27 2026: apply the V2 change set and run one week",
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not os.path.exists(CONFIG):
        print(f"FATAL: {CONFIG} not found")
        return 1

    with open(CONFIG, encoding="utf-8") as f:
        original_text = f.read()
    data = json.loads(original_text)

    def merge(target, source):
        """
        Add missing keys; refresh documentation keys (leading underscore).

        Settings are NEVER overwritten - once a value exists it belongs to the
        operator, and a script that silently re-asserts it is how a measured
        change gets reverted without anyone noticing. Its CONTRACT changes on the
        other hand must be able to travel with the code, or the note in
        config.json quietly starts describing behaviour that is no longer there.
        """
        added_keys, refreshed = [], []
        for k, v in source.items():
            if k not in target:
                target[k] = v
                added_keys.append(k)
            elif k.startswith("_") and target[k] != v:
                target[k] = v
                refreshed.append(k)
        return added_keys, refreshed

    added, existing = [], []
    all_refreshed = []
    for block, name in ((RISK_GUARD, "risk_guard"),
                        (INVERTED_SHADOW, "inverted_shadow"),
                        (WEEK_TEST, "week_test")):
        if name in data:
            existing.append(name)
            _a, _r = merge(data[name], block)
            all_refreshed += [f"{name}.{k}" for k in _r]
        else:
            data[name] = block
            added.append(name)

    syms = data.setdefault("symbols", {})
    if GOLD not in syms:
        print(f"FATAL: symbol {GOLD} missing from config.json")
        return 1
    gold_extra, gold_refreshed = merge(syms[GOLD], GOLD_KEYS)
    all_refreshed += [f"{GOLD}.{k}" for k in gold_refreshed]

    if all_refreshed:
        print(f"doc notes refreshed: {len(all_refreshed)}")

    print(f"top-level blocks to add : {added or 'none'}")
    print(f"top-level blocks present: {existing or 'none'}")
    print(f"{GOLD} keys to add       : "
          f"{[k for k in gold_extra if not k.startswith('_')] or 'none'}")
    print()
    print("effective ST config that the runner will now build:")
    for s, c in syms.items():
        sl = c.get("st_sl_multiplier", "2.0 (default)")
        tp = c.get("st_tp_multiplier", "5.0 (default)")
        print(f"  {s:10} risk%={c.get('risk_percent', 1.0):<5} "
              f"sl_mult={sl:<16} tp_mult={tp:<16} "
              f"time_stop_h={c.get('time_stop_hours', 0.0):<5} "
              f"m1_probe={c.get('m1_timing_probe', False)}")
    print()

    if args.dry_run:
        print("dry run — nothing written")
        return 0

    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    backup = f"{CONFIG}.bak_{stamp}"
    shutil.copy2(CONFIG, backup)
    _atomic_write_json(CONFIG, data)
    print(f"backup written : {backup}")
    print(f"config written : {CONFIG}")
    print()
    print("Next: set risk_guard.mode to \"enforce\" when the protocol says so.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
