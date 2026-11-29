#!/usr/bin/env python3
"""
Scan the V2 tree in Super/ for:
1. Import-time correctness (import each module, keep the first exception per file).
2. pyflakes undefined-name signals (filter out unused-import noise).

Run from Super/ as:
  python scan_v2_tree.py
"""
import os
import sys
import traceback
import subprocess
import importlib
from pathlib import Path

WORK = Path(os.getcwd())
sys.path.insert(0, str(WORK))

# Candidate modules that should be importable from the V2 tree.
TARGETS = [
    "v2_unified_runner",
    "v2_runner",
    "v2_week_gates",
    "test_week_gates",
    "test_w12_changes",
    "v2_week1_readout",
    "verify_v2_changeset",
    "v2/audit_pressure_meter_changeset",
    # v2 submodules
    "v2.execution.risk_guard",
    "v2.execution.order_router",
    "v2.execution.inverted_shadow",
    "v2.execution.trade_manager",
    "v2.execution.mt5_gateway",
    "v2.execution.grid_state",
    "v2.execution.failover_heartbeat",
    "v2.execution.cab_legacy_manager",
    "v2.core.knowledge_register",
    "v2.core.market_oracle",
    "v2.core.data_models",
    "v2.core.interfaces",
    "v2.core.utils",
    "v2.core.pressure_config",
    "v2.core.pressure_meter",
    "v2.core.w12_regime_routing_constants",
    "v2.bots.supertrend_bot",
    "v2.bots.ghost_bot",
    "v2.bots.ghost_cache",
    "v2.bots.cab_bot",
    "v2.bots.supertrend",
    "v2.week12_signal_log",
    "v2.week12_kpi_consistency_check",
    "v2.analytics.market_oracle",
]

results = []
for t in TARGETS:
    path_hint = t
    try:
        importlib.import_module(t)
        results.append(("OK", path_hint))
    except Exception as e:
        tb = traceback.format_exc().splitlines()
        # last non-empty line is the exception message
        msg = next((ln.strip() for ln in reversed(tb) if ln.strip()), str(e))
        results.append(("ERR", path_hint, msg))

print("=== IMPORT CHECK ===")
ok_count = 0
err_count = 0
for r in results:
    if r[0] == "OK":
        ok_count += 1
        print(f"OK   {r[1]}")
    else:
        err_count += 1
        print(f"ERR  {r[1]}  ->  {r[2]}")

print(f"\nTotal: {ok_count} OK, {err_count} ERR")

# pyflakes undefined-name scan (ignore unused-import/style noise).
print("\n=== PYFLAKES (undefined-name only) ===")
try:
    proc = subprocess.run(
        [sys.executable, "-m", "pyflakes"] + [
            str(p) for p in (WORK / "v2").rglob("*.py")
        ] + [
            str(WORK / "v2_unified_runner.py"),
            str(WORK / "v2_runner.py"),
            str(WORK / "v2_week_gates.py"),
            str(WORK / "test_week_gates.py"),
            str(WORK / "test_w12_changes.py"),
            str(WORK / "v2_week1_readout.py"),
            str(WORK / "verify_v2_changeset.py"),
            str(WORK / "v2/audit_pressure_meter_changeset.py"),
        ],
        cwd=str(WORK),
        capture_output=True,
        text=True,
        timeout=180,
    )
    lines = (proc.stdout or "") + (proc.stderr or "")
    for line in lines.splitlines():
        if "undefined name" in line or "imported but unused" in line:
            continue
        if line.strip():
            print(line)
except FileNotFoundError:
    print("pyflakes not installed; skipping undefined-name scan")
except subprocess.TimeoutExpired:
    print("pyflakes scan timed out")
