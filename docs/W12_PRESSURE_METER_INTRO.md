# Week 12 — Pressure Meter + KPI Logging (V2)

**Status:** landed, default OFF, measurement week.
**Files touched:**
- `v2/core/pressure_config.py` — calibration constants + stable KPI schema + calibration snapshot helper.
- `v2/core/pressure_meter.py` — tick-volume surge/depletion decision engine.
- `v2/week12_signal_log.py` — per-signal KPI CSV writer.
- `v2/execution/order_router.py` — attach_meter_writer + per-signal meter invoice + held-signal bookkeeping.
- `v2/execution/risk_guard.py` — spread-cost-ratio hook now visible to the meter.
- `v2/execution/inverted_shadow.py` — pre-gate invoice at signal point + outcome proxy at resolution.
- `v2_unified_runner.py` — wires the writer, snapshots the baseline, attaches writer to router + shadow.

**What was authorised today:** add a volume/activity meter KPI surface so every V2 signal carries the same measurable metadata week-over-week, with the meter actually gating Ghost signals only, and only after we see the first week's numbers.

---

## Scope of the first version

The meter does **not** measure true buy-vs-sell tick pressure — this MT5 terminal does not expose bid/ask tick-level history through `copy_rates`/`copy_ticks`, so any “pressure” number we have right now is a proxy. The proxy used here is:

- **tick_volume per bar** (activity count, not money) → label the bar SURGE / NEUTRAL / DEPLETED against a rolling mean.
- **cross-timeframe ATR and body-range percentile** from the M15 `MarketStateSnapshot` at signal time.
- **bot conviction** and **spread at signal** as context for release/filter decisions.

That limitation is stated in every decision reason and in the calibration snapshot, so the week-over-week comparison is honest about what it can and cannot say.

---

## Default state on Monday

- `meter_enable` default **OFF** for every bot.
- Meter may only `BLOCK` or `MOVE` `GhostSniperBotV2`. Cab and ST are **pass-through logged only** — same KPI schema, no behaviour change unless the constants are changed.
- `HOLD_ENABLED = True`, `HOLD_MAX_SECONDS = 240`. First week is a measurement week: the meter invoices every eligible signal and can hold/move/filter Ghost only if the constants allow it; default constants are conservative so the book runs as before unless you change them.

That is intentional: the point of the week is to have the KPI rows to compare, not to flip the book onto a new decision rule on day one.

---

## The stable KPI schema

File: `v2/meter_signals_<run_id>.csv`. Header is built from `KPI_COLUMNS` + `RUN_METADATA_FIELDS` in `pressure_config.py`. Do not reorder or rename columns by hand. If the schema changes, change the source of truth in `pressure_config`, not the CSV.

**KPI columns (per-signal):**

| Column | Meaning |
|---|---|
| `meter_enable` | ON/OFF — whether the meter was active for this signal. |
| `bot` | emitting bot name, e.g. `GhostSniperBotV2`. |
| `magic` | bot magic number. |
| `symbol` | symbol. |
| `direction` | BUY/SELL. |
| `regime_fired` | regime the bot saw at signal time. |
| `regime_meter` | meter's pressure label for the bar: SURGE / NEUTRAL / DEPLETED. |
| `ATR@signal` | ATR at signal time. |
| `conviction@signal` | bot's conviction at signal time. |
| `spread@signal` | spread at signal time. |
| `tick_volume@bar` | tick_volume of the bar the signal is evaluated on. |
| `tv_surge_ratio` | tick_volume / rolling mean tick_volume. 1.0 = flat. |
| `atr_pct@M15` | M15 ATR percentile at signal time, -1 if unknown. |
| `body_pct@M15` | M15 body-range percentile at signal time, -1 if unknown. |
| `meter_decision` | PASS / MOVED / FILTERED / HELD / HELD_RELEASED / HELD_EXPIRED / IGNORED / PASS_PRE_GATE / RESOLVED_SHADOW_PROXY. |
| `decision_reason` | stable short reason code — see DECISION_REASONS in pressure_config. |
| `hold_started_ts` | unix timestamp the hold started, 0 if no hold. |
| `hold_timeout_ts` | unix timestamp the hold released/expired, 0 if still open. |
| `signal_age_s` | seconds from signal to outcome/release. |
| `outcome_event` | FILLED / RELEASED / EXPIRED / STILL_OPEN / RESOLVED_SHADOW. |
| `outcome_minutes` | minutes from signal to outcome, -1 if still open. |
| `outcome_pnl_usd` | realised PnL in USD when known. |
| `confidence@signal` | bot's own confidence/conviction at signal. |
| `spread_cost_ratio@signal` | spread / stop distance proxy from the risk guard. |
| `holding_penalty_usd` | modelled opportunity cost of holding the signal. |
| `overlap_cost_usd` | modelled cost when a held signal fills into a less favourable bar. |
| `tp_dist_px@signal` | bot's intended TP distance in price units at signal. |
| `benchmark_pnl_usd` | proxy PnL the same signal would have had if entered at the release/bar time under the same SL/TP. |
| `blocked_metric_value` | the numeric meter output that caused a MOVED/FILTERED decision, e.g. tv_surge_ratio or atr_pct@M15. |

**Run-metadata columns (one value per run, repeated on every row so weekly files are self-contained):**

`run_id`, `process_start_utc`, `symbol_allowlist_snapshot`, `meter_calib_snapshot`, `risk_guard_config_snapshot`, `shadow_config_snapshot`, `cab_immediate_exit_snapshot`, `dispatch_slot_ms`, `park_slot_ms`, `allocator_rejections`, `raw_logging_mode`.

The `meter_calib_snapshot` is the single line that records which constants were active for the run. That is the column you compare first when you ask “did the meter change between weeks, or did the book change?”

---

## The two rows per Ghost signal

The design invoices each Ghost signal twice, on purpose, so the pre-gate intent and the post-gate decision are both measurable:

1. **Pre-gate invoice** — emitted by the shadow at the signal point, before any gate. `meter_decision = PASS_PRE_GATE`, `decision_reason = PRE_GATE_INVOICE`. This is the “what the bot wanted” row.
2. **Decision row** — emitted by the router after the meter evaluates the same signal. This is the “what the meter let through / held / blocked” row.

For cab and ST there is only the decision row (pass-through), because the shadow only tracks Ghost.

---

## What changed in the runtime wiring

- The runner now creates one `KpiWriter` per run and snapshots:
  - process start UTC,
  - symbol allowlist,
  - meter calibration (constants),
  - risk guard config,
  - shadow config,
  - CAB immediate_exit,
  - dispatch/park slot timing and allocator rejections if the runner later fills them,
  - raw_logging_mode.
- The runner attaches that writer to the router and to the shadow.
- The router writes one invoice row per signal it sees, then evaluates the meter for eligible bots, then writes the decision row. It keeps a small in-memory hold map keyed by signal identity so the meter can keep a signal held across cycles.
- The shadow writes the pre-gate invoice row at `on_signal` and an outcome-proxy row at resolution. The shadow's outcome row is a proxy for the mirror's resolution, not the live book's real PnL — the live book's fill/exit is the authoritative PnL source and is logged by the bot at fill time.

---

## What to compare next week

**First comparison: invoice volume and composition.**

- Count of `PASS_PRE_GATE` rows per bot per day vs count of decision rows per bot per day. If they diverge, something in the wiring between shadow and router is dropping a signal class — that is a bug, not a strategy result.
- `regime_meter` distribution per bot per day. This is the first real read on whether the meter is even seeing pressure variation in the live book, or whether every bar comes out NEUTRAL.

**Second comparison: decision mix for Ghost only.**

- `meter_decision` counts per reason, per day, for `GhostSniperBotV2`.
- Only after those two are clean do you compare outcome: `outcome_pnl_usd`, `outcome_minutes`, and the proxy `benchmark_pnl_usd` for held-released vs passed signals. That comparison is the honest “did holding help” read, and it cannot be trusted until the invoice/decision row counts match.

**Do not compare PnL first.** The week-1 comparison that matters is “did the meter see and classify the same signals the bot emitted?” If it did not, the PnL comparison lies.

---

## What is deliberately not in this version

- No true bid/ask tick-ratio pressure meter. That needs tick bid/ask data we do not have historically and would need to be collected going forward before it can be backtested.
- No hold-until-neutral feature in the book yet. The meter can invoice a hold and can hold in the decision engine, but the first week is a measurement week, and the hold-to-release path is only live if you turn the constants on.
- No cab or ST gating. They are pass-through logged only, because the strongest pre-existing evidence is on ATR per bot, not yet on tick-volume pressure. That is the current honest scope.

---

## Places to read next week

- `v2/meter_signals_<run_id>.csv` — the raw per-signal KPI surface.
- `v2/core/pressure_config.py` — the constants and the column order.
- `v2/core/pressure_meter.py` — the decision engine, if you want to see exactly why a given reason fired.
- `v2/week12_signal_log.py` — the writer, if you want to see exactly what went into each row.
- `v2_unified_runner.py` — the wiring, if you want to see what was snapshotted for the run.
