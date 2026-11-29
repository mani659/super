import os, sys, importlib, traceback
from pathlib import Path

WORK = Path("C:/Users/ABRAR/Desktop/MT5Bot/Super")
sys.path.insert(0, str(WORK))

roots = [
    "v2",
    "v2_unified_runner.py",
    "v2_runner.py",
    "v2_week_gates.py",
    "test_week_gates.py",
    "test_w12_changes.py",
    "v2_week1_readout.py",
    "verify_v2_changeset.py",
    "verify_structure.py",
]

seen = set()
problems = []

for root in roots:
    p = WORK / root
    if not p.exists():
        problems.append(f"MISSING: {root}")
        continue
    if root.endswith(".py"):
        modname = root[:-3]
        if modname in seen:
            continue
        seen.add(modname)
        try:
            importlib.import_module(modname)
            problems.append(f"IMPORT_OK: {root}")
        except Exception as e:
            problems.append(f"IMPORT_FAIL: {root} -> {e}")
    else:
        for py in p.rglob("*.py"):
            rel = py.relative_to(WORK)
            modname = str(rel).replace(os.sep, ".")
            if modname in seen:
                continue
            seen.add(modname)
            try:
                importlib.import_module(modname)
                problems.append(f"IMPORT_OK: {rel}")
            except Exception as e:
                problems.append(f"IMPORT_FAIL: {rel} -> {e}")

print("\n".join(problems))
PY
