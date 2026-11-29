"""Tiny end-of-run consistency check for the V2 pressure-meter KPI CSV.

Purpose: before you read anything strategic out of the week, confirm the KPI
surface itself is trustworthy.  It answers three questions:

1. Did the CSV header drift away from the schema in pressure_config?
2. For each bot, did the number of pre-gate invoice rows match the number of
   decision rows the router wrote?  If not, something between the shadow and
   the router is dropping a signal class — that is a wiring bug, not a
   strategy result.
3. What is the regime_meter / decision_reason distribution, so you can see
   whether the meter is even seeing pressure variation.

Run manually after a run, or call from the runner as a final step.  It does
not need MT5 and it does not need to be wired into the live path to be useful.
"""

from __future__ import annotations

import csv
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from v2.core.pressure_config import KPI_COLUMNS, RUN_METADATA_FIELDS


def read_kpi_csv(path: Path) -> Tuple[List[str], List[Dict[str, str]], List[str]]:
    """Return (header, rows, raw_lines)."""
    raw = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not raw:
        return [], [], raw
    header = [c.strip() for c in raw[0].split(",")]
    rows: List[Dict[str, str]] = []
    for line in raw[1:]:
        if not line.strip():
            continue
        parts = line.split(",")
        row: Dict[str, str] = {}
        for i, col in enumerate(header):
            row[col] = parts[i] if i < len(parts) else ""
        rows.append(row)
    return header, rows, raw


def header_matches_schema(header: List[str]) -> Tuple[bool, List[str]]:
    expected = KPI_COLUMNS + RUN_METADATA_FIELDS
    if header == expected:
        return True, []
    diffs = []
    for i, (a, b) in enumerate(zip(header, expected)):
        if a != b:
            diffs.append(f"col {i}: actual={a!r} expected={b!r}")
    if len(header) != len(expected):
        diffs.append(
            f"col count actual={len(header)} expected={len(expected)}"
        )
    return False, diffs


def bot_counts(rows: List[Dict[str, str]]) -> Dict[str, Dict[str, int]]:
    counts: Dict[str, Dict[str, int]] = {}
    for r in rows:
        bot = r.get("bot", "")
        decision = r.get("meter_decision", "")
        counts.setdefault(bot, {})
        counts[bot][decision] = counts[bot].get(decision, 0) + 1
    return counts


def regime_meter_distribution(rows: List[Dict[str, str]]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for r in rows:
        key = r.get("regime_meter", "")
        if not key:
            key = "(empty)"
        out[key] = out.get(key, 0) + 1
    return out


def decision_reason_distribution(rows: List[Dict[str, str]]) -> Dict[str, int]:
    out: Dict[str, int] = {}
    for r in rows:
        key = r.get("decision_reason", "")
        out[key] = out.get(key, 0) + 1
    return out


def invoice_decision_balance(
    rows: List[Dict[str, str]],
) -> Dict[str, Dict[str, Any]]:
    """Per bot: invoice rows vs decision rows vs unmatched reasons.

    A "decision row" here is any row whose meter_decision is not one of the
    pre-gate invoice markers.  A "pre-gate invoice" row is one whose
    decision_reason is PRE_GATE_INVOICE.
    """
    invoice: Dict[str, int] = {}
    decision: Dict[str, int] = {}
    invoice_reasons: Dict[str, Dict[str, int]] = {}
    decision_reasons: Dict[str, Dict[str, int]] = {}
    for r in rows:
        bot = r.get("bot", "")
        reason = r.get("decision_reason", "")
        decision_ = r.get("meter_decision", "")
        is_invoice = reason == "PRE_GATE_INVOICE"
        if is_invoice:
            invoice[bot] = invoice.get(bot, 0) + 1
            invoice_reasons.setdefault(bot, {})
            invoice_reasons[bot][reason] = invoice_reasons[bot].get(reason, 0) + 1
        else:
            decision[bot] = decision.get(bot, 0) + 1
            decision_reasons.setdefault(bot, {})
            decision_reasons[bot][decision_] = decision_reasons[bot].get(decision_, 0) + 1
    return {
        "invoice": invoice,
        "decision": decision,
        "invoice_reasons": invoice_reasons,
        "decision_reasons": decision_reasons,
    }


def check(path: Path, verbose: bool = True) -> Dict[str, Any]:
    header, rows, raw = read_kpi_csv(path)
    result: Dict[str, Any] = {
        "path": str(path),
        "file_rows": len(raw),
        "data_rows": len(rows),
        "header_matches_schema": False,
        "header_diffs": [],
        "bots": {},
        "regime_meter_distribution": {},
        "decision_reason_distribution": {},
        "invoice_decision_balance": {},
        "problems": [],
    }
    if not rows:
        result["problems"].append("csv has no data rows")
        return result

    ok, diffs = header_matches_schema(header)
    result["header_matches_schema"] = ok
    result["header_diffs"] = diffs
    if not ok:
        result["problems"].append("header drift: " + "; ".join(diffs))

    bcounts = bot_counts(rows)
    result["bots"] = bcounts

    result["regime_meter_distribution"] = regime_meter_distribution(rows)
    result["decision_reason_distribution"] = decision_reason_distribution(rows)
    result["invoice_decision_balance"] = invoice_decision_balance(rows)

    balance = result["invoice_decision_balance"]
    for bot, inv in balance.get("invoice", {}).items():
        dec = balance.get("decision", {}).get(bot, 0)
        if inv != dec:
            result["problems"].append(
                f"{bot}: invoice rows={inv} decision rows={dec} mismatch"
            )
    if not result["problems"] and not ok:
        result["problems"].append("no row-count problems, but header drift present")

    if verbose:
        print("KPI consistency check:", path)
        print(" data rows:", result["data_rows"])
        print(" header matches schema:", result["header_matches_schema"])
        if result["header_diffs"]:
            for d in result["header_diffs"]:
                print("  header:", d)
        print(" bot row counts:")
        for bot, c in sorted(bcounts.items()):
            print(f"   {bot}: {c}")
        print(" regime_meter distribution:")
        for k, v in sorted(result["regime_meter_distribution"].items()):
            print(f"   {k}: {v}")
        print(" decision_reason distribution:")
        for k, v in sorted(result["decision_reason_distribution"].items()):
            print(f"   {k}: {v}")
        print(" invoice vs decision balance:")
        for bot in sorted(set(list(balance.get("invoice", {}).keys()) +
                              list(balance.get("decision", {}).keys()))):
            inv = balance.get("invoice", {}).get(bot, 0)
            dec = balance.get("decision", {}).get(bot, 0)
            flag = "" if inv == dec else "  <-- MISMATCH"
            print(f"   {bot}: invoice={inv} decision={dec}{flag}")
        if result["problems"]:
            print(" problems:")
            for p in result["problems"]:
                print("  -", p)
        else:
            print(" problems: none")
    return result


def main(argv: Optional[List[str]] = None) -> int:
    args = argv or sys.argv[1:]
    if not args:
        print("usage: python -m v2.week12_kpi_consistency_check <csv path>")
        return 2
    path = Path(args[0])
    if not path.exists():
        print("file not found:", path)
        return 1
    result = check(path)
    return 1 if result["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
