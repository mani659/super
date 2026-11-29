# V2 — W12 Pressure-Meter Silence Postmortem (2026-10-17)

Scope: **V2 only.** No V1 / strategy / order-math / config.json changes.

## What last week's data showed
The meter "measurement week" was structurally hollow:

- Router meter rows existed, but `meter_decision` was always
  `PASS/METER_UNLOADED` (probe: `python grep — findings` in
  [v2/execution/order_router.py](../v2/execution/order_router.py)).
- Row inputs did exist for other columns (regime fired, atr%, path),
  but `tick_volume@bar`, `tv_surge_ratio`, `spread@signal`,
  `spread_cost_ratio@signal` stayed at their realized-0.0 defaults —
  the meter's whole proxy was unwired.

## Root causes (found in code, verified by offline harness)

| Symptom | Root cause | File:line (before fix) |
|---|---|---|
| Every decision PASS/METER_UNLOADED | Router bound a **nonexistent name** `meter_evaluate`; the real engine is `evaluate_pressure_decision` → getattr silently returned None, fallthrough branch always won | order_router.py `_load_pressure_meter` |
| `tick_volume@bar` / `tv_surge_ratio` zero | `_meter_survey` never read bars; `tv`/`rolling_mean_tv` were initialized 0.0 and never assigned | order_router.py `_meter_survey` |
| `spread@signal` zero | `tick = gateway.symbol_info_tick(...)` fetched a live tick then `if tick: pass` — discarded | order_router.py `_meter_survey` |
| `regime_meter` mislabel | tv==0 fallback labeled every unread row "NEUTRAL" | order_router.py `route_signal` |
| `spread_cost_ratio@signal` zero | hardcoded 0.0 at both meter call sites, despite `risk_guard.spread_cost_ratio_for_signal()` existing | order_router.py build + evaluate |
| `meter_enable` column lied | `_rec.meter_enable = "ON" if _METER_EVALUATE else "OFF"` — engine attached ⇒ ON, while the evaluate call actually ran meter_enable="OFF" | order_router.py end of meter block |
| Restart wipes week's KPI rows | `KpiWriter._ensure_open` opened mode `"w"` (truncate); repeated run_id wound the whole week's file to 0 rows | v2/week12_signal_log.py `_ensure_open` |
| Cold-start crash | `write()` assumed `start_run()` always ran first (`self._run_meta` AttributeError) | v2/week12_signal_log.py `write` |
| Duplicate-key dict debris | triplicated `"regime_routing_table_snapshot"` key + `self.    _run_meta` mangled spacing in `start_run` (compiled, but confusing and fragile) | v2/week12_signal_log.py `start_run` |

## What was fixed (all V2-only, all log-only behavior)

1. **Binding** → `_load_pressure_meter()` binds
   `evaluate_pressure_decision` (meters shim fallback kept).
2. **Survey calibration** → `_meter_survey` now populates:
   - `tv` = tick_volume of the latest **CLOSED** M15 bar (`from_pos=1`),
   - `rolling_mean_tv` = mean of the 19 closed bars before it,
   - `spread_at_signal` = live tick spread (falls back to
     `snapshot.current_spread` only when the tick is unavailable),
   - `atr_at_signal` = `snap.atr_raw`,
   - `regime_meter` = real `label_pressure(tv, rolling_mean_tv)`
     label instead of the tv==0 → "NEUTRAL" conflation.
   Read failures leave 0.0 → the engine treats 0 as unmeasured; nothing
   can veto via unread values.
3. **Guard↔meter hook** → `spread_cost_ratio@signal` now carries
   `risk_guard.spread_cost_ratio_for_signal(signal)` at both the
   MeterRecord build and the engine call.
4. **Row flag honesty** → `meter_enable` is hardcoded `"OFF"` in both the
   record and the engine call for the measurement week. Flipping
   enforcement on later requires flipping BOTH flags in one supervised
   change — never the CSV column alone.
5. **P3 KPI writer safety** → append to an existing non-empty file and
   write the header only when creating fresh output; write-before-start
   no longer crashes (`self._run_meta = {}` at init).
6. **Class sanitization** → fixed duplicate dict keys and mangled
   attribute spacing in `start_run`.
7. **P3 flush-on-write** → every KPI row is flushed as it is written so
   a crash cannot silently lose the tail of the measurement file.
8. **D6 boot-graph fix** → `v2_unified_runner.py` now performs exactly
   one `start_run` (after ALL config snapshots are filled) and one
   `attach_regime_routing`; the premature empty-snapshot double start and
   the idempotent re-attach are gone, and the CSV no longer carries the
   `"PLACEHOLDER-by-runner"` literal — the cab immediate-exit flag is
   read from the switches config (`unknown` on read failure).

## How it was verified (no MT5, all offline)

| Check | Result |
|---|---|
| `py_compile` on all touched files | OK |
| `python test_v2_boot_graph.py` | 4/4 PASS, exit 0 |
| `python test_w12_changes.py` | 24/24 PASS, exit 0 |
| `PYTHONPATH=. python v2/audit_pressure_meter_changeset.py` | none problems, exit 0 |
| Standalone: KpiWriter restart-safety (3 rows → restart → row present, header intact after append; cold-start row without start_run) | PASS |
| Standalone: survey calibration (`tv` = closed-bar volume ≠ 0; live tick wins; dead-gateway → all zeros, no raise; engine accepts surveyed kwargs) | PASS |

Caveat: the `T3` boot-graph assertion briefly regressed because the test
passes `path` as a str to KpiWriter while the fix used `Path.exists()`;
resolved at the **source** (normalize in `__init__`, not the test).

## What still cannot be proven without live MT5
- Real broker data flowing into the meter columns (needs the V2 terminal
  restarted with this changeset and a full trading session).
- The engine's decision mix under enforcement (`meter_enable="ON"` with
  allow-block/move bots) — deliberately OFF this week for clean data; the
  influencer path requires a supervised owner-authorized flip.

## Next step (week after the restart)
1. Let V2 run a full calendar week with this changeset.
2. Read `meter_signals_<week>.csv`; column `meter_decision` should now
   show real pressure labels (`SURGE`/`NEUTRAL`/`DEPLETED`), and the
   previously-zero columns must be non-zero on most rows (only the
   gaps where no bar data was available should remain 0).
