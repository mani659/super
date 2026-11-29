# Trading System Changelog (V1 & V2)

This timeline maintains a strict historical record of all code modifications, bug fixes, and architectural changes since the start of the current raw logging phase.

---

## September 22, 2026 — Pre-W10 Critical Fixes

### All Systems

- **S3 FIX — cab_entry._get_h4_atr() fail-dangerous fallback removed**
  - **Change:** _get_h4_atr() return type changed from float to Optional[float]. Returns None when KR snapshot is unavailable or atr_raw <= 0. run_cycle() blocks entry with WARNING log when atr is None.
  - **Root cause:** Real H4 ATR on XAUUSDm ≈ 8 points. Fallback of 1.0 produced sl_dist = 1.0 × 2.5 = 2.5 points → lot ≈ 0.25 at $6,500 equity (vs correct ~0.03). Any KR snapshot outage silently applied ~8x intended position size.
  - **Files:** cab_super/cab_entry.py lines 257-268 (_get_h4_atr), 535-541 (run_cycle None guard).

- **F-A3 FIX — Session taxonomy unified to ghost_sniper.get_session() canonical**
  - **Change:** shared_intelligence.py MPE session publishing and supertrend_bot._get_session() updated to match ghost_sniper.get_session() hour boundaries exactly: LONDON 8-11 UTC, NY_OVERLAP 12-15 UTC, NY_CLOSE 16-20 UTC, ASIAN all other hours. SessionTag.OFF_HOURS retained in enum but no longer published.
  - **Root cause (F-A3 Sep 9 audit):** Three different session definitions coexisted. MPE filed hour 7 as LONDON (not ASIAN), hour 12 as LONDON (not NY_OVERLAP), hours 21-23 as OFF_HOURS (category absent from ghost). Any join of ghost audit CSV session tags to KR session tags misfiled ~17% of the clock — directly corrupting per-session attribution including H22 analysis.
  - **Files:** core/shared_intelligence.py lines 113-121 (session block). core/supertrend_bot.py lines 588-600 (_get_session method).

### Audit Findings Registered for Phase C

The following findings from the Sep 22 2026 independent audit are registered but not fixed pre-W10. See todo_tracker.md Phase C items: S1 (intra-bar facts), S2 (Layer 3 inert), S4 (staleness guard), S6 (circuit breaker), S7 (four sizing implementations), S8 (shadow overwrite), ATR SMA vs Wilder mismatch.

---

## September 9, 2026 — Research Control Audit & Supplement Integration

### All Systems (Documentation Only — No Code Changes)

- **GHOST_SNIPER_RESEARCH_CONTROL_AUDIT.md produced**
  - Full source-level evidence control audit of the Ghost Sniper system.
  - Key verified findings:
    - Magic 201 fires as pure shadow (VIRTUAL_FILL, no MT5 order). Zero audit CSV rows from 201 confirmed by code path — is_shadow=True causes early return before log_event() is called.
    - Magic 202 is the only real entry. Gate 202 evaluates ADX at trigger time (fresh read), not arm time.
    - `_get_h4_direction()` is a 12-hour close-to-close slope proxy, not a structural trend classifier. Three intermediate H4 bars are ignored.
    - W4→W6 inversions classified MIXED/CONFOUNDED (SL width change + MPE non-functionality during W4). W6→W7 H4 inversion classified LIKELY MARKET-STATE EFFECT (architecture identical between weeks).
    - KR Layer 2 and Layer 3 hard blocks confirmed bypassed (RAW_LOGGING_MODE=True). All fill data collected with these bypassed.
    - `[OOB]` in log lines confirmed: broker-side failsafe TP at 2R anchored. Does NOT mean TP was hit.
    - `latency_ms` measures start-of-send_order() to Phase-1-fill only. Phase 2 (SLTP anchor) not included.
    - Adaptive threshold `tf_conv_fire` confirmed dead — leg 203 removed but threshold still computed. No consumer.

- **CONTROL_SESSION_AUDIT_SUPPLEMENT_SEP9.md received and integrated**
  - Independent second-pass audit. Six new findings (F-A1 through F-A6) added to findings registry.
  - F-A1: Adaptive ADX gate likely inert (static thresholds appear operational based on fill distribution).
  - F-A2 (CRITICAL): h4_direction_at_arm in fill rows is fill-time H4, not arm-time. B1b trigger must be recomputed from ARMED rows.
  - F-A3 (CRITICAL): Three session definitions coexist. get_session() standardised as canonical. H22 gate cannot be wired until permutation re-run under get_session() hours.
  - F-A4: BE-lock 0.5R→1.0R change has no clean measurement at current parameters. Two-month retrospective will produce first measurement.
  - F-A5: MDP documentation error corrected — 204 does not share 202's trigger-time gates. Code is correct by design; description was wrong.
  - F-A6: F6 single-week drag estimate ($85, W7) noted as unreliable for magnitude. Mechanistic validation (n=34, 8pp WR drop) remains valid.
  - Cross-bot CAB drill: OSI R-guard in cab_super confirmed as most validated exit component by cross-architecture evidence. Do not modify. USOILm flagged as only symbol with cross-bot convergence (negative in all three CAB architectures W7).

- **L2 Integration Assessment completed**
  - Ghost: Phase C only — OBI at probe arming as shadow logging, after H22 session gate is live.
  - SuperTrend: Phase D only — CVD at entry to supplement tick-count volume gate.
  - CAB: Phase C only — CVD at Harvester decision point as shadow logging.
  - No L2 changes before Phase C.

- **Two-Month Retrospective Analysis scheduled for Sep 12 2026**
  - First full-period analysis covering W3–W8 (Jul 1 – Sep 12 2026).
  - Seven analysis targets: Ghost session breakdown (H22), arm-time H4 cohort (F-A2), ST symbol fit matrix (Gate 5), CAB trajectory, BE-lock cohort at current parameters (F-A4), cross-bot equity attribution, adaptive gate verification (F-A1).

See docs/GHOST_SNIPER_RESEARCH_CONTROL_AUDIT.md and
docs/CONTROL_SESSION_AUDIT_SUPPLEMENT_SEP9.md for full audit evidence.

---

## August 26, 2026 - Phase A Architecture Fix

### V1 System
- **MarketPulseEngine Data Publication Fix**
  - **Change:** Modified `core/shared_intelligence.py` to remove the 4-hour staleness block (`current_bar_time <= self._last_bar_times`) and increased the MT5 bar fetch count from 50 to 150. Added live publication logging.
  - **Impact:** Solved the critical bug where KR Layer 0 returned 98.5% `RANGING` due to NaN outputs from `atr14.rolling(50).mean()` on truncated 50-bar datasets. The pulse engine now correctly evaluates the current market state intra-bar (every 10s) instead of freezing for 4 hours after the H4 bar opens. Unblocks downstream KR consumers (CAB REAPER, ST SI score, Ghost regime gates).

---

## August 22, 2026 - Phase 2 Demo Testing (Week 6)

### V1 System
- **Ghost Cache N_LAYERS_DEFAULT Trigger**
  - **Change:** Lowered `N_LAYERS_DEFAULT` from 3 to 2 in `ghost_super/ghost_cache.py`.
  - **Impact:** Zero fires were recorded in Week 5. n=2 fires at the 2nd virtual layer (more frequent, lower conviction than n=3). This allows Gate 2 decision tracking (204 vs 202 avg_R) to accumulate the necessary 30+ fills.

- **Ghost 204 Decouple Fix**
  - **Change:** Removed `ghost_cache = None` from the 202 trigger block in `ghost_sniper.py`.
  - **Impact:** GhostCache now persists after a 202 fire, allowing 204 to accumulate deeper virtual layers on the same probe. Cache only resets when `armed = None` (full probe cycle end).

- **F6 Cross-Bot Gate Implementation**
  - **Change:** Ghost `UP_PROBE` arming is now suppressed when Knowledge Register contains an active SuperTrend `LONG` thesis on XAUUSDm.
  - **Impact:** Implemented in both `unified_runner.py` and `ghost_sniper.py`. Logs `GHOST_ARM_BLOCKED_ST_LONG`. This prevents Ghost 202 from firing structural short reversals into confirmed SuperTrend uptrends.

- **CAB Watcher Log Path Fix**
  - **Change:** `RotatingFileHandler` updated to write to `logs/cab_watcher.log` (was `cab_production_v16.3.log` in root). `extract_bot_logs.py` aligned to same path.
  - **Impact:** H5 evaluation now unblocked, allowing accurate SL distance analysis to be performed from extracted CAB logs.

- **CAB Premature Entry on Restart Fix**
  - **Change:** State file persistence added in `logs/cab_state_{symbol}.json` with a startup grace period.
  - **Impact:** Blocks cold-start re-fires and ensures clean tracking of fluid logic on restart.

- **Ghost Grid 10016 SL Rejection Eliminated**
  - **Change:** Phase 2 SL/TP anchor now computed from actual fill price (`result.price`), not pre-order tick price.
  - **Impact:** Eliminates geometric mismatches that caused 10016 rejections and downstream naked trade kill-switch terminations.

## August 16, 2026 - Terminal Hijacking Prevention

### V1 & V2 Systems
- **MT5 Reconnect Terminal Hijack Fix**
  - **Change:** Removed rogue `mt5.initialize(timeout=30000)` calls from exception handlers in `core/supertrend_bot.py`. Removed fallback pathless `mt5.initialize()` in `cab_multi_pair/connection.py`.
  - **Failure Mode:** When `mt5.initialize()` is called without specifying the explicit `path` argument, the MT5 library connects to the first available terminal on the system (e.g., `Copy` or `Copy (2)`). During a brief connection drop, the `SuperTrend` bot running under `unified_runner` used this pathless init to reconnect. It instantly connected to the standalone `CAB` terminals instead of the root terminal, executed a login with V1 credentials (474167713), forcefully added the V1 account to the CAB terminals, and began executing `SuperTrend` trades on the wrong terminals, knocking out the standalone bots.
  - **Impact:** Gateway architecture strictly enforced. The V1/V2 systems now universally rely exclusively on `MT5Gateway` for all initialization and reconnect logic, locking the bot purely to its configured `TERMINAL_PATH`.

---

### V2 System
- **Order Router Bypass (Edge Validation)**
  - **Change:** Implemented a `raw_logging_mode` flag inside `v2/execution/order_router.py`.
  - **Impact:** Entirely bypasses Global Circuit Breakers (Daily Drawdown caps) and Layer 3 Correlation Bucket limits (e.g., `GOLD_SILVER` 3.0% limit). 
  - **Reasoning:** Allows the bots to fire every generated signal unobstructed into the live market to gather pure statistical data on the mathematical edge without premature filtering.

- **MT5 Comment Truncation (Crash Prevention)**
  - **Change:** Modified `trade_manager.py` to aggressively truncate all dynamically generated trade comments (like `REAPER|Macro=TREND_AGAINST...`) to exactly `[:28]` characters.
  - **Impact:** Prevents the MT5 Python package from crashing with `(-2, 'Invalid "comment" argument')` when submitting long exit reason strings.

- **False-Positive Error Logging Cleaned**
  - **Change:** Removed the unconditional `logger.error("DEBUG_REQ: ...")` probe from `mt5_gateway.py`.
  - **Impact:** Cleans up the terminal console. Successful trades are no longer falsely flagged as errors in the terminal output.

### V1 System
- **Knowledge Register Bypass (Edge Validation)**
  - **Change:** Injected a `RAW_LOGGING_MODE = True` override directly into V1's `core/knowledge_register.py`.
  - **Impact:** Entirely disables Layer 4 (Hard Block Check) and Layer 3 (Portfolio Exposure) API restrictions (such as `CAB OSI`).
  - **Reasoning:** Parallels the V2 Order Router bypass. Ensures that V1 bots (like `ghost_sniper`) do not get blocked from taking trades due to opposite signals generated by CAB or other macro blocks, allowing for completely pure statistical data gathering.

- **Take Profit Modification Rejection (10011 Fix)**
  - **Change:** Updated `sniper_watcher.py` `_set_leg_tp()` logic. Added strict `round(x, sym_info.digits)` to both the SL and TP values before sending the modification payload.
  - **Impact:** Prevents MT5 from rejecting the order modification due to floating point inaccuracies (`bad stops`).

- **Dynamic Stops Level Fallback (Broker Compliance)**
  - **Change:** Injected a dynamic spread-based fallback (`Spread + 20 points`) inside `sniper_watcher.py`.
  - **Impact:** Protects the bot against modern brokers (like Exness) that report a `trade_stops_level` of `0`. The bot will now always construct a mathematically safe buffer from the current price, preventing illegal TP placement.

- **Watcher Console Spam Eradicated**
  - **Change:** Added a `_no_sl_warned` memory set to `sniper_watcher.py`.
  - **Impact:** The watcher will now only warn you *once* if it encounters an unmanaged/manual trade with no Stop Loss, completely eliminating the 2-second infinite console spam loop.

- **Multi-Symbol Compatibility Enabled**
  - **Change:** Stripped out the hardcoded `"XAUUSDm"` dependency inside `sniper_watcher.py`'s position tracking loops.
  - **Impact:** The watcher now dynamically inherits the symbol (`pos.symbol`) from the open trade, allowing it to correctly monitor grids across multiple different pairs simultaneously.

---

## August 3 - 5, 2026 - V2 Migration & State Management

### V2 System
- **Centralized MT5 Connection (Unified Runner)**
  - **Change:** Deprecated individual bot initialization logic and migrated the MT5 connection to a single `MT5Gateway` inside `v2_unified_runner.py`.
  - **Impact:** Fixed severe multi-threading crash loops where multiple bots attempted to invoke the MT5 terminal concurrently.

- **GhostBot V2 Translation**
  - **Change:** Successfully ported V1 `ghost_sniper` into the object-oriented `v2/bots/ghost_bot.py`.
  - **Impact:** Mapped `magic=201` as virtual shadow executions and successfully implemented the V2 architecture rules.

- **Knowledge Register (Python 3.12 Patch)**
  - **Change:** Replaced deprecated `datetime.utcnow()` and `timezone.utc` implementations with Python 3.12 compliant logic.
  - **Impact:** Unblocked the Knowledge Register state serialization across disk reloads.

- **TradeThesis Data Model Upgrade**
  - **Change:** Enforced `layer_depth` and sanitized `entry_regime` parameters across `v2.core.data_models`.
  - **Impact:** Prevented V2 Runner `Fatal error in main loop` crashes upon TradeThesis instantiation.

### V1 System
- **Grid Staleness Timeout (Grid Reset Fix)**
  - **Change:** Added a 72-hour `MAX_GRID_AGE_SECONDS` timeout and a `created_at` timestamp to Grid states in `sniper_watcher.py`.
  - **Impact:** Solved the "frozen grid" bug where a single trade failing to hit its TP would prevent the Grid tracker from ever resetting, which effectively clogged the execution queue for weeks.

---
> Document generated during Edge Validation Phase.

---

## October 3–4, 2026 — Pre-W12 behaviour changes (T1–T6)

### V1 System
- **T1 — ST DECAYING counter bar-gated (M30, timeout on 4th bar).** Previously incremented per ~30 s cycle. Files: core/supertrend_bot.py (last_decay_bar_time, df.index[-1] gate).
- **T2/T6a — KR stale-thesis reconcile + two-channel watcher rule.** Thesis removal after 2 misses (5 if read empty), mass-abort >5; watcher SYNC mismatch → KR_SYNC_NOTICE, thesis kept. Files: core/knowledge_register.py (reconcile), unified_runner.py (call-site, watcher scan).
- **T6b — CAB PROTECTOR tighten-only skip.** Restart-style state marks done + PROTECTOR_SKIPPED_ALREADY_TIGHTER instead of moving SL. Files: cab_super/cab_watcher.py (+T13 test).
- **T3 — ghost_shadow_fills.csv shadow logging + resolver.** Logging-only. **T4 — cab_immediate_exit_enabled flag** (default true = no change). **T5 — st_symbol_allowlist** (dormant, null).
- **F6 log** carries ticket/age (60 s rate limit); F6 race list() fix.
- **Switches:** Ghost 202 → false Oct 3 (shadow-only; recorded in WEEK12 plan).

---

## October 11, 2026 — Pre-W13 patch (logging/config/tests only, no trading logic)

- **P1 — retention 25 MB × 10** (unified_runner setup_logging + CAB thread handler + cab_watcher block).
- **P2 — MPE publish line INFO-first/DEBUG-after** (core/shared_intelligence.py).
- **P3 — KR_SYNC_NOTICE gate** via _kr_sync_warn_gate (virtuals silent, real ≤1/10 min; unregister path untouched).
- **P4 — block-line rate limiter** with blocked_since_last (ST_LONG/H4_DOWN/SESSION; wait/continue flow unchanged).
- **P5 — cab_watcher basicConfig moved** into _configure_logging() (run_brain only) + T14 test.
- **P6 — BUILD_FINGERPRINT, SWITCH_STATE/SWITCH_CHANGE, GHOST_FIRE_SUMMARY.**
- **P7 — extract_bot_logs --logs-dir + STALE/INCOMPLETE guard.**
- **Switches:** Ghost 201 → false Oct 11 (config backed up). 204 unchanged.
- Suites 19/14/23/14/24 passing. Report: research/pre_w13_patch_report.txt.
- Restart required via start_bot.bat (not done at handoff).

---

## October 17, 2026 — W13 close-out (documentation only; no code/config/switch changes)

- **Errata (W13-F1) — reconciliation.** W13 closed P&L **+$83.74** reconciles to the full equity change **+$45.62** (W12 close $6,326.92 → report $6,372.54) as the **Sun Oct 11 weekend crypto closes (−$35.88)** plus floating P&L (Δ open −$2.24). Earlier "gap ≈ floating P&L" wording is corrected: the gap is dominated by the weekend closes, not floating P&L. Balance identity: 83.74 − 35.88 = +47.86 = kpi Δbalance. Source: research/w13_close/partA_checks.txt (A2).
- **Errata (W13-F4) — ST loss attribution.** Retract the "ST losses were DEAD-state exits" narrative. ST own-exits are net positive; the bleed is **broker stop-outs (−$852.48 across 236 trades since Aug 17)** plus whipsaw (54.7%). Sources: research/w13_st_probe*/ SUMMARY, st_stopout_anatomy.md.
- **Drift check (W13-F7).** Against research/deployed_snapshot_2026-10-11.zip: 11 of 12 compared sources MATCH; the only difference is **extract_bot_logs.py** (working sha256 `398d2232…` vs snapshot `04a5ab4f…`; edited Oct 11 18:32 UTC after the snapshot — the P7 change). No bot-logic file drifted.
- **Retention verified effective** all week (all log families ≥ 24 h by Oct 17) — P1 confirmed.
- **Pre-registration:** H-ST-2 (ST BUY minute-in-bar) frozen — research/prereg/PREREG_H-ST-2.md; script sha256 `771709de…` (SUPERSEDED 2026-10-17 by v2 `093658fc…`, PREREG AMENDMENT 1).
- **No switch/config flips in W13.** State: 201=false, 202=false, 204=true.
- W13 actuals: close $6,372.54, closed P&L +$83.74, low $6,267.18 (Oct 13), DD −36.3%. Full: docs/WEEK13_TRADING_PLAN.md §9, MDP §4 W13-F1–F7.

---

## October 17, 2026 — W14 prep (documentation + research script only; NO bot code / config / switch / process changes)

- **R3 AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens).** (a) R3 verdict method = i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound of mean net $/trade, **seed 20261023**; weekly-block bootstrap is sensitivity only and cannot change the verdict. (b) R3 window = all trades **CLOSED** 2026-10-05 00:00 to 2026-10-23 23:59:59 UTC, weekends included. (c) R3 fallback **REPLACED**: on a fail there is **no symbol cut and no automatic switch-off** — ST keeps running on all currently enabled pairs; result recorded FAILED/PASSED per bot only. (d) R4 unchanged ($6,000 hard stop); `docs/W12_CUT_RUNBOOK.md` R4 cut procedure **not** amended (open owner question). (e) No other pre-committed rule changed. Carried to W12 plan §4, W14 plan §6, MDP, roadmap, todo_tracker, session_handoff.
- **Amended R3 numbers (through latest close 2026-10-16 20:04:44 UTC, weekends included).** CAB n=140, mean +$1.2724, i.i.d. 95% LB **−0.3184** (weekly-block +0.6431) → **FAIL**; ST n=105, mean −$1.2750, i.i.d. LB −2.3441 → **FAIL**. Reproduces the W13-F2 counts (the earlier n=140/105 already included the 12 Sun-2026-10-11 CAB closes, −$35.88); the only change is the fixed seed (was ad-hoc). Source: `research/w14_prep/r3_amended_status.md`.
- **H-ST-2 re-freeze — PREREG AMENDMENT 1.** Script re-frozen as `research/prereg/st_minute_in_bar_v2.py`; sha256 `093658fc509f59ebddcd322ffcac3a7e5cc7502d6e63e5dcf70b88fff28c4c97`, 15,610 bytes (in-sample `--selftest` PASS; cells unchanged). Changes: (i) M30 alignment check is now OFFLINE (no MetaTrader5 import / no terminal process) reading the pulled cache `research/w13_st_probe2/raw.pkl`; (ii) minimum-sample rule — verdict only if early n≥60 AND ≥6 ISO weeks, else "INSUFFICIENT SAMPLE … ; no verdict" (exit 0), single look. Previous hash `771709de…` **SUPERSEDED**. "decided by end of W14" corrected everywhere to "decided when the sample threshold is met (expected about 8 weeks; the end of W14 produces INSUFFICIENT SAMPLE by design)".
- **H-ST-3 registered (exploratory, offline).** The partial-bar volume gate (forming-bar tick_volume > 1.2 × volume_ma) causes CONTINUATION entries to occur late in the bar. Test spec in roadmap hypothesis registry; not run.

---

## October 18, 2026 — W14 docs close-out (documentation only; NO code / config / switch / process change; no restart)

- **AMENDMENT A2 (owner, 2026-10-17) recorded in all governing docs.** (a) Ghost **201 stays FALSE**; **R1 CLOSED as unreachable** — shadow collection discontinued; 202 and 201 off; 204 on; **W13-F3 CLOSED as by design** (the shadow writer is reachable only when switch `ghost_grid.201` is on — research/w14_prep/fix4_shadow_writer_rootcause.md). (b) **AMENDMENT A1(d) resolved:** the R4 cut procedure in `docs/W12_CUT_RUNBOOK.md` is **KEPT unchanged** (capital-preservation cut) — the open owner question is closed and the runbook text is not amended. (c) No other pre-committed rule changed. Recorded in `docs/WEEK12_TRADING_PLAN.md` §4 (append-only), `docs/WEEK14_TRADING_PLAN.md`, `docs/MASTER_DEVELOPMENT_PLAN.md` (v2.4), `docs/roadmap.md` (§12 R1/R4), `docs/todo_tracker.md`, `docs/session_handoff.md`; runbook amendment note in `docs/W12_CUT_RUNBOOK.md`.
- **Verified, read-only (config mtime 2026-10-10 21:57:45 UTC):** `st_symbol_allowlist = null` (dormant; key absent from config); **USTECm disabled** (absent from `symbols`); switches **unchanged** (`supertrend_enabled=true`, `cab_enabled=true`, `201=false`, `202=false`, `204=true`).
- **W13-F8 (NEW) — outage/host record.** All MT5 terminal stops G1–G3 are **clean manual closes** (EA removed → `exit code 0` → `shutdown 0`); no Kernel-Power 41, no 1074/6005–6008, no sleep, no Windows Update near any gap, no terminal64/python app errors, no Task Scheduler or Startup launcher (restart is manual). Gaps: G1 2026-10-09 21:11:52 → 10-11 07:00:38 (33.8 h), G2 10-11 07:09:05 → 20:31:21 (13.4 h), G3 10-16 22:27:16 → 10-17 09:10:02 (10.7 h), G3b 10-17 10:11:43 → restart. Several closes/reopens fall inside **Chrome Remote Desktop** sessions of the owner account; others have no remote session (actor unknown). Runner stopped 2026-10-17 10:11:43 UTC (last `Heartbeat OK` equity 6369.78); the terminal reopened afterwards without the runner relaunched; v2 shadow also stopped 10-17 17:56:20 UTC. Source: research/w14_prep/host_evidence.md, fix5_restarts.md.
- **R3-window outage exposure (computed; read-only).** Unmanaged market-open hours within the R3 window (2026-10-05 → latest close 2026-10-16 20:04:44 UTC): **crypto 47.20 h; FX/metals/indices 0.00 h** (G1 and G2 both fell wholly inside the weekend closure). Positions open at any time during an outage: **10** (all CAB, all opened 2026-10-09; the same 10 across G1 and G2; 0 for G3). Closes during outages: **G1 = 0, G2 = 2 (both broker SL)**, G3 = 0. Weekend closes in the window = 12, −$35.88 (reconciles). Verdicts **unchanged** (already FAIL by a wide margin). Source: research/w14_prep/outage_exposure.md.
- **Operating rule recorded:** closing the terminal window stops the bot (IPC loss); the runner needs an explicit relaunch after every terminal start; disconnect remote desktop — do not close the terminal or console. Added to the WEEK14 plan (daily checks + pre-Sunday-open checklist + `RESTART_TIME` placeholder) and session_handoff.
- **`docs/CLAUDE_ROLE.md` → v1.3** (stale "Open Blocking Items" removed; honesty contract, no post-hoc method choice, pre-registration discipline, stopping-rule principle, and "no validated edge to date" recorded).
- **Docs close-out report:** research/w14_prep/w14_docs_report.md. Next-week analysis pack: research/w14_pack/ (w14_pack.zip).
