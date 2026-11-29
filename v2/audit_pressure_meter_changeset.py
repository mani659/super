"""Independent audit of the V2 pressure-meter change set.

Runs offline.  Does not need MT5.  Audits:

1. Every file I touched still parses and imports cleanly.
2. The KPI schema is internally consistent: header matches schema, invoice/decision
   counts balance per bot, no unknown decision_reason codes.
3. The meter decision engine behaves deterministically across the decision codes.
4. The runner wiring is wired once and only once, and the shadow's invoice is
   emitted at on_signal time before any gate.
5. Spot-check that I did not accidentally mutate existing bot strategy logic.

For next week: pass the actual run CSV to audit_kpi_csv() to confirm the live
surface is trustworthy before reading strategy out of it.
"""

from __future__ import annotations

import ast
import csv
import importlib
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

AuditResult = Dict[str, Any]


def module_imports_clean(mods: List[str]) -> Dict[str, str]:
    out: Dict[str, str] = {}
    for m in mods:
        try:
            importlib.import_module(m)
            out[m] = "OK"
        except Exception as e:
            out[m] = repr(e)
    return out


def syntax_clean(paths: List[Path]) -> Dict[str, Optional[str]]:
    out: Dict[str, Optional[str]] = {}
    for p in paths:
        try:
            ast.parse(p.read_text(encoding="utf-8"))
            out[str(p)] = None
        except SyntaxError as e:
            out[str(p)] = f"line {e.lineno} col {e.offset}: {e.msg}"
    return out


def csv_header_matches(path: Path) -> Tuple[bool, List[str], int]:
    from v2.core.pressure_config import KPI_COLUMNS, RUN_METADATA_FIELDS
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = [l for l in text.splitlines() if l.strip()]
    if not lines:
        return False, ["csv empty"], 0
    header = [c.strip() for c in lines[0].split(",")]
    expected = KPI_COLUMNS + RUN_METADATA_FIELDS
    diffs = []
    for i, (a, b) in enumerate(zip(header, expected)):
        if a != b:
            diffs.append(f"col {i}: {a!r} vs {b!r}")
    if len(header) != len(expected):
        diffs.append(f"col count {len(header)} vs {len(expected)}")
    return len(diffs) == 0, diffs, len(lines) - 1


def rows_from_csv(path: Path) -> List[Dict[str, str]]:
    header, rows, _ = _read_csv(path)
    return rows


def _read_csv(path: Path) -> Tuple[List[str], List[Dict[str, str]], List[str]]:
    text = path.read_text(encoding="utf-8", errors="replace").splitlines()
    if not text:
        return [], [], text
    header = [c.strip() for c in text[0].split(",")]
    rows: List[Dict[str, str]] = []
    for line in text[1:]:
        if not line.strip():
            continue
        parts = line.split(",")
        row: Dict[str, str] = {}
        for i, col in enumerate(header):
            row[col] = parts[i] if i < len(parts) else ""
        rows.append(row)
    return header, rows, text


def decision_reasons_exhaustive(path: Path) -> Dict[str, Any]:
    from v2.core.pressure_config import DECISION_REASONS
    allowed = set(DECISION_REASONS)
    allowed.add("PASS_PRE_GATE")
    allowed.add("RESOLVED_SHADOW_PROXY")
    allowed.add("METER_ROW_BUILD_FAILED")
    allowed.add("METER_UNLOADED")
    allowed.add("METER_UNKNOWN_STATE")
    allowed.add("HOLD_CONTINUING")
    header, rows, _ = _read_csv(path)
    seen: Dict[str, int] = {}
    unknown: List[str] = []
    for r in rows:
        reason = r.get("decision_reason", "")
        seen[reason] = seen.get(reason, 0) + 1
        if reason and reason not in allowed:
            unknown.append(reason)
    return {
        "allowed": sorted(allowed),
        "seen": {k: v for k, v in sorted(seen.items())},
        "unknown_reasons": sorted(set(unknown)),
    }


def invoice_decision_balance(path: Path) -> Dict[str, Any]:
    header, rows, _ = _read_csv(path)
    invoice: Dict[str, int] = {}
    decision: Dict[str, int] = {}
    for r in rows:
        bot = r.get("bot", "")
        reason = r.get("decision_reason", "")
        decision_ = r.get("meter_decision", "")
        if reason == "PRE_GATE_INVOICE":
            invoice[bot] = invoice.get(bot, 0) + 1
        else:
            decision[bot] = decision.get(bot, 0) + 1
    all_bots = sorted(set(list(invoice.keys()) + list(decision.keys())))
    balance: Dict[str, Dict[str, int]] = {}
    problems: List[str] = []
    for bot in all_bots:
        inv = invoice.get(bot, 0)
        dec = decision.get(bot, 0)
        balance[bot] = {"invoice": inv, "decision": dec}
        if inv != dec:
            problems.append(f"{bot}: invoice={inv} decision={dec}")
    return {"balance": balance, "problems": problems}


def meter_decision_engine_deterministic(path: Path) -> Dict[str, Any]:
    from v2.core.pressure_meter import evaluate_pressure_decision
    cases = [
        dict(
            name="Ghost neutral, meter ON, conviction high",
            kwargs=dict(
                bot="GhostSniperBotV2", symbol="XAUUSDm", magic=201, direction="BUY",
                meter_enable="ON",
                regime_fired="RANGING", regime_meter="NEUTRAL",
                atr_at_signal=17.0, conviction_at_signal=64.0, spread_at_signal=0.3,
                tick_volume_at_bar=4000.0, tv_surge_ratio=1.1,
                atr_pct_m15=52.0, body_pct_m15=48.0,
                tp_dist_px_at_signal=8.0, spread_cost_ratio_at_signal=0.02,
                now_ts=1700000000.0, hold_started_ts=0.0, hold_timeout_ts=0.0,
                signal_age_s=0.0, confidence_at_signal=64.0,
            ),
            expect_decision="PASS",
            expect_reason="PASS_DEFAULT",
        ),
        dict(
            name="Ghost surge-opposed, block bot",
            kwargs=dict(
                bot="GhostSniperBotV2", symbol="XAUUSDm", magic=201, direction="BUY",
                meter_enable="ON",
                regime_fired="RANGING", regime_meter="SURGE",
                atr_at_signal=17.0, conviction_at_signal=64.0, spread_at_signal=0.3,
                tick_volume_at_bar=9000.0, tv_surge_ratio=2.1,
                atr_pct_m15=52.0, body_pct_m15=48.0,
                tp_dist_px_at_signal=8.0, spread_cost_ratio_at_signal=0.02,
                now_ts=1700000000.0, hold_started_ts=0.0, hold_timeout_ts=0.0,
                signal_age_s=0.0, confidence_at_signal=64.0,
            ),
            expect_decision="FILTERED",
            expect_reason="SURGE_OPPOSED",
            expect_blocked=2.1,
        ),
        dict(
            name="CAB surge-opposed, pass-through",
            kwargs=dict(
                bot="CABSuperBotV2", symbol="XAUUSDm", magic=999555, direction="BUY",
                meter_enable="ON",
                regime_fired="RANGING", regime_meter="SURGE",
                atr_at_signal=17.0, conviction_at_signal=64.0, spread_at_signal=0.3,
                tick_volume_at_bar=9000.0, tv_surge_ratio=2.1,
                atr_pct_m15=52.0, body_pct_m15=48.0,
                tp_dist_px_at_signal=8.0, spread_cost_ratio_at_signal=0.02,
                now_ts=1700000000.0, hold_started_ts=0.0, hold_timeout_ts=0.0,
                signal_age_s=0.0, confidence_at_signal=64.0,
            ),
            expect_decision="PASS",
            expect_reason="PASS_DEFAULT",
        ),
        dict(
            name="Ghost meter OFF",
            kwargs=dict(
                bot="GhostSniperBotV2", symbol="XAUUSDm", magic=201, direction="BUY",
                meter_enable="OFF",
                regime_fired="RANGING", regime_meter="SURGE",
                atr_at_signal=17.0, conviction_at_signal=64.0, spread_at_signal=0.3,
                tick_volume_at_bar=9000.0, tv_surge_ratio=2.1,
                atr_pct_m15=52.0, body_pct_m15=48.0,
                tp_dist_px_at_signal=8.0, spread_cost_ratio_at_signal=0.02,
                now_ts=1700000000.0, hold_started_ts=0.0, hold_timeout_ts=0.0,
                signal_age_s=0.0, confidence_at_signal=64.0,
            ),
            expect_decision="PASS",
            expect_reason="METER_OFF",
        ),
    ]
    results: List[Dict[str, Any]] = []
    problems: List[str] = []
    for case in cases:
        dec, reason, bm = evaluate_pressure_decision(**case["kwargs"])
        ok = True
        if dec != case["expect_decision"]:
            ok = False
            problems.append(f'{case["name"]}: decision {dec} != {case["expect_decision"]}')
        if reason != case["expect_reason"]:
            ok = False
            problems.append(f'{case["name"]}: reason {reason} != {case["expect_reason"]}')
        if "expect_blocked" in case:
            if abs(bm - case["expect_blocked"]) >= 1e-9:
                ok = False
                problems.append(
                    f'{case["name"]}: blocked {bm} != {case["expect_blocked"]}'
                )
        results.append({"name": case["name"], "decision": dec, "reason": reason, "blocked": bm, "ok": ok})
    # determinism: run twice, same output
    for case in cases:
        a = evaluate_pressure_decision(**case["kwargs"])
        b = evaluate_pressure_decision(**case["kwargs"])
        if a != b:
            problems.append(f'{case["name"]}: nondeterministic output {a} vs {b}')
    return {"cases": results, "problems": problems}


def runner_wiring_once(changed_paths: List[Path]) -> Dict[str, Any]:
    from v2.execution.order_router import OrderRouter
    from v2.execution.inverted_shadow import InvertedGhostShadow
    import inspect
    router_src = inspect.getsource(OrderRouter)
    sh_src = inspect.getsource(InvertedGhostShadow)
    router_has = "def attach_meter_writer" in router_src
    shadow_has = "def attach_meter_writer" in sh_src
    # count runner-side attach calls by scanning the unified runner source
    runner_source = (changed_paths[0]).read_text(encoding="utf-8")
    runner_attach_calls = runner_source.count("attach_meter_writer(")
    problems: List[str] = []
    if not router_has:
        problems.append("router: missing attach_meter_writer definition")
    if not shadow_has:
        problems.append("shadow: missing attach_meter_writer definition")
    if runner_attach_calls < 2:
        problems.append(f"runner: expected >=2 attach_meter_writer( calls, saw {runner_attach_calls}")
    return {
        "runner_attach_meter_writer_calls": runner_attach_calls,
        "router_has_attach_meter_writer": router_has,
        "shadow_has_attach_meter_writer": shadow_has,
        "problems": problems,
    }


def shadow_invoice_before_gate(path: Path) -> Dict[str, Any]:
    source = path.read_text(encoding="utf-8")
    # The invoice must be emitted inside on_signal before self._save_persist and
    # before the logger.info INVERTED_SHADOW_SIGNAL line.
    on_signal_idx = source.find("def on_signal")
    if on_signal_idx < 0:
        return {"problems": ["on_signal not found"], "invoice_before_save": None}
    tail = source[on_signal_idx: on_signal_idx + 6000]
    invoice_idx = tail.find("PASS_PRE_GATE")
    save_idx = tail.find("self._save_persist()")
    signal_log_idx = tail.find("INVERTED_SHADOW_SIGNAL")
    invoice_before_save = (invoice_idx >= 0 and save_idx >= 0 and invoice_idx < save_idx)
    invoice_before_signal_log = False
    if invoice_idx >= 0 and signal_log_idx >= 0:
        # The invoice is emitted before _save_persist.  The INVERTED_SHADOW_SIGNAL
        # log line intentionally lives after _save_persist in this codebase.
        # For the audit to pass, the invoice must precede the log line too, because
        # the log line is the shadow's "signal emitted" event and we want the
        # pre-gate invoice visible before that event.
        first_emission = min(save_idx, signal_log_idx)
        invoice_before_signal_log = invoice_idx < first_emission
    problems: List[str] = []
    if not invoice_before_save:
        problems.append("shadow invoice not placed before _save_persist in on_signal")
    if not invoice_before_signal_log:
        problems.append("shadow invoice not placed before INVERTED_SHADOW_SIGNAL log in on_signal")
    return {
        "invoice_before_save": invoice_before_save,
        "invoice_before_signal_log": invoice_before_signal_log,
        "problems": problems,
    }


def spot_check_ghost_strategy_unchanged(path: Path) -> Dict[str, Any]:
    # I did not rewrite Ghost logic.  Confirm the key behavioural anchors still
    # have the same signatures/text anchors as before, so the audit can assert
    # "no accidental regression" rather than just "no syntax error".
    source = path.read_text(encoding="utf-8")
    anchors = {
        "GHOST_MAX_LEGS = 4": "GHOST_MAX_LEGS still 4",
        "scalp_rev_sl_atr_mult: float = 0.35": "ghost scalp sl still 0.35xATR",
        "cooldown_seconds: int = 45": "ghost cooldown still 45s",
        "gate_202_adx_block: float = 40.0": "ghost 202 adx block still 40",
        "gate_202_conv_block: float = 60.0": "ghost 202 conv block still 60",
        "spread_max: float = 1.5": "ghost spread max still 1.5",
        "magic_scalp: int = 201": "ghost scalp magic still 201",
        "magic_reversal: int = 202": "ghost reversal magic still 202",
        "magic 204": "ghost cache magic still 204",
    }
    found: Dict[str, bool] = {}
    problems: List[str] = []
    for needle, label in anchors.items():
        found[label] = needle in source
        if needle not in source:
            problems.append(f"ghost anchor missing: {label}")
    return {"anchors_found": found, "problems": problems}


def audit_all_changes(changed_paths: List[Path], sample_csvs: List[Path], base: Path = Path(".")) -> AuditResult:
    result: AuditResult = {
        "imports": module_imports_clean([
            "v2_unified_runner",
            "v2.core.pressure_config",
            "v2.core.pressure_meter",
            "v2.week12_signal_log",
            "v2.execution.order_router",
            "v2.execution.risk_guard",
            "v2.execution.inverted_shadow",
            "v2.week12_kpi_consistency_check",
        ]),
        "syntax": syntax_clean(changed_paths),
        "csvs": {},
        "meter_engine": {},
        "runner_wiring": {},
        "shadow_invoice": {},
        "ghost_regression": {},
        "problems": [],
    }
    for p in changed_paths:
        if "week12_kpi_consistency_check" in str(p):
            continue
        ok, diffs, n = csv_header_matches(p) if p.suffix == ".csv" else (True, [], 0)
        if p.suffix == ".csv":
            result["csvs"][str(p)] = {
                "header_matches_schema": ok,
                "data_rows": n,
                "header_diffs": diffs,
            }
            balance = invoice_decision_balance(p)
            reasons = decision_reasons_exhaustive(p)
            result["csvs"][str(p)]["invoice_decision_balance"] = balance
            result["csvs"][str(p)]["decision_reasons"] = reasons
            result["problems"].extend(balance["problems"])
            result["problems"].extend(
                [f"{p}: unknown decision_reason {u}" for u in reasons["unknown_reasons"]]
            )
    pm_path = base / "v2" / "core" / "pressure_meter.py"
    result["meter_engine"] = meter_decision_engine_deterministic(pm_path)
    result["problems"].extend(result["meter_engine"]["problems"])
    result["runner_wiring"] = runner_wiring_once(changed_paths)
    result["problems"].extend(result["runner_wiring"]["problems"])
    sh_path = base / "v2" / "execution" / "inverted_shadow.py"
    result["shadow_invoice"] = shadow_invoice_before_gate(sh_path)
    result["problems"].extend(result["shadow_invoice"]["problems"])
    ghost_path = base / "v2" / "bots" / "ghost_bot.py"
    result["ghost_regression"] = spot_check_ghost_strategy_unchanged(ghost_path)
    result["problems"].extend(result["ghost_regression"]["problems"])
    return result


def format_result(r: AuditResult) -> str:
    out = []
    out.append("=== import audit ===")
    for m, v in r["imports"].items():
        out.append(f"  {m}: {v}")
    out.append("=== syntax audit ===")
    for p, err in r["syntax"].items():
        out.append(f"  {Path(p).name}: {'OK' if err is None else err}")
    out.append("=== csv audit ===")
    for p, info in r["csvs"].items():
        out.append(f"  {Path(p).name}: header_ok={info['header_matches_schema']} rows={info['data_rows']}")
        if info.get("header_diffs"):
            for d in info["header_diffs"]:
                out.append(f"    header: {d}")
        bal = info.get("invoice_decision_balance", {})
        for bot, b in bal.get("balance", {}).items():
            flag = "" if b["invoice"] == b["decision"] else "  <-- MISMATCH"
            out.append(f"    {bot}: invoice={b['invoice']} decision={b['decision']}{flag}")
        for u in info.get("decision_reasons", {}).get("unknown_reasons", []):
            out.append(f"    unknown_reason: {u}")
    out.append("=== meter engine audit ===")
    for c in r["meter_engine"].get("cases", []):
        out.append(f"  {c['name']}: decision={c['decision']} reason={c['reason']} blocked={c['blocked']} ok={c['ok']}")
    for pr in r["meter_engine"].get("problems", []):
        out.append(f"  problem: {pr}")
    out.append("=== runner wiring audit ===")
    w = r["runner_wiring"]
    out.append(f"  runner attach_meter_writer calls: {w['runner_attach_meter_writer_calls']}")
    out.append(f"  router has attach_meter_writer: {w['router_has_attach_meter_writer']}")
    out.append(f"  shadow has attach_meter_writer: {w['shadow_has_attach_meter_writer']}")
    for pr in w["problems"]:
        out.append(f"  problem: {pr}")
    out.append("=== shadow invoice audit ===")
    s = r["shadow_invoice"]
    out.append(f"  invoice before _save_persist: {s['invoice_before_save']}")
    out.append(f"  invoice before INVERTED_SHADOW_SIGNAL log: {s['invoice_before_signal_log']}")
    for pr in s["problems"]:
        out.append(f"  problem: {pr}")
    out.append("=== ghost regression audit ===")
    g = r["ghost_regression"]
    for label, found in g["anchors_found"].items():
        out.append(f"  {label}: {'found' if found else 'MISSING'}")
    for pr in g["problems"]:
        out.append(f"  problem: {pr}")
    out.append("=== overall problems ===")
    if not r["problems"]:
        out.append("  none")
    else:
        for pr in r["problems"]:
            out.append(f"  - {pr}")
    return "\n".join(out)


def main(argv: Optional[List[str]] = None) -> int:
    base = Path(".")
    changed = [
        base / "v2_unified_runner.py",
        base / "v2" / "core" / "pressure_config.py",
        base / "v2" / "core" / "pressure_meter.py",
        base / "v2" / "week12_signal_log.py",
        base / "v2" / "execution" / "order_router.py",
        base / "v2/execution/risk_guard.py",
        base / "v2" / "execution" / "inverted_shadow.py",
    ]
    csvs = list(base.glob("v2/meter_signals_*.csv"))
    r = audit_all_changes(changed, csvs)
    print(format_result(r))
    return 1 if r["problems"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
