"""V2 per-signal KPI writer for the pressure-meter calibration run.

Single source of truth for the KPI CSV.  Every signal the meter evaluates
(including pass-through signals for cab and ST) goes through this writer, so
the week-over-week comparison can be done directly on the CSV without
re-deriving numbers from the run logs.

File: meter_signals_v1_kpi.csv in the V2 output dir (same place the week
readout writes its gate tables).  Append-only within a run; a new run writes
a fresh file named after the run_id to keep weekly files comparable.

The CSV header is built from pressure_config.KPI_COLUMNS plus
pressure_config.RUN_METADATA_FIELDS.  Do not hand-edit the header logic here;
if the schema changes, change the source of truth in pressure_config.
"""

from __future__ import annotations

import csv
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional

from v2.core.pressure_config import (
    KPI_COLUMNS,
    RUN_METADATA_FIELDS,
    MeterRecord,
)


def _regime_routing_table_snapshot_field() -> str:
    """Extra run-metadata field carried in every row when the regime routing
    layer is active.  Kept here so the writer and the schema stay in sync."""
    return "regime_routing_table_snapshot"


def _output_dir() -> Path:
    p = Path("v2")
    p.mkdir(parents=True, exist_ok=True)
    return p


def _default_output_path(run_id: str) -> Path:
    safe = "".join(c if c.isalnum() or c in "._-" else "_" for c in run_id)
    return _output_dir() / f"meter_signals_{safe}.csv"


class KpiWriter:
    """Append-only per-signal KPI writer for one run.

    Usage per run:
        w = KpiWriter(run_id="w12-monday")
        w.start_run(...)
        for every signal:
            w.write(record)
        w.close()
    """

    def __init__(self, run_id: str = "", path: Optional[Path] = None):
        self.run_id = run_id
        # Callers pass str or Path (test_v2_boot_graph passes str); the
        # restart-safety exists()/stat() calls below need a real Path.
        self.path = Path(path) if path is not None else _default_output_path(run_id)
        self._fh: Optional[csv.writer] = None
        self._file = None
        self._written = 0
        self._opened = False
        # Written by start_run(); read on every write(). Empty until
        # start_run() so a write-before-start call degrades to "" metadata
        # instead of raising AttributeError.
        self._run_meta: Dict[str, Any] = {}

    # ------------------------------------------------------------------
    # run metadata — snapshotted once per run so every row carries the same
    # baseline.  These fields support the week-over-week comparison without
    # needing to reopen separate config files.
    # ------------------------------------------------------------------

    def start_run(
        self,
        *,
        run_id: str = "",
        process_start_utc: str = "",
        symbol_allowlist_snapshot: str = "",
        meter_calib_snapshot: str = "",
        risk_guard_config_snapshot: str = "",
        shadow_config_snapshot: str = "",
        cab_immediate_exit_snapshot: str = "",
        dispatch_slot_ms: float = 0.0,
        park_slot_ms: float = 0.0,
        allocator_rejections: int = 0,
        raw_logging_mode: str = "",
        regime_routing_table_snapshot: str = "",
    ) -> None:
        """Snapshot once per run.  Re-opening the same writer re-starts."""
        self._run_meta = {
            "run_id": run_id or self.run_id,
            "regime_routing_table_snapshot": regime_routing_table_snapshot or "",
            "process_start_utc": process_start_utc,
            "symbol_allowlist_snapshot": symbol_allowlist_snapshot,
            "meter_calib_snapshot": meter_calib_snapshot,
            "risk_guard_config_snapshot": risk_guard_config_snapshot,
            "shadow_config_snapshot": shadow_config_snapshot,
            "cab_immediate_exit_snapshot": cab_immediate_exit_snapshot,
            "dispatch_slot_ms": dispatch_slot_ms,
            "park_slot_ms": park_slot_ms,
            "allocator_rejections": allocator_rejections,
            "raw_logging_mode": raw_logging_mode,
        }

    def _ensure_open(self) -> None:
        if self._opened:
            return
        # P3 restart-safety: opening in "w" truncates the KPI file. A V2
        # restart with the same run_id (e.g. empty run_id → the default
        # meter_signals_.csv path) used to wipe the whole calendar week's
        # measurement rows on boot. Append to an existing non-empty file and
        # write the header row only when we actually create fresh output.
        new_file = (not self.path.exists()) or self.path.stat().st_size == 0
        self._file = open(
            self.path, "w" if new_file else "a", newline="", encoding="utf-8"
        )
        self._fh = csv.writer(self._file, lineterminator="\n")
        if new_file:
            header = list(KPI_COLUMNS) + list(RUN_METADATA_FIELDS)
            self._fh.writerow(header)
        self._opened = True

    def write(self, rec: MeterRecord) -> None:
        self._ensure_open()
        row = {
            "meter_enable": rec.meter_enable,
            "bot": rec.bot,
            "magic": rec.magic,
            "symbol": rec.symbol,
            "direction": rec.direction,
            "regime_fired": rec.regime_fired,
            "regime_meter": rec.regime_meter,
            "ATR@signal": rec.atr_at_signal,
            "conviction@signal": rec.conviction_at_signal,
            "spread@signal": rec.spread_at_signal,
            "tick_volume@bar": rec.tick_volume_at_bar,
            "tv_surge_ratio": rec.tv_surge_ratio,
            "atr_pct@M15": rec.atr_pct_m15,
            "body_pct@M15": rec.body_pct_m15,
            "meter_decision": rec.meter_decision,
            "decision_reason": rec.decision_reason,
            "hold_started_ts": rec.hold_started_ts,
            "hold_timeout_ts": rec.hold_timeout_ts,
            "signal_age_s": rec.signal_age_s,
            "outcome_event": rec.outcome_event,
            "outcome_minutes": rec.outcome_minutes,
            "outcome_pnl_usd": rec.outcome_pnl_usd,
            "confidence@signal": rec.confidence_at_signal,
            "spread_cost_ratio@signal": rec.spread_cost_ratio_at_signal,
            "holding_penalty_usd": rec.holding_penalty_usd,
            "overlap_cost_usd": rec.overlap_cost_usd,
            "tp_dist_px@signal": rec.tp_dist_px_at_signal,
            "benchmark_pnl_usd": rec.benchmark_pnl_usd,
            "blocked_metric_value": rec.blocked_metric_value,
        }
        meta = getattr(self, "_run_meta", {})
        all_fields: List[str] = list(KPI_COLUMNS) + list(RUN_METADATA_FIELDS)
        out: List[Any] = []
        for f in all_fields:
            if f in row:
                out.append(row[f])
            elif f in meta:
                out.append(meta[f])
            else:
                out.append("")
        self._fh.writerow(out)
        self._written += 1
        # P3 owner-plan item: flush per row so a crash or power loss (the
        # exact failure mode this writer guards against) cannot silently
        # lose the tail of the measurement file like the old truncate-on-
        # boot bug did. Flush failure here is non-fatal by design — the
        # measurement layer must never kill a trading loop.
        try:
            self._file.flush()
        except Exception:
            pass

    def write_from_kwargs(self, **kwargs: Any) -> None:
        """Convenience for callers that only have a flat dict at write time."""
        rec = MeterRecord()
        for k, v in kwargs.items():
            if hasattr(rec, k):
                setattr(rec, k, v)
        self.write(rec)

    def close(self) -> None:
        if self._file is not None and not self._file.closed:
            self._file.close()
        self._file = None
        self._fh = None

    @property
    def count(self) -> int:
        return self._written

    @property
    def path_str(self) -> str:
        return str(self.path)


def write_one_row(path: Path, rec: MeterRecord, meta: Dict[str, Any]) -> int:
    """Standalone write for tests and one-shot backfills.  Returns rows written."""
    w = KpiWriter(run_id="", path=path)
    w.start_run(**meta)
    w.write(rec)
    w.close()
    return w.count
