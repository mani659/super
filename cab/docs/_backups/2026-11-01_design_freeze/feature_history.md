# Feature History & Validation Register

| Feature / Logic | Status | Rationale & Historical Notes |
| :--- | :--- | :--- |
| **Tri-Vector ADX Regime Gating** | Active | Routes execution logic based on momentum. Prevents mean-reversion strategies from fighting strong trends (ADX 30-60) and grid strategies from blowing up in breakouts (ADX > 30). |
| **Intraday Session Filter** | Active | KPI data proved Asian/Early London entries suffered severe negative expectancy. H4 entries are now gated to the London/NY Overlap and NY Sessions. |
| **JSON State Persistence** | Active | Replaced RAM-only dictionaries in `metrics.py`. Solved the critical MT5 `uint64` serialization bug that was wiping trade risk context and defaulting harvested logs to `0.00R` after script restarts. |
| **The "Protector" & Elastic Trailing** | Active | Locks Break-Even + Buffer at 1.0R floating profit, then trails dynamically. Greatly improved MFE capture rates during high-momentum events like NFP. |
| **The "Reaper" (Active H1 Kills)** | Active | Transitioned from passive tracking to active execution. Cuts losing trades early (avg -0.5R) if H1 structure breaks heavily against the H4 entry, mathematically saving massive capital over time. |
| **Dynamic Risk Equalization** | Active | Replaced fixed `LOT_SIZE = 1.0`. Calculates volume dynamically to risk exactly 1% per setup, normalizing the severe nominal drawdowns previously caused by USOILm. |
| **Strict 1-Position Limit** | Conditional | Maintained for the Inversion and Continuation vectors for statistical purity. Lifted exclusively for the Grid vector to allow dynamic scaling and averaging. |
| **Fixed 1:2R Target Exits** | Scrapped | Replaced by the "Harvester" (closing >2.0R on M15 wick exhaustion) and Elastic Trailing mechanisms. |
| **Grid Recovery Addon** | Active | ADDON must be a recovery leg, not a second BASE. Sized from the BASE open loss + cost buffer over a conservative recovery distance, 2R ceiling, 3% basket-risk cap, `GRID_MAX_LEGS = 2`. Multi-leg books exit at breakeven + costs (`GRID_BE_RECOVERY`); single-leg BASE harvest unchanged. ADX<30 add / ADX>35 kill unchanged. See `docs/grid_recovery_addon_notes.md`. |
| **Symbol Retirement** | Active | GBPUSDm, USDJPYm, EURGBPm blocked from new entries after the post-gate scoreboard (GBP approx -1288, USDJPY approx -799, EURGBP approx -292). `manage_*` still runs on open tickets. |

## [v2.1.0] - 2026-08-22 (Week 2 Regime & Risk Hardening)

### Added
- **H4 Macro Trend Bias Filter (`cab/strat_inversion.py` & `cab/shared_utils.py`):**
  - Added vectorized `get_ema()` helper in `shared_utils.py`.
  - Injected an H4 50-period EMA filter into `execute_inversion_entries()`.
  - Restricts Inversion entries (ADX > 60) from taking counter-trend positions during macro trends (rejects Shorts when `Price > EMA50`; rejects Longs when `Price < EMA50`).
- **Behavioral Pacing & Geometric Spacing (`cab/strat_grid.py`):**
  - **Adverse Velocity Pacing Gate:** Enforced a 30-minute minimum cooldown (`MIN_ADDON_COOLDOWN_SECONDS = 1800`) between grid layers to prevent rapid stacking during intrabar vertical expansions.
  - **Geometric Step Expansion:** Add-on grid spacing dynamically widens per layer based on H4 ATR ($Step_n = \text{H4\_ATR} \times (1.0 + (n - 1) \times 0.5)$).
  - **Hard Layer Cap:** Enforced a maximum 5-position basket cap (`MAX_GRID_LAYERS = 5`).

### Preserved
- **Continuation Vector (`cab/strat_continuation.py`):** Maintained active dual-execution (Market Trend Entries + 24-Hour Pending Trap Stop Orders `CONT_TRAP_BUY / SELL`) without modification to continue multi-week data collection.

## [v2.1.1] - 2026-08-30 (Enhanced Telemetry — Observation-Layer Only)

### Added
- **Enriched Trade Context (`cab/metrics.py`):**
  - `register_trade_context()` now accepts and persists 6 additional fields: `adx`, `plus_di`, `minus_di`, `ema50`, `session`, `subtype`.
  - All fields are optional with safe defaults (0.0 / "OTHER" / "UNKNOWN") so existing call sites do not break during transition.
  - Stored to `trade_context.json` alongside existing risk/spread/slippage data.
- **Grid Notional Risk (`cab/strat_grid.py`):**
  - Grid base and addon entries now calculate a notional `risk_amount` using `H4_ATR × ATR_MULT_SL` as the theoretical SL distance.
  - Previously hardcoded to `0.0`, making R-multiples for grid trades meaningless. Now computable for future analysis.
- **Enriched Harvest Log (`cab/metrics.py`):**
  - `harvest_closed_trades()` now includes `ADX`, `Sub` (subtype), and `Session` in the log line.
  - Enables post-trade analysis by regime and entry type without manual correlation.
- **Strategy Call Sites Updated:**
  - `strat_inversion.py`: Passes `adx`, `plus_di`, `minus_di`, `ema50` (H4 EMA), `session` (hour-derived), `subtype` (INV_EXH_BUY / INV_EXH_SELL).
  - `strat_continuation.py`: Passes `adx`, `plus_di`, `minus_di`, `session`, `subtype` (CONT_TREND_BUY / CONT_TREND_SELL / CONT_TRAP_BUY / CONT_TRAP_SELL).
  - `strat_grid.py`: Passes `adx`, `session`, `subtype` (GRID_BASE / GRID_ADDON) with notional risk.

### Zero Trading Logic Changes
- No entry conditions, exit conditions, risk sizing, position management, or strategy behaviour was modified.
- All changes are observation-layer only (logging, telemetry, context storage).
- Consistent with ADR-003 (Incubation Mandate) and ADR-004 (Enhanced Logging permitted during incubation).

## [observation] - 2026-09-19 (Post-Gate Segment 1: Sep 13–19)

### Runtime Behaviour — No Code Changes
- **ENABLE_CONTINUATION=False** active since 13 Sep 2026. Zero CONTINUATION ENTRY lines on/after 13 Sep.
- Inversion (9995551) and Grid (9995553) live and managing normally.
- manage_continuation still runs (existing positions managed, no new entries).

### Segment 1 Results (MT5 account 262924445)
- 22 closed trades, net ≈ +$1,415 (16 winners / 6 losers).
- Grid vector (BASE+ADDON): n=16, net ≈ +$1,549. ADDON legs (n=4, +$1,432) dominated BASE legs (n=12, +$118).
- Inversion: n=3 (EURUSDm), net ≈ –$134. All exits H1_STRUCT_INVALID.
- Continuation: 0 entries (disabled by design).
- Single USDJPY ADX-kill: –$1,007 (–1.20R), confirming grid path risk remains structural.
- No loss caps breached. All management operational.

### Key Observation
Grid ADDON legs drove nearly all profit this segment. BASE legs were near-flat. This is segment-1-only — not a locked pattern. Formal sample (2 weeks or 30 closes) still incomplete.

## [observation] - 2026-09-26 (Post-Gate Segment 2: Sep 20–25)

### Runtime Behaviour — No Code Changes
- **ENABLE_CONTINUATION=False** still active. Zero 9995552 deals Sep 20–25.
- Inversion (9995551) and Grid (9995553) live and managing normally.
- No parameter, filter, or risk changes during the segment.

### Segment 2 Results (MT5 account 262924445)
- 14 closed trades, net ≈ +$2,809 (11 winners / 3 losers).
- Grid vector (9995553): n=10, net ≈ +$1,829, 10W/0L. Exit mix per
  production log: 19× GRID_VWAP_TARGET harvest events, zero
  GRID_KILL_ADX35 — VWAP-dominated, no ADX-kill repeat.
- Inversion vector (9995551): n=4, net ≈ +$980, 1W/3L. BTCUSDm
  +$1,336 trail winner against EURUSDm –$159 and GBPUSDm –$197
  H1-structure scrapes.
- Continuation: 0 entries (disabled by design).
- No loss caps breached. All management operational.

### Full-Window Status
- Sep 13–25 combined: n=36, net ≈ +$4,224, 27W/9L.
- Formal sample criteria met (30-close threshold passed, net ≥ $0).
- Continue-as-is pending operator decision. No automatic code changes.

### Key Observation
Grid perfect 10/10 via VWAP this segment; Inversion still mixed (one
trail runner paying for three small early cuts). Absence of an ADX-kill
in Seg 2 does not retire the Seg 1 structural-risk finding — one quiet
week is not proof. Theory 1/2 remain research-only
(`docs/grid_delay_entry_research_notes.md`).

## [observation] - 2026-09-26 (Post-gate full sample + offline verdicts)

### Runtime Behaviour — No Code Changes
- Post-gate full sample: n=36, net ≈+$4,224 (27W/9L, Sep 13–25).
  Cont OFF throughout; Inv+Grid live and unchanged.
- Grid-led (Seg 2: 10/10 via VWAP, zero ADX-kill).
- Formal sample complete; continue-as-is. No automatic code changes.

### Offline Backtest Verdicts — Research Only, No Live Code
- Theory1 depth-only rejected: E[R] −0.114 (n=786 entered) vs live
  BASE(+addon) E[R] +0.027 (n=1,633). Do not deploy live.
- Inv B2 M15-align rejected (E[R] −0.006, misses 5/6 big winners).
  B1 +1h neutral (+0.021, not deployed). No live Inv delay.
- ZR/box remains out of scope. No new magics.

## [v2.1.2] - 2026-09-05 (M5 LTF Snapshot Telemetry — Diagnostic Only)

### Added
- **LTF Context Snapshot (`cab/shared_utils.py`):**
  - New function `snapshot_ltf_context(symbol, signal_direction)` captures M5 microstructure at the moment an H4 inversion signal fires.
  - Returns a dict with: `m5_atr`, `h4_atr`, `atr_ratio` (m5/h4), `m5_dist_to_swing_atr`, `m5_structure`.
  - Structure labels: `AT_OR_ABOVE_HIGH`, `NEAR_HIGH`, `MID_RANGE`, `NEAR_LOW`, `AT_OR_BELOW_LOW`.
  - Direction-aware distance: BULLISH signals measure distance from swing low; BEARISH signals measure distance from swing high.
  - Reuses existing `get_atr()` for both timeframes — no duplicate TR calculation.
  - Robust fallbacks: returns safe defaults (0.0 / "UNKNOWN") on missing rates, zero ATR, or None signal.
- **Extended Trade Context (`cab/metrics.py`):**
  - `register_trade_context()` now accepts 4 additional optional kwargs: `m5_atr`, `atr_ratio`, `m5_dist_to_swing_atr`, `m5_structure`.
  - All default to safe values (0.0 / "UNKNOWN") — fully backward compatible.
  - Stored in `trade_context.json` alongside existing fields.
- **Enriched Harvest Log (`cab/metrics.py`):**
  - Harvest log line now appends `ATR_Ratio` and `M5_Struct` for post-trade analysis.
- **Strategy Call Sites (`strat_inversion.py`, `strat_continuation.py`, `strat_grid.py`):**
  - Each strategy calls `snapshot_ltf_context()` after a successful entry and before `register_trade_context()`.
  - Fields passed via `**ltf` unpacking — no manual field duplication.
  - Grid addon entries use basket direction (`"BULLISH"` / `"BEARISH"`) for the snapshot call.

### Management Robustness Fix (Non-Strategy)
- `strat_inversion.py` and `strat_continuation.py`: Added `ENTRY_TYPES` tuple to `manage_*` functions so pending order types (BUY_STOP, SELL_STOP, BUY_LIMIT, SELL_LIMIT) are not silently skipped when resolving initial R from history.
- Added `pos.sl` fallback when history orders are missing or have SL=0 (common for filled pending orders).
- Reduces `[SKIP]` spam in logs without changing any exit logic or management behaviour.

### Purpose
- Enables post-trade analysis of the question: "Was price already extended on M5 when the H4 inversion signal fired?"
- `atr_ratio` captures the intraday volatility regime relative to the macro timeframe.
- `m5_structure` captures whether the entry was chasing an extended move or entering from a balanced position.

### Zero Trading Logic Changes
- No entry conditions, exit conditions, risk sizing, position management, or strategy behaviour was modified.
- All changes are observation-layer only (logging, telemetry, context storage).
- Consistent with ADR-003 (Incubation Mandate) and ADR-004 (Enhanced Logging permitted during incubation).

## [v2.1.5] - 2026-10-17 (Grid Recovery Addon + Symbol Retirement)

### Added
- **Symbol retirement (`cab/config.py`):** `RETIRED_SYMBOLS = ["GBPUSDm", "USDJPYm", "EURGBPm"]`,
  enforced in `execute_grid_entries()`, `execute_inversion_entries()` and
  `execute_continuation_entries()` before any `order_send`. `manage_*` still runs on
  tickets already open; no new entries on retired symbols.
- **Recovery-driven ADDON sizing (`cab/strat_grid.py`):** new `_recovery_addon_lot()`
  sizes the single addon from the BASE leg's open loss + a cost buffer, divided by a
  conservative recovery distance:
  `raw_lot = (base_open_loss + max($5, 5% * base_open_loss)) / (max(0.5 * adverse, 0.25 * H4_ATR) * $/price/lot)`,
  clamped to `[1R unit, min(volume_max, 2 * 1R unit)]` and then subject to the existing
  3% `MAX_BASKET_RISK_PCT` cap (which still BLOCKs the addon rather than being raised).
  `[GRID ADDON RECOVERY]` logs base_loss / need / raw_lot / final_lot / cap_ok.
- **Hard leg ceiling:** `GRID_MAX_LEGS = 2` — BASE + one recovery addon. The 3-5 layer
  ladder can no longer happen; `_calculate_grid_addon_lot()` is retained but unused.
- **Multi-leg breakeven exit (`cab/strat_grid.py`):** once a basket has >= 2 legs it
  closes at `basket P/L >= max($5, $2 * legs)` with reason `GRID_BE_RECOVERY`
  (`[GRID HARVEST] BE+costs exit`), or at a VWAP touch when the book is >= $0.
  It no longer waits for `vwap +/- 0.5 * H4_ATR`.
- **Config constants:** `GRID_MAX_LEGS`, `GRID_ADDON_MAX_UNITS`, `GRID_RECOVERY_DIST_ATR`,
  `GRID_COST_BUFFER_USD_FLOOR`, `GRID_COST_BUFFER_PCT`, `GRID_COST_EXIT_USD_FLOOR`,
  `GRID_COST_EXIT_PER_LEG_USD`.
- **Verification harness:** `cab/test_grid_recovery.py` — offline stub-MT5 checks for
  sizing, the 2x cap, the 2-leg ceiling, the risk-cap block, the ADX<30 gate, the
  retired-symbol skip, single-leg harvest, multi-leg BE exit and the ADX>35 kill.

### Unchanged
- Single-leg BASE behaviour: entry on H4 inversion, harvest at `vwap +/- 0.5 * H4_ATR`
  (ADX 30-35 escape hatch unchanged).
- Addon only while H4 ADX < 30; full basket kill at ADX > 35.
- Inversion entry/manage math, loss caps, portfolio caps, magic numbers.
- `ENABLE_CONTINUATION = False`; no Continuation change in this changeset.

### Why
Multi-leg books, not BASE legs, drove the post-gate red weeks (GBP loss-cap, BTC ADX kill),
and recorded addon lots were ~= BASE or smaller — structurally unable to recover the BASE
loss, i.e. a "second BASE with a worse entry". The operator decision was therefore: keep
multi-leg only as a recovery product (recovery-sized addon + BE+costs exit), or scrap the
addon entirely. Full rationale, formula and the BASE-only fallback (winner BASE |MAE|
median ~= $133 / mean ~= $208) are in `docs/grid_recovery_addon_notes.md`.

## 2026-10-24 — CAB Smart Recovery v1 (demo hypothesis)

### Added
- **Feature flag and demo design (`cab/config.py`):** `SMART_RECOVERY_V1` selects the new A/B/C Grid path; `False` preserves the preceding same-direction recovery implementation. BASE uses 45% of the 3% basket-risk budget. Smart recovery defaults to M15, four consecutive completed-bar breaks, a 2% basket equity fuse, 24-hour multi-leg limit, and at most three total entries.
- **State-directed recovery (`cab/strat_grid.py`):** B opens opposite BASE only after the existing 1 H4 ATR adverse step and a confirmed AGAINST state. WITH and CHOP skip. Recovery B/C can open at ADX 30–35; any open smart basket closes at ADX >=35.
- **Cumulative basket accounting:** A confirmed state flip closes B, records its realized P/L, and sizes C against the remaining basket hole. The realized result is persisted and included in BE, fuse, and C calculations. Mixed-direction baskets now use basket-level management rather than being skipped.
- **Fuse and failure handling:** 2% BASE-entry-equity basket fuse, 24-hour recovery time fuse, BE+costs exit, and full-basket flatten if recovery sizing cannot cover 50% of need within the remaining gross risk budget. A failed recovery order also flattens the basket.
- **Design and verification:** Frozen rules and an example lot calculation are in `docs/smart_recovery_v1_spec.md`; offline checks are in `test_smart_recovery_v1.py`.

### Experiment boundary
- This is a demo hypothesis, not evidence of a profitable recovery edge. The 3% notional risk budget uses an ATR-based hypothetical stop; the basket equity fuse is the actual software-enforced floating-loss exit. Grid orders still carry no broker-side SL.
- The earlier same-direction recovery remains callable by setting `SMART_RECOVERY_V1 = False`.
