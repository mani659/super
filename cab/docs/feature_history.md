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

## [design freeze] - 2026-11-01 - Smart Recovery v1.1 (pre-code)

Week 2 evidence: timer killed mid-repair hedges; lone BASE +$4.5k unmanaged (#2130291452, manual close); BASE ~45% budget too heavy (EUR B covered ~71% of need); RETIRE/CHOP spam (21k/3.4k lines); 0 GRID_BE_RECOVERY; USOIL VWAP scrape +$395 still works.

Frozen for next implementation (see docs/smart_recovery_v1_1_design_freeze.md):
- Throttle RETIRE/SMART ADDON SKIP/CHOP logs (per symbol per state change or per H4 bar)
- BASE_RISK_FRAC = 0.25 (of 3% basket budget)
- Lone BASE: 50% at VWAP touch + trail the rest (stop = max(BE + cost buffer, peak - 0.40 x peak MFE)); if VWAP never touched but MFE >= 1.0R, trail full remaining size
- Basket: BE + costs primary (GRID_BE_RECOVERY); 40% retrace from peak basket MFE secondary (GRID_BASKET_PEAK_RETRACE)
- Multi-leg time stop OFF (MULTI_LEG_TIME_STOP_ENABLED = False) or 120h (no-swap account)
- Keep: BASKET_EQUITY_STOP_PCT = 0.02, ADX >= 35 kill, cap-fail flatten, AGAINST-only B, retired universe, Cont OFF

No .py changes in this pass.

## [v2.1.6] - 2026-11-01 (Smart Recovery v1.1 implementation)

Implements the design freeze of 1 Nov 2026 (docs/smart_recovery_v1_1_design_freeze.md).
Code touched ONLY inside cab/: `config.py`, `strat_grid.py`, `test_smart_recovery_v1.py`,
`test_grid_recovery.py` (flag pin), `main.py` (one startup [POLICY] log line). Backups:
`cab/_backups/2026-11-01_v1_1_impl/`.

### Constants (config.py)
- `BASE_RISK_FRAC = 0.25` (was 0.45) - BASE now 25% of the 3% basket budget (freeze B2).
- `MULTI_LEG_TIME_STOP_ENABLED = False` - multi-leg time stop OFF (no-swap account; Week 2
  timer killed mid-repair hedges). `MULTI_LEG_MAX_HOURS = 24` kept for one-line rollback.
- `BASKET_PEAK_RETRACE_FRAC = 0.40` - flatten all legs on a 40% retrace from basket peak
  floating P/L (peak must have been strictly positive). Tag: `GRID_BASKET_PEAK_RETRACE`.
- `LONE_BASE_VWAP_PARTIAL_FRAC = 0.50`, `LONE_BASE_TRAIL_MFE_FRAC = 0.40`,
  `LONE_BASE_TRAIL_ARM_R = 1.0` - lone-BASE half@VWAP + trail (freeze B3).

### strat_grid.py
- Exit precedence in `_smart_exit_reason()`: equity fuse -> ADX>=35 -> BE+costs ->
  basket peak-retrace -> (lone-BASE rules in manage) -> time stop ONLY if flag True.
- New lone-BASE manager `_smart_lone_base_manage()` + `_smart_partial_close()`:
  50% close at VWAP touch (`GRID_VWAP_PARTIAL`), trail stop = max(BE+costs,
  peak - 0.40 x peak MFE) -> `GRID_TRAIL_EXIT` on the remainder; trail arms on full
  size if floating MFE >= 1.0R without VWAP. Min-lot fallback documented: full close
  (`GRID_VWAP_TARGET`) when the 50% partial or its remainder is below broker min lot.
- B1 log throttle (`_log_throttled_ok`): [RETIRE] / [SMART ADDON EVAL] /
  [SMART ADDON SKIP] at most once per state change or H4 bar on the SMART path only.
- Recovery entry: coverage < 100% of need after the risk clamp now logs a warning.
- `SMART_RECOVERY_V1 = False` path untouched (legacy tests 14/14, flag pinned OFF).

### Tests
- `test_smart_recovery_v1.py` 13 -> 21 checks (v1.1 cases T1-T11 incl. partial/trail,
  peak-retrace, time-stop flag on/off, throttle, min-lot fallback) - 21/21 pass.
- `test_grid_recovery.py` flag-off regression - 14/14 pass. `py_compile` clean.

### Metrics
- New exit tags flow through existing `log_structural_flip` -> HARVESTED lines:
  `GRID_VWAP_PARTIAL`, `GRID_TRAIL_EXIT`, `GRID_BASKET_PEAK_RETRACE`.

## [v2.1.7] - 2026-11-02 - [SMART TRAIL] lone-BASE trail status log (observability only)

- `cab/strat_grid.py`: in `_smart_lone_base_manage`, after the trail stop is
  computed and before the exit comparison, emit
  `[SMART TRAIL] {sym} floating=${cycle_pnl} peak=${peak} stop=${stop} locked>=${stop} | vol={base.volume} armed=1 partial={0|1}`
  at most once per closed M15 bar id per symbol via the existing
  `_log_throttled_ok(sym, "TRAIL_STATUS", "trail", m15_bar_id)` throttle
  (bar id = closed-bar time, rates index 1, same lock discipline as other bar
  locks; on fetch failure the bar id degrades to "" which keeps it at
  at-most-once-per-process, never per-cycle spam). Emits on the first armed
  cycle as well. ASCII ">= " replaces the non-ASCII >= glyph in the field name
  because the console codepage would drop it; the tag and every field value is
  unchanged. No LONE_BASE_* constants, exits, partials, recovery, ADX or
  equity-fuse logic touched - the stop printed IS the live exit stop.
- Tests: `test_smart_recovery_v1.py` adds T12 (same bar -> exactly 1 line; new
  bar id -> next line allowed; not armed -> 0 lines; no close/order byproducts)
  - 22/22 pass; `test_grid_recovery.py` flag-off 14/14; `py_compile` clean.

## [observation] - 2026-11-07 (Smart Recovery v1.1 measurement week Nov 2–7 — no code change)

- Read-only measurement of the v1.1 freeze in live conditions; reconcile in
  `Super/docs/week_Nov2_7_v11_measurement.md` (script:
  `Super/research/reconcile_partial_trail_nov2026.py`). 11 GRID_BASE lifecycles
  closed Nov 2–7, week closed P&L **+$1,469.07** (statement-authoritative,
  `ReportHistory-262924445.xlsx` stamp 2026.11.07 11:07).
- **Machinery: yes.** Lone-BASE half@VWAP + trail ran 9/9 — every partialized
  cycle completed a `GRID_TRAIL_EXIT` on the remainder (0 partial-only);
  `[SMART TRAIL]` printed the live floor once per M15 bar. Partial legs
  $692.96 + remainders $842.15 = green $1,535.11.
- **Fuses: yes.** 2 × `GRID_KILL_ADX35` (BTC −$62.12, ETH −$3.92) behaved as
  designed — small tails at 0.25 BASE risk. `GRID_BE_RECOVERY` 0 (M15 stayed
  CHOP, no AGAINST B), `GRID_TIME_STOP` 0 (off by design).
- **Edge: no.** Green scrapes (~$70–85) plus one $334 lifecycle establish the
  mechanics work, not edge; outlier rule from
  `Super/docs/research_adx_path_edge_2026-11-05.md` stands, no edge claimed.
- **Recovery: n/a.** Multi-leg path untested (no AGAINST B this week); carry
  to the next v1.1-unchanged week.
- Logging nuance (affects $ reconciliation and any future log-based stat): a
  partial+trail lifecycle emits TWO HARVESTED lines, each carrying only its
  half — the partial line the partial-only $, the final trail line the
  remainder-only $ (e.g. USOIL 2161351393: partial $79.74 + final $254.50 =
  statement lifecycle $334.24). Last-per-ID dedupe therefore undercounts
  partial-heavy cycles; the statement Positions profit is authoritative.
- Statement-total note: Total Net Profit moved −$700.88 (Nov 1 stamp) →
  +$2,827.36 (Nov 7 stamp) while only $1,469.07 closed in-window — export-window
  drift (export spans first close 2026-08-10), not missing bot profit. Quote
  week P&L per-ticket, never as a statement delta.

## [design note] - 2026-11-07 - ADX kill vs mixed recovery books (NO CODE THIS PASS)

- Operator/architect note captured before v1.2 design work opens: the ADX ≥ 35
  full-basket kill is **appropriate for lone-BASE (or same-direction addon)**
  books — regime left the scrape world, flatten as today. For **mixed books**
  (BASE one way, recovery B opposite) a blind ADX ≥ 35 full flatten can cancel
  the repair: rising ADX often *is* the move the recovery leg is aligned with
  to cover BASE.
- v1.2 candidates (design-only, exclusive pick at a future freeze): (a) suppress
  ADX full kill while mixed (rely on BE+costs / basket peak-retrace / equity
  fuse); (b) reduce/close only the regime-wrong leg; (c) ADX soft-warn only.
  The hard 2% equity fuse remains in every candidate.
- **No code this pass. The live v1.1 ADX ≥ 35 kill is UNCHANGED for the
  Nov 8–14 measurement week** (no mixed-book exception in code); trackers:
  `todo_ledger_shared_2026-11-05.md` P2.11 point 5 +
  `smart_recovery_v1_2_design_notes.md`. CAB-only concept (multi_pair has no
  mixed grid-recovery product).

## [observation] - 2026-11-14 (SR v1.1 measurement week 2: Nov 8–14 — no code change)

- Statement-authoritative close (stamp 2026-11-14 16:12): **4 lifecycles,
  net +$574.11** — EURUSDm 2213608297 partial+trail **+$120.34** (partial log
  $64.90 + statement remainder $55.44), ETHUSDm 2208347698 Inv TRAILING_STOP
  **+$604.10**, ETHUSDm 2222265149 Inv H1_STRUCT_INVALID **+$37.77**, EURUSDm
  2223130905 `GRID_KILL_ADX35` **−$188.10** (MAE −$299.20). `GRID_BE_RECOVERY` 0,
  `GRID_TIME_STOP` 0. AUDNZDm BASE (13 Nov) open at week end — excluded.
- **Machinery: OK again** — 1/1 partial→trail complete (partial at VWAP,
  remainder trail exit 36 s later, `[SMART TRAIL]` floor printed at the live stop).
- **Book split honest read:** Grid/SR **−$67.76** (+$120.34 − $188.10) vs
  Inversion **+$641.87** — the green week is mostly Inversion ETH; no grid-side
  edge evidence added (n=2 grid lifecycles).
- **Recovery: still n/a** — no AGAINST B, M15 CHOP all week; three consecutive
  weeks with `GRID_BE_RECOVERY = 0`, so v1.2 stays gated on a multi-leg sample.
- **Edge: no.** Week 1 +$1,469.07 on 9 grid lifecycles vs week 2 +$574.11 on
  2 grid + 2 Inv — constructionally different activity, alternating mix;
  outlier rule stands.
- Log nuance repeated this week: a trail exit can log `GRID_TRAIL_EXIT KILLED`
  with no second HARVESTED profit line — the remainder is statement-only.
  Never last-per-ID dedupe; never statement-total deltas.
- Freeze confirmation: `[POLICY] Smart Recovery v1.1` unchanged (0.25 frac,
  time-stop off, peak-retrace 0.4, half@VWAP + trail MFE 0.40 / arm 1.0R,
  equity 2% + ADX≥35 + cap-fail fuses); ADX ≥ 35 kill exercised once and
  unchanged. Next week: third pure measurement week.

## [observation] - 2026-11-21 (SR v1.1 measurement week 3: Nov 15–21 — no code change)

- Statement-authoritative close (stamp 2026.11.21 12:35, account 262924445):
  **14 lifecycles, net +$1,641.24**, 12 W / 2 L. Balance $91,517.40, equity
  $91,517.40, flat at week end. Comm/swap $0.00 on every row (no-swap account).
- **Grid/SR: 10 closes, +$1,562.90, 10 W / 0 L — 10/10 partial→trail.**
  Partials $788.14 + remainders $774.76 = **50.4% / 49.6%** split (wk1 was
  45/55; stable). `GRID_VWAP_TARGET` fallback fired 0. Both halves are visible
  as separate Deals rows this week, so the split is statement-derived, not
  reconstructed from the log.
- **Inversion: 4 closes, +$78.34, 2 W / 2 L**, all `H1_STRUCT_INVALID` —
  EUR −$152.46 / EUR +$234.36 / XAG +$235.80 / EUR −$239.36. No trailing-stop
  exit this week (wk2 had one at +$604.10). ADX at entry 60.1–70.3.
- **Machinery: OK, third week running.** 8 `[SMART BASE ENTRY]` all
  `BASE_RISK_FRAC=0.25`, ADX 17.6–30.0; 4 `[EXHAUSTION ENTRY]` ADX 60.1–70.3;
  `[POLICY]` identical at both startups (15 Nov / 18 Nov).
- **Fuses: first kill-free week.** `GRID_KILL_ADX35` 0, `GRID_TIME_STOP` 0,
  `GRID_BE_RECOVERY` 0 (fourth consecutive week). A clean week is a regime
  outcome, not a reduced tail: the same rule cost −$66.04 (wk1) and −$188.10
  (wk2).
- **Recovery: still untested.** 0 AGAINST in 79 `[SMART ADDON EVAL]` lines
  (77 CHOP / 2 WITH_TREND), 0 `[GRID ADDON RECOVERY]`, 2 `[SMART ADDON SKIP]`,
  and **0 same-symbol overlapping positions since 1 Nov** — max legs = 1 for
  the entire v1.1 period. v1.2 gates unsatisfied; sample still 0.
- **Edge: no.** Highest net and most closes of the three weeks, but the
  **lowest average lifecycle (+$117.23** vs +$133.55 / +$143.53). Best trade
  +$235.80 = 14.4% of net (wk2 was 105% on one ETH trade) — removing it still
  leaves +$1,405.44, so this week is the first that does not require an
  outlier. That is a robustness property, not an edge claim. Outlier rule from
  `Super/docs/research_adx_path_edge_2026-11-05.md` stands.
- **Trail observation (recorded, not actioned):** remainders exited 60–61 s
  after their partial in 10/10 cycles and beat the partial price in only 1/10.
  A full close at the partial price would have earned **+$1,604.67** vs
  +$1,562.90 — a **+$41.77 / 2.7%** give-up. Noise-sized on one week, but it
  is the null any future trail change must beat. No change this week.
- Log nuance extended: the log has multi-hour coverage gaps (e.g. 18 Nov
  07:00 → 17:34), one Grid entry line is missing, and timestamps run **+3 h**
  vs statement server time. Treat log event counts as a floor; join by ticket
  id only. Statement remains the lifecycle authority; never statement deltas.
- Dual book: multi_pair same window **21 closes, −$329.79** (broad grind;
  USTECm −$183.07, USDJPYm −$132.20, EURUSDm −$99.19). Books/policies stay
  separate, no cross-copy. Edge not claimed on either.
- Decision: **week Nov 22–28 = fourth pure v1.1 measurement week, unchanged.**
  ADX ≥ 35 full-basket kill live as coded (no mixed-book exception); v1.2
  remains P2.11 design-only.
- **Runner state at close: not running.** Checked 21 Nov 13:08 — no CAB `cab_watcher`
  process, no MetaTrader terminal. Heartbeat says `ONLINE | 2026-11-21 12:36:11` but the
  production log has no line after 20 Nov 23:28:14, so a start at 12:36 left a heartbeat and
  nothing else. Week 4 measures nothing until a human starts MT5 `Copy (2)` and the runner and
  sees a fresh `[POLICY]` line. Nothing was started or stopped this pass.

## [v2.1.8] — 2026-11-28 D1 chop loss gate (−0.75R)

**Classification:** design freeze + code (CAB standalone only). No change to the
entry signal, recovery AGAINST rules, VWAP partial, trail formula, BASE_RISK_FRAC,
ADX thresholds, retired universe or `ENABLE_CONTINUATION`.

**Week Nov 22–28 evidence (fourth v1.1 measurement week):** `GRID_BE_RECOVERY` **0**
again (recovery B still 0 live samples); the dominant loss was the oil `USOILm`
ADX ≥ 35 kill at **−$1,128 (−1.69R)**. Oil's peak MFE was only **~0.21R**, so an
early MFE-BE/trail arm would never have protected it; oil also never printed
AGAINST (CHOP + SKIP_CHOP). Across the Nov 1–28 GRID partial→trail sample
(33 winners), a −0.75R stop would have closed **0/33** — the chop gate is aimed
at the ADX-kill tail, not at the scrape cohort.

**Frozen rule (D1):** when the book is a lone `GRID_BASE`
(`recovery_legs_opened == 0`, exactly one leg) and floating P/L ≤
**−0.75 × stored entry `risk_amount`**, market-close the BASE with exit tag
**`GRID_CHOP_LOSS_075R`**. Recovery books never reach the gate; their existing
fuses are unchanged. Precedence: the ADX ≥ 35 full kill is evaluated first, so
`GRID_KILL_ADX35` wins if both are true; otherwise D1, then the existing VWAP
partial / trail path. If the stored `risk_amount` is missing, D1 skips with a
throttled log — risk is never inferred from price/ATR.

**Config:** `CHOP_LOSS_GATE_ENABLED = True`, `CHOP_LOSS_GATE_R = 0.75`.
Startup proof extended to `… | CHOP_LOSS=0.75R`.

**Tests:** `test_smart_recovery_v1.py` gains 7 D1 cases (fire at −0.75R, no fire
at −0.74R, no fire with a recovery leg, flag off, missing risk safe, ADX-kill
precedence, VWAP-partial unchanged) — **29/29** with the existing 22;
`test_grid_recovery.py` **14/14**; `py_compile` clean.

**Non-goals:** D2 early MFE BE/trail arm, D3 non-consecutive M15 AGAINST,
D4 mixed-book ADX exception, multi_pair / Super. v1.2 remains P2.11 design-only.

**Pre-D1 rollback ref:** `e72a922`. Design freeze:
`cab/docs/d1_chop_loss_gate_design_freeze.md`.


---

## [v2.1.9] docs — Nov 30–Dec 5 D1 measurement + recovery case-log discipline (5 Dec 2026)

**Classification:** Documentation / observation. **No code.**

- Measurement doc `cab/docs/week_Nov30_Dec5_v11_d1_measurement.md`: ~18 closes,
  ~+$1,504; 3 D1 fires (EUR #2315165398 ≈ −$640 w/ 10018 delay, USOIL
  #2332720174 −0.76R/−$521.64, ETH #2337778705 −0.76R/−$523.47); scrape
  dominant; AUDNZD first MIXED ~flat (GRID_BE_RECOVERY, n=1); BTC H1_STRUCT
  +$575 outlier (non-evidence); ADX≥35 kills 0.
- New `cab/docs/recovery_case_log.md`: recovery/adverse cases only (oil pre-D1
  −1.69R, EUR/USOIL/ETH D1 fires, AUDNZD first MIXED), calibration status
  per case.
- `smart_recovery_v1_2_design_notes.md` reframed: design lab — not live; USP
  frozen; recovery = max repair, separate lab; MC study pointer (no S1–S4
  lock this cycle).
- `next_week_plan_standalone.md`, `session_handoff.md`, `todo_ledger` updated
  for v1.1 + D1 measurement continues.
- v1.2 MC research archived under `cab/research/v12_mc/`; operator continues
  recovery as calibrated case lab, not expectancy rewrite.

## [v2.2.0] — 2026-12-13 P0 robustness: broker airbag SL, restart loop, news entry block

**Classification:** robustness / ops (CAB only). **No change to the entry
signal, D1 threshold, VWAP partial / trail, recovery triggers (AGAINST logic,
CHOP/AGAINST/WITH), sizing, `BASE_RISK_FRAC`, ADX thresholds, retired universe
or `ENABLE_CONTINUATION`.** Zero edits under `cab_multi_pair/`.

**Driver:** USOILm `#2403116394` stayed open ~35 h with no runner (PC / process
gap) and closed green by luck (+$845) because the Grid order carried `sl = 0.0`.
Case: `docs/recovery_case_log.md` Case 6.

### Added
- **Grid broker airbag SL (`config.GRID_BROKER_SL_R = 2.5`):** every Grid BASE
  and every recovery leg (B / C, legacy GRID_ADDON) now sends
  `sl = entry ± 2.5 × (ATR_MULT_SL × H4 ATR)`, the same risk leg used for BASE
  sizing and `risk_amount`. Log line:
  `[GRID BROKER_SL] {sym} side=… entry=… sl=… R_mult=2.5 airbag=1`.
  Airbag only — it must stay deeper than D1 (−0.75R) and the recovery band
  (0.4R step); see `docs/grid_broker_sl_airbag.md`.
- **Restart loop (`start_bot.bat`):** runs `python main.py` forever, appends an
  ISO timestamp + exit code to `cab_restart.log`, sleeps 10 s, restarts; after
  3 rapid exits (a crash loop) it sleeps 60 s once. Single-instance guard is
  not practical in batch — operator rule: one console only. Strategy code
  untouched.
- **News entry block (`config.NEWS_BLOCK_ENABLED = True`,
  `NEWS_BLOCK_PAD_MIN = 45`):** a list of UTC `(start, end)` windows; inside a
  window ± pad no NEW entry is sent (`[NEWS_BLOCK] {sym} skip`), on Grid and Inv
  entry paths. Open positions are **not** flattened — open risk into news
  remains, honest scope. Seed list is this week's tier-1 events (FOMC, EIA).
- `main.py` POLICY line extends to `… | CHOP_LOSS=0.75R | BROKER_SL=2.5R airbag | NEWS_BLOCK=on`.
- Inv is unchanged: its entry SL already equals its own risk distance
  (`ATR_MULT_SL × H4 ATR`), so there is no missing-SL hole there. Grid-only
  airbag this pass.

### Tests
- `test_smart_recovery_v1.py` **33/33** (4 new: BASE airbag at 2.5R, recovery-B
  airbag, news skips entries only, window pad/bounds).
- `test_grid_recovery.py` **17/17** (3 new: BASE airbag, addon airbag, news
  block; config invariants now pin `GRID_BROKER_SL_R >= 2.5`).
- `py_compile` clean on `config.py`, `strat_grid.py`, `strat_inversion.py`,
  `main.py`.

### Non-goals
- Opposite-B / range / zone recovery, v1.2 live work.
- Tightening the broker SL to D1 level.
- News flatten of open trades.
- `cab_multi_pair/`, VPS, expectancy claims from this pass.

## [observation] - 2026-12-19 (P0 measurement week Dec 14–19 — docs only, no code)

### Scope
- `cab/docs/` only. Zero edits under `cab_multi_pair/`, `cab/Super`, any `.py`,
  trading constants, or tests. Backups of pre-edit docs in
  `cab/docs/_backups/2026-12-19_week_close/`.
- New measurement doc: `cab/docs/week_Dec14_19_p0_measurement.md`.
- Updated: `cab/docs/next_week_plan_standalone.md` (phase continues),
  `cab/docs/session_handoff.md` (19 Dec). Light touch:
  `cab/docs/recovery_case_log.md` (no new adverse cases).

### Statement-authoritative results (account 262924445,
`ReportHistory-262924445`, stamp ~2026.12.19 10:05)
- Window: close-time in `[2026-12-14, 2026-12-20)`.
- Closed lifecycles: **n=12, net +$1,907.97, 12W / 0L**.
- Dominant path: lone-BASE partial → trail; statement Positions row is the
  lifecycle total (log `HARVESTED` lines are often partial-only).
- By symbol (approx): EUR +$622 | XAG +$596 | BTC +$314 | USOIL +$192 | ETH +$185.
- `GRID_CHOP_LOSS_075R` **0** | `GRID_KILL_ADX35` **0** |
  `GRID_BE_RECOVERY` **0** | recovery AGAINST B **0**.
- `[GRID BROKER_SL] … R_mult=2.5 airbag=1` on new Grid entries (13 log lines);
  statement SL on 11/12 closed tickets (one early BTC export without SL — noted,
  not treated as live airbag failure).
- `[NEWS_BLOCK]` fires: **0** (rule armed, not exercised).
- No 35 h unmanaged gap this week.
- Open at log end (~19 Dec): XAG + BTC BASE with airbag at entry — excluded from
  closed net.

### Honest framing
- Scrape USP carried the week; **edge not claimed** (friendly path mix /
  full conversion).
- Airbag = offline fence only; did not act as strategy stop; did **not**
  prove recovery.
- Recovery lab still untested (CHOP / no AGAINST) — n multi-leg remains ~0
  since v1.1.
- News block armed but not combat-tested this week.

### Decision
**Next week = same stack, no strategy change.** v1.1 + D1 + P0 robustness
continues; kill/change at week close only, operator after case review.
multi_pair week summary is a separate owner pass (not included here).
