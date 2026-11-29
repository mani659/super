# Algo Trading System — Master Development Plan
**Version:** v2.4
**Last Updated:** Oct 17 2026
**Account:** 474167713 · Exness-MT5Trial15
**Status:** Phase 2 Demo Testing — Week 11
**Document purpose:** Single authoritative reference combining original master plan intent, current system reality, weekly KPI history, outstanding work, and forward phase plan. Supersedes roadmap.md for planning purposes. roadmap.md remains the findings/hypothesis registry.

---

## Section 0 — System Vision and Architecture Philosophy

### 0.1 Core Vision

This system is not a fixed three-bot ensemble. It is a regime-conditional strategy portfolio where each module activates under statistically validated market conditions and stands down when those conditions are absent.

No single module is expected to be all-weather profitable. Each module is designed for a specific regime window. The system's edge comes from portfolio coverage across multiple regime states, with each component active only when its validated conditions are present. A module that has no valid conditions this week is not failing — it is behaving correctly.

Modules are not permanent fixtures. They are locked to their validated operating windows, retired if their conditions become structurally unfavorable across multiple market regimes, or supplemented by new modules when the data identifies an uncovered regime opportunity.

**The meta-system's job is regime detection and module activation, not making any individual strategy work in conditions it was never designed for.**

### 0.2 Module Portfolio Framework

Each module must satisfy all of the following before activation in the live system:

1. **Statistical evidence threshold:** Positive avg P&L confirmed across 100+ fills in the module's specific activation window, tested across at least two distinct market regimes (not just one regime where conditions happened to align).

2. **Activation condition definition:** Explicit, measurable conditions under which the module arms. Logged at every entry as structured fields in the audit CSV. Conditions must be verifiable from logged data alone — no qualitative judgment at runtime.

3. **Isolation validation:** Shadow mode for minimum 2 weeks before any live capital. One new module at a time. No two modules in shadow validation simultaneously.

4. **Architectural compatibility:** New modules wire to the existing MT5Gateway, KnowledgeRegister, and MarketPulseEngine without modifying those shared components. Each module gets its own magic number. Exit management handled by its own watcher or an extended existing watcher — never sharing exit logic with another module.

5. **Concurrent activation rule:** When two or more modules have valid activation conditions simultaneously on the same symbol and same direction, the combined position is subject to the KR Layer 3 correlation bucket ceiling. During Phase B (RAW_LOGGING_MODE=True), concurrent activations are logged but not blocked. When RAW_LOGGING_MODE is set to False in Phase C, the hard block activates automatically — no code change required. Until then, the daily circuit breaker and per-symbol position caps (max_positions=1 per symbol per bot) are the primary concurrent activation controls.

6. **Opposing direction rule:** Two modules firing in opposite directions on the same symbol at the same time is legitimate regime-complementarity behavior (SuperTrend LONG + Ghost 202 SELL on XAUUSDm is the designed use case). This is not a conflict — it is the system working as intended. The F6 gate (block Ghost UP_PROBE when ST holds confirmed LONG) is the one exception where cross-bot coordination overrides this rule, and it is backed by data (n=34, 8pp WR drop).

7. **Session taxonomy is a single canonical definition.** `ghost_sniper.get_session()` is the authoritative source. All session labels in audit CSVs, KR snapshots, and bot log files must use the same hour boundaries: LONDON 08-11 UTC, NY_OVERLAP 12-15 UTC, NY_CLOSE 16-20 UTC, ASIAN all other hours. `SessionTag.OFF_HOURS` is deprecated — do not publish or use.

### 0.3 Current Module Registry

| Module | Magic(s) | Activation Window | Regime | TF | Status |
|--------|----------|-------------------|--------|----|--------|
| SuperTrend | 101234, 201567, 301890, 401213, 402213-408213 | ADX>55 trending, K-Means factor active | TRENDING | M30 | ✅ Active — 4 positive weeks, Gate 3 ST passed |
| Ghost 202 SELL | 202 | H4=UP, ATR>floor, UP_PROBE retrace | RANGING / TRENDING_DOWN | M1 | Off — shadow-only since Oct 3 2026 (R1 re-entry bar in W12 plan) |
| Ghost 204 | 204 | nth virtual layer exhaustion, same conditions as 202 | RANGING | M1 virtual | ⚠️ Active — Gate 2: 3 all-time fires (27-week project at ~1/week). Reconsider criteria after Gate 5 lock. |
| CAB Watcher | 999555 | H4 two-bar inversion, EMA50 aligned (H14 pending), not London Open | H4 exhaustion / reversal | H4 | ⚠️ Active — H14 logging pending |
| Ghost BUY (DOWN_PROBE) | 202 or new magic TBD | H4=DOWN, ATR>floor, DOWN_PROBE retrace | TRENDING_UP exhaustion | M1 | 🔵 Research — monitoring F15 block count |

**Active Building Pipeline (Sep 12 2026)**

The following are concrete builds in progress, not hypotheses:

| Build | Bot | What it produces | Data target | Status |
|---|---|---|---|---|
| Win/loss classifier | SuperTrend | Entry quality gate from K-Means features | n≥80/symbol on XAUUSDm+BTCUSDm | Logging active W9 |
| Entry quality logging | CAB | h4_bar_position, m15_aligned, nearest_swing | n≥50 entries | Logging active W9 |
| M1 retrace quality | Ghost | committed_reversal_bars, body_ratio | n≥100 triggers | Logging active W9 |
| NY_OVERLAP session gate | Ghost | Remove worst session (-$0.685/tr) | W9 confirmation | ✅ IMPLEMENTED W10 |
| IMMEDIATE_EXIT rule | CAB | Kill thesis-not-confirmed trades at -0.2R | Live W9 | Deployed |
| Simplified REAPER | CAB | H4-structure-based loss exit | Live W9 | Deployed |

### 0.4 Candidate Module Pipeline

Modules in this section are under active research. They are NOT in shadow validation and NOT approved for build. A module moves from this section to shadow validation only when it satisfies the evidence threshold in Section 0.2. n=6 observations do not constitute a candidate — they constitute a registered hypothesis.

**Observed Pattern M4 — Trend Exhaustion Reversal (H4 timeframe)**
Observation: TRENDING_DOWN+H4_UP produces 66.7% WR at +$2.27/trade in Ghost data (n=6, theoretically grounded but statistically meaningless — minimum n=50 per regime combination required before any module build decision). Ghost 202 captures this incidentally but is not optimized for it — M1 probe detection and 0.35×ATR SL is wrong architecture for a structural H4 reversal setup.
Status: OBSERVATION ONLY. Not a candidate module. Not in shadow validation. The n=6 sample must not be used to justify build decisions or weight allocations in any scoring system.
Research required before upgrade to candidate: 50+ CAB entry events with M4 conditions logged alongside outcomes. If n≥50 shows consistent positive expectancy across two different regimes, upgrade to Candidate Module status at that time.
Register as: H19

**Observed Pattern M5 — London Open Range-Break Fade**
Observation: London Open is structurally negative across all three parallel CAB systems and Ghost data. All current modules gate it (or will gate it). No module has validated positive expectancy specifically during London Open.
Important caveat: the observation that London Open is negative for all existing modules does NOT confirm that a fade strategy would work there. It confirms that existing strategies (trend-following, mean-reversion from M1 probes, H4 inversions) perform poorly in that window. A dedicated fade module would need to be validated independently from first principles — the negative performance of other modules is necessary context but not sufficient evidence.
Hypothesis: London Open produces a predictable stop-hunt pattern above/below the Asian session range before reversing back into the range. A fade entry on the London Open spike with a structural SL above the spike high (for SELL) or below spike low (for BUY) and a target of Asian range midpoint could produce positive expectancy in the window where all other modules are silent.
Activation window: 07:00-10:00 UTC, price breaks above Asian session high or below Asian session low by 1×H1 ATR, fade the break with structural SL.
Research required: log Asian session range (high/low) and London Open price action for 4+ weeks. Identify break-and-reverse events. No code changes — pure data observation first.
Register as: H20

### 0.5 Multi-Timeframe Coverage and the M5 Research Agenda

**Current timeframe coverage:**

| Timeframe | Role | Module Using It |
|-----------|------|------------------|
| M1 | Ghost probe detection, conviction momentum | Ghost Grid |
| M15 | SuperTrend regime engine, ATR buffer | SuperTrend, MarketPulseEngine |
| M30 | SuperTrend entry signal, K-Means factor | SuperTrend |
| H1 | Structural breach reference (cab_multi_pair) | Research only |
| H4 | CAB entry signal, regime classification (MPE) | CAB, MarketPulseEngine |

**M5 gap and research proposal:**

M5 sits between M1 (noise-level, Ghost probe) and M15 (regime context). It covers the 5-35 minute window — the exact timeframe where the initial price reaction to a CAB H4 inversion entry would be visible before it completes or fails on M15.

When CAB fires an H4 inversion entry, the following M5 data exists but is not currently logged:
  - M5 close direction at entry bar (confirming or opposing)
  - M5 ATR at entry (local volatility context)
  - M5 body/range ratio at entry (momentum quality)
  - M5 trend direction (3-bar slope) at entry
  - Whether M5 shows a completed micro-pattern aligning with H4 inversion

**Research objective:** Determine whether M5 structure at the moment of CAB H4 inversion entry predicts trade outcome. If M5 is already moving in the inversion direction at entry, does the trade perform better than when M5 is still moving against the entry direction?

**Potential applications if M5 pattern is predictive:**
  1. CAB entry quality gate: only fire H4 inversion when M5 structure is already showing micro-alignment. This filters premature entries where H4 has inverted but M5 has not confirmed.
  2. Ghost Grid pre-arming: if M5 shows a developing exhaustion pattern ahead of a CAB H4 inversion, Ghost can arm a probe in the same direction before the H4 signal completes. This is earlier entry with smaller SL on the same thesis.
  3. New magic number: if M5 pre-arming proves distinct enough from both Ghost 202 and CAB entries, it warrants its own magic number and dedicated watcher personality — not a modification of either existing module.

**Implementation of M5 logging (data collection only, no gate):**

Add the following fields to cab_watcher.log at every ENTRY event (logged by cab_watcher.py manage_fluid_logic when a new position is detected with no prior context):

  m5_close_direction:  "UP" / "DOWN" — last closed M5 bar
  m5_atr:              M5 ATR(14) at entry time
  m5_body_ratio:       last M5 bar body / range ratio (0-1)
  m5_bars_in_direction: count of consecutive M5 bars in same direction as H4 inversion entry

These four fields require one M5 data fetch at the moment cab_watcher.py first detects a new cab_managed position. The data fetch adds approximately 50ms per detected entry and has zero impact on exit management, position sizing, or any other running logic.

Data collection target: 50+ CAB entries with M5 fields logged across at least two different market regimes before any pattern analysis. Do not analyze until n≥50.
Register as: H21

**The M5 data is the missing link between H4 structure and M1 execution. If predictive patterns exist at this timeframe during H4 inversion events, they unlock three capabilities: better CAB entry timing, Ghost pre-arming for inversion events, and potentially a new module operating in the M5-H4 cross-timeframe window that no current module covers.**

---

## Section 1 — Original Plan vs Current Reality

### 1.1 Original Phase Timeline (from AlgoTrading_MasterPlan.docx)

| Phase | Original Duration | Original Deliverable | Original Gate |
|-------|------------------|---------------------|---------------|
| Phase 1 | 1 week | Individual enrichment + watchdog | All enrichments running without crashes |
| Phase 2 | 2 weeks min | Individual conviction data | All three bots pass conviction gate |
| Phase 3 | 1 week | Cross-validation, regime complementarity | Four Phase 3 decision gates cleared |
| Phase 4 | 2–3 weeks build + 2 weeks demo | Unified architecture | Matches/exceeds combined individual performance |
| Live | 2 weeks micro-lot per bot | Sequential live deployment | Positive expectancy on live execution costs |
| Total estimate | 10–12 weeks | — | — |

### 1.2 Actual Timeline (what happened)

| Phase | Actual Duration | What Was Delivered | Status |
|-------|----------------|-------------------|--------|
| Phase 1 equivalent | April–July 2026 (~12 weeks) | Unified architecture FIRST (inverted from plan), then July fix batch for Tier 0 bugs | Partially complete — enrichment items done but some original spec items missing |
| Phase 2 | July 2026 – present (~7 weeks) | W1–W6 demo data collection with progressive bug discovery and fixes | IN PROGRESS |
| Phase 3 | Not started | — | NOT STARTED |
| Phase 4 | Built first (inverted) | One process, one gateway, 5 daemon threads, KR architecture | BUILT but KR Layer 0 non-functional |
| Total elapsed | ~20 weeks | — | ~8–10 weeks over original estimate |

The unified architecture was built before individual validation (inverted from the plan), and foundational bugs (TP broken for 5 weeks, CAB single-symbol for months, ADX 14x inflation) were not discovered until clean data was available. Extra time was not wasted — it was used to discover failures that would have invalidated live deployment.

### 1.3 Original Plan Items — Implementation Audit

[CONFIRMED OPERATIONAL — Aug 31 2026] core/shared_intelligence.py: MarketPulseEngine confirmed publishing live data. W6 audit CSV shows 140 distinct ADX values ranging 7.09–38.95 and live regime labels (RANGING/TRENDING_DOWN/TRENDING_UP) — proving per-tick computation is running correctly. MPE logs at INFO level which routes to file only (not grep-visible in WARNING-threshold console output). No code change required.

[CONFIRMED — No issue] Ghost Cache 204 wiring: correctly wired in unified_runner.py ghost_hunter_thread (lines 565, 575).

[CONFIRMED — No issue] F6 gate: present in both unified_runner.py ghost_hunter_thread and ghost_sniper.py run_hunter().

[CONFIRMED — No issue] RAW_LOGGING_MODE = True: confirmed in knowledge_register.py line 10.

[CONFIRMED — No issue] cab_watcher.log path: RotatingFileHandler correctly uses logs/cab_watcher.log in cab_watcher.py.

#### DONE

| Item | Priority | Status | Note |
|------|----------|--------|------|
| ST MQL5 Watchdog | CRITICAL | ✅ Done | Replaced by UnifiedFailover.mq5 |
| CAB SI Score (simplified) | CRITICAL | ✅ Done | Replaced by KR and CAB's fluid logic |
| CAB Continuous Management | HIGH | ✅ Done | Implemented via CAB manage_fluid_logic |
| Ghost Grid Grid-State Watcher | CRITICAL | ✅ Done | Watcher acts on combined ghost cache state |
| Ghost Grid Grid Take-Profit | CRITICAL | ✅ Done | Personality TP implemented |
| Ghost Grid Hard Grid Stop | CRITICAL | ✅ Done | Implemented in GridState staleness and SL |
| MarketPulseEngine Fix (Phase A) | CRITICAL | ✅ Done | H4 data fetch and staleness bug fixed |
| ST R-Multiple Tracking | HIGH | ✅ Done | Implemented in _record_closed_trade() in supertrend_bot.py v2.3 |

#### PARTIAL

| Item | Priority | Status | Note |
|------|----------|--------|------|
| ST Equity Curve Filter | CRITICAL | ⚠️ Partial | Replaced by global circuit breaker |
| ST Conviction Score | HIGH | ⚠️ Partial | Replaced by ST's own logic, not full ADX*momentum |
| ST Incubation Adjustment | MEDIUM | ⚠️ Partial | incubation_bars_trending managed in states |
| ST Multi-TF ATR | MEDIUM | ⚠️ Partial | H4 and M15 regime engine in use |
| CAB Partial Close Harvester | HIGH | ⚠️ Partial | Implemented but regime locks removed |
| CAB Session Awareness | HIGH | ✅ Done | Asian session block implemented in cab_entry.py blocked_hours_utc and REAPER suppression in cab_watcher.py REAPER_ASIAN_SUPPRESS_HOURS |
| Ghost Grid Exhaustion Detection Gate | HIGH | ⚠️ Partial | Regime gate implemented, fully blocking UNKNOWN |

#### NOT DONE

| Item | Priority | Status | Note |
|------|----------|--------|------|
| CAB ER (Efficiency Ratio) | MEDIUM | ❌ Not done | Not integrated into REAPER yet |
| CAB Conviction Score | MEDIUM | ❌ Not done | Needs explicit logging |
| Ghost Grid Probe Significance Filter | HIGH | ❌ Not done | Not built |
| Ghost Grid Session Gate | MEDIUM | ✅ Done | F5 CAB London gate Sep 1 2026. H22 NY_OVERLAP Ghost gate IMPLEMENTED Sep 22 2026 (unified_runner.py + ghost_sniper.py). Logs GHOST_ARM_BLOCKED_SESSION. |
| Ghost Grid Bar-Aware Cache | MEDIUM | ❌ Not done | Not cached per bar properly yet |
| Ghost Grid ATR Position Sizing | HIGH | ❌ Not done | fixed lot 0.01, risk-based sizing not yet implemented |
| Ghost Gates (Phase B1) | NEW | ⚠️ Partial | F15 H4 Direction Gate IMPLEMENTED Aug 31. ATR floor gate is next in sequence (Week 8 target, data-dependent). |
| CAB H4 Direction Gate (Phase B2) | NEW | ❌ Not done — H9 REFUTED | H9 refuted Aug 30 2026. Gap narrowed to 7.5pp in ranging conditions. Effect regime-specific, not structural. No gate. H4 EMA50 bias filter (H14) registered as replacement hypothesis for Phase B2 consideration. |
| Intelligence-Driven Exits (Phase C) | NEW | ❌ Not done | Market Exit Score v1, Ghost ATR sizing |
| Live Deployment Sequencing (Phase D)| NEW | ❌ Not done | ST first, CAB second, Ghost third |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## Section 2 — Weekly KPI Ledger

### 2.1 KPI Table — All Weeks

| KPI | W1 Baseline | W2 | W3 | W4 | W5 | W6 Actual | W7 Actual | W8 Actual | W9 Actual | W10 Actual | W11 | W12 | W13 |
|-----|------------|----|----|----|----|-----------|-----------|-----------|-----------|-----------|-----|-----|-----|
| Account equity | $7,739.28 | n/a | ~$7,128.00 | ~$6,723.00 | $6,977.50 | $6,867.54 | $6,803.71 | $6,504.41 | $6,563.54 | $6,440.83 | $6,325.63 | $6,326.92 | ,372.54 |
| Week P&L | -$2,260.72 | n/a | ~-$872.00 | ~-$1,067.00 | +$385.78 | -$109.96 | +$35.95 | -$166.05 | +$13.58 | -$122.71 | -$115.20 | -$4.76 | +.74 |
| Cumulative drawdown | -22.6% | n/a | n/a | -32.8% | -30.2% | -31.3% | -31.9% | -35.0% | -34.4% | -35.6% | -36.7% | -36.7% | -36.3% |
| Circuit breaker trips | n/a | n/a | n/a | n/a | 0 | 0 | 0 | 0 | 0 | 0 | 0 (reads +1.92% at W11 end, process-start basis — S6 reset never called) | 0 | 0 |
| Magic 202 fills | 1,085 | n/a | 316 | 81 | 6 | 240 | 178 (168 closed) | 132 | 64 (Sep 15 only) | 367 | 19 (Mon–Wed; none closed after Sep 30 11:30 UTC) | 0 (switch off) | 0 (switch off) |
| Magic 202 win rate | 55.7% | n/a | n/a | n/a | 33.3% | 40.0% | 45.2% | 41.7% | 50.0% | 41.7% | 42.1% | n/a | n/a |
| Magic 202 avg P&L | -$0.125 | n/a | n/a | n/a | -$1.37 | -$0.43 | -$0.15 | -$0.231 | -$0.26 | -$0.33/tr | -$0.25/fill | n/a | n/a |
| Ghost LIQ_GATE_PASS | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a (gate did not exist) | 0 (gate not measurable — deployed but debug-only logging; fixed pre-W11) | pass rate est. 7–13% (E4); avg −$0.25/fill n=19; "working" trigger NOT met | Oct 9 only: PASS 11 / BLOCK 53 / FAILOPEN 0 / EXCEPTION 0; TP 11/11 M15_POOL; full-week counts lost to rotation; outcome unmeasurable (202 off); range unchanged 1.0-2.0 ATR | PASS 61 / BLOCK 431 / FAILOPEN 0 / EXCEPTION 0 (Oct 12-16); outcome unmeasurable (202 off); FIRE_201_VIRTUAL 0 |
| Magic 204 fires | 0 | n/a | n/a | n/a | 0 | 1 | 1 (3 all-time) | 1 (3 all-time) | 0 | 0 | 0 | 1 fire (+$1.60, Oct 8) | 2 fires (-.75; n=2) |
| Magic 201 shadow fills | n/a | n/a | n/a | n/a | n/a | n/a | 828 log events, 0 audit rows (pipeline broken) | pipeline broken (0 audit rows) | pipeline broken | pipeline broken | pending | 61 virtual (W12) | 0 (201 off) |
* Magic 201 shadow fills: six consecutive weeks of n/a. Root cause not yet identified — either (a) virtual fills are not being logged by the current extract_bot_logs.py script, (b) the is_shadow=True path in send_order() is not writing to sniper_v51_live_audit.csv, or (c) 201 arming conditions are never met independently of 202. Investigate at next code review session: grep "VIRTUAL_FILL" in sniper_hunter.log and confirm whether virtual fill events are being logged. W7 CONFIRMED: 828 VIRTUAL_FILL events in sniper_hunter.log, zero corresponding audit CSV rows. Virtual-fill path (is_shadow=True branch in send_order()) does not write to sniper_v51_live_audit.csv. This must be fixed before any 201-based shadow research can be conducted. The fix is a code task, not a documentation task — register in todo_tracker.md under 'Deferred / Parked Items'.
| LEG_TP_SET fires | 8 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | pending | pending | pending |
| GRID_TP fires | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | pending | pending | pending |
| GRID_STOP fires | 0 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | pending | pending | pending |
| Depth cap refused | 47,672 | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | pending | pending | pending |
| ST total closed trades| 2 | n/a | 73 | n/a | 84 | 59 | 66 | 67 | 72 | 39 | 50 | 50 | 55 |
| ST win rate | 100% | n/a | 41.1% | n/a | 52.4% | 35.6% | 42.4% | 37.3% | 45.8% | 41.0% | 36.0% | 26.0% (49 BUY/1 SELL) | 34.5% |
| ST total P&L | +$4.47 | n/a | +$119.26 | +$55.00 | +$277.31 | +$10.92 | -$29.56 | -$92.85 | +$95.36 | +$11.65 | -$8.72 | -$93.69 | -.19 |
| ST avg P&L per trade| +$2.23 | n/a | +$1.63 | n/a | +$3.30 | n/a | n/a | n/a | +$1.32 | +$0.30 | -$0.17 (derived: −$8.72/50) | -$1.87 (derived: -$93.69/50) | -.73 (derived: -.19/55) |
| ST pct_over_2h | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a (pre-fix baseline 8.7%) | NOT MEASURED (process ran pre-fix code all week; W11 is first clean measurement) | 9.8% (Sep29+; exit fix was INERT — D1, per-cycle counting) | 14.0% (trigger 20% not met; 2-6h cohort n=7, 71% WR) | not measured in close-out (W13-F5) |
| ST positive weeks | 0 | 0 | 1 | 2 | 3 | 4 | 4 (streak ended W7) | 4 (streak ended) | 5 (streak resumed) | 7 (streak continued) | 7 (streak ended W11, net −$8.72) | 7 (streak ended W11; W12 also negative) | 7 (streak ended W11) |
| CAB total closed trades| 18 | n/a | n/a | n/a | 92 | 101 | 48 | 58 | 65 | 58 | 81 | 68 | 60 |
| CAB win rate | 0.0% | n/a | n/a | n/a | 35.9% | 35.6% | 27.1% | 18.1% | 20.0% | 25.9% | 21.0% | 44.1% (BUY 36.7%, SELL 50.0%) | 45.0% (BUY 41.4%, SELL 48.4%) |
| CAB total P&L | -$1,846.79 | n/a | n/a | n/a | +$44.68 | +$229.78 | +$85.50 | -$39.41 | -$65.11 | -$18.63 | -$109.97 | +$87.33 (ex top-3: -$58.24) | +.68 |
| CAB BUY win rate | n/a | n/a | n/a | 45.2% (W4+W5) | n/a | 39.6% | 29.2% | 10.0% (collapse) | 25.8% | 25.0% | pending (direction split not extracted W11) | 36.7% | 41.4% |
| CAB SELL win rate | n/a | n/a | n/a | 27.9% (W4+W5) | n/a | 32.1% | 25.0% | 25.0% | 14.7% | 26.7% | pending (direction split not extracted W11) | 50.0% | 48.4% |
| CAB BUY/SELL gap | n/a | n/a | n/a | 17.2pp | n/a | 7.5pp | 4.2pp | 15.0pp (persistent) | 11.1pp | 1.7pp (near-parity — direction bias has closed; both directions losing equally) | pending (direction split not extracted W11) | 13.3pp SELL-better (derived) | 7.0pp SELL-better |
| CAB OSI fires % | n/a | n/a | n/a | n/a | 59.0% | n/a | n/a | n/a | n/a | n/a | pending | pending | pending |
| CAB Track B fills | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | n/a | 7 (log coverage < 1 day; not evaluable) | 38 raw / 36 unique (window); 17 decided, 41.2% WR, avg_R +0.011 | 60 fills W12 (135 since Sep 26); hypothetical P&L PENDING | 0 W13 (202 shadow writer silent since Oct 9; 61 total) |
| Gate 1 | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED | PASSED |
| Gate 2 | n/a | n/a | n/a | n/a | n/a | 1 fire | 3 all-time, avg P&L marginal | 3 all-time, 27-week project | 3 all-time, 28-week project | 3 all-time, 29-week project | 3 all-time, 30-week project (204: 0 fires W11) | 4 all-time (1 fire W12, +$1.60 Oct 8) | 6 all-time (2 fires W13, -.75) |
| Gate 3 ST | n/a | n/a | n/a | n/a | PASSED | PASSED | streak ended — still passed | monitoring (streak ended) | monitoring (streak resumed) | monitoring (streak continued) | monitoring (exit fix INERT W11 — D1; streak ended) | monitoring (over-2h 14.0%, 20% trigger not met) | monitoring (over-2h not measured W13) |
| Gate 3 CAB | n/a | n/a | n/a | n/a | pending H9 | H9 REFUTED | no gate | no gate | no gate | no gate | no gate | no gate | no gate |
| Gate 3 Ghost | n/a | n/a | n/a | n/a | pending — see criterion | pending — see criterion | pending — see updated criterion | pending | pending | pending — liquidity gate not measurable W10 | 202 shadow-only from Oct 3 (D2); liquidity gate LIVE, pass est. 7–13%, "working" trigger NOT met | 202 off (Oct 3) + 201 off (Oct 11); 204 on | 202 off, 201 off, 204 on |
| Gate 4 | n/a | n/a | n/a | n/a | working | working | working | working | working | working | working | working | working |
| Gate 5 | n/a | n/a | n/a | n/a | accumulating | accumulating | accumulating | LOCK_CANDIDATEs: XAUUSDm + BTCUSDm | LOCK_CANDIDATEs confirmed: XAUUSDm + BTCUSDm | XAUUSDm+BTCUSDm hold (XAUUSDm 0 closes W10, BTCUSDm n=2 regression insufficient to reverse) | XAUUSDm+BTCUSDm hold (W11: no symbol hit n>=5 disable trigger) | lock ON HOLD (BTCUSDm 4 negative weeks; XAUUSDm negative W11+W12; EURGBPm flagged per D3) | lock ON HOLD (BTCUSDm 5th negative week; XAUUSDm negative W11-W13) |

* CAB direction analysis is from combined W4+W5 dataset (n=130), not W4-only.
* W11 column = Mon–Fri close-day basis (close $6,325.63). The closes-window
  Sep 26–Oct 4 reads ~$6,340.12 / −$110.49 — different window, both kept.

### 2.2 Week 6 KPI Target Row

(See W6 Target column above).
- Account equity target: >$7,100 (SuperTrend ~$200–300 expected, Ghost 202 minimal with regime gate, CAB neutral)
- Ghost 202 fills target: 80–200 (depends on Gold regime this week)
- 204 fires target: >0 (n=2 should fire if probes reach 2nd layer)
- CAB BUY/SELL gap: watch for convergence or persistence
- Week P&L target: positive, driven by SuperTrend

### 2.3 Week-on-Week Trend Analysis

**Account equity trajectory**: Week 5 broke the continuous drawdown with a positive P&L of +$385.78, indicating the recovery may be structural due to SuperTrend's confirmed positive expectancy over three weeks, combined with Ghost Grid's regime filter effectively suppressing entries during unfavorable trending conditions.

**Ghost Grid evolution**: Transitioning from 47,672 depth-cap refusals in W1 (a broken state) to functioning management in W2+. W5's 6 fills tell us the regime filter is highly effective at keeping Ghost Grid out of strong, persistent trends, avoiding the drawdown spikes seen in previous weeks.

**SuperTrend consistency signal**: Three consecutive positive weeks demonstrate stable, structural edge in SuperTrend logic. It is the primary growth engine.

**SuperTrend W6 performance alert:** Week 6 P&L was +$10.92 (59 trades, 35.6% WR) — substantially below W5 (+$277.31, 84 trades, 52.4% WR). Causes are unclear: W6 was a thinner week (59 vs 84 trades) and the XAGUSDm outlier that carried W5 did not repeat. USTECm continues to drag (W6: 16.7% WR, 1/6 trades). If Week 7 SuperTrend P&L is below +$50 on 50+ trades, a regime-shift analysis is warranted before Week 8. The four-consecutive-positive-weeks streak is intact but the magnitude is declining. Do not interpret positive-week count as confirmation of sustained edge without examining per-trade expectancy trend.

**CAB evolution**: Moving from a 0% WR in W1 (caused by a multi-symbol tracking bug) to a mixed performance in W4/W5 where outlier wins generated net positive returns despite structural direction bias (17.2pp BUY/SELL gap).

**SuperTrend W8 collapse — XAGUSDm:** W8 produced -$92.85 from 67 trades. Single driver: XAGUSDm -$79.65 in W8 alone. All-time XAGUSDm is now -$80.85 / -$2.38/tr across 34 trades. The prior F14 "positive" label for XAGUSDm is overturned. XAGUSDm is ESCALATED_WATCH. If W9 produces ≥5 closed XAGUSDm trades with net P&L < -$20, disable via config switch before W10.

**CAB BUY-side collapse W8:** BUY WR fell to 10.0% (n=30, avg -$2.75/tr). SELL was 25.0% (avg +$1.54/tr) — third consecutive week where SELL avg P&L exceeds BUY avg P&L in dollar terms. Gap magnitude is PERSISTENT but direction-unstable across weeks. H14 EMA50 logging will provide structural context. Monitor W9.

**W9 — Ghost silence explained, ST best week, H22 gate confirmed:**
Ghost produced 64 fills on Sep 15 only; F6 gate suppressed all UP_PROBE
arming Sep 16–19 while SuperTrend held a LONG thesis on XAUUSDm. [The "correct
system behavior" reading is downgraded to UNVERIFIED Oct 4 2026 — D2 shows a
stale F6 thesis can mimic this exact signature; see D2.] SuperTrend delivered its best week (+$95.36, 72
trades, 45.8% WR) with XAGUSDm reversing sharply from W8 drag to +$40.60
(+$6.77/tr, n=6) — ESCALATED_WATCH status removed. USTECm confirmed as
third consecutive negative week (28.6% WR, n=7) — disabled entering W10.
CAB BUY-side collapsed to 25.8% WR — both directions losing. H22 NY_OVERLAP
trigger confirmed (third consecutive week avg < −$0.30/tr, n≥10) — gate
implemented entering W10. W9 probe investigation confirmed all Sep 12 code
is deployed and running correctly; M5_CONTEXT absence explained by no new
CAB entries during W9; IMMEDIATE_EXIT/REAPER conditions were simply never met.

**Ghost Grid W6 deep analysis findings (Aug 31 2026):**
Full statistical analysis of 229 matched fills (W5+W6 audit CSV joined to MT5 outcomes) produced the following validated results. All 229 matched fills are UP_PROBE (SELL reversals). The audit CSV contains 240 raw fills; 11 were unmatched to MT5 outcomes because positions were still open at the time of the HTML export. All WR and P&L figures in this analysis use the 229 matched (confirmed closed) fills. The 48.4% WR for H4=UP is derived from matched outcomes and is the authoritative figure for gate design. Zero matched DOWN_PROBE fills exist in the dataset — the BUY side has not been active in the observation window.

H4 direction is the single strongest predictor: H4=UP fills produce 48.4% WR at +$0.27/trade vs H4=DOWN at 38.3% WR at -$0.79/trade (gap: 10.1pp WR, $1.06/trade P&L). This gap is structural — the Ghost 202 SELL reversal is mean reversion when H4 is UP (fading an overbought push) and directional alignment when H4 is DOWN (shorting with the trend), which is the wrong application of a mean-reversion strategy. F15 gate addresses this directly.

W4 findings scorecard vs W6 data:
- F1 ATR floor: direction held, effect size collapsed from 30pp to 1.2pp. ATR is a secondary filter after H4 direction, not primary.
- F2 NY_OVERLAP+H4_DOWN: FULLY INVERTED. Was best combo in W4 (64.5% WR), became worst in W6 (21.7% WR). Regime artifact. Retired.
- F3 Conviction monotonic: BROKEN. Non-monotonic in W6. Conv>50 still predictive (52.1% WR) but 40-50 bucket is worst (-$1.24/trade). Gate threshold revised to >50 when implemented; deferred.
- F4 ADX dead zone: INVERTED. ADX 20-25 was worst in W4, best in W6. ADX is regime-sensitive. Gate permanently retired.
- F5 London negative: HELD IN DIRECTION. Gate implemented for CAB. Ghost London gate pending Phase B1 sequencing.
- F7 NY_CLOSE+H4_UP: INVERTED. Was worst in W4, above-average in W6. Regime artifact. Gate permanently retired.
- F8 Q1 ATR high SL rate: HELD. 58.6% loss rate in Q1 ATR (vs 66.2% W4). Mechanically grounded — not regime-dependent. Basis for ATR gate.
- F15 H4 direction: NEW FINDING. Strongest predictor in dataset. Gate implemented Week 7.

Filter stack projection (theoretical — based on H4 direction filtering of the full UP_PROBE dataset; actual F15 implementation only gates DOWN_PROBE which has zero observed fills):
- F15 alone: 41% of fills remain, WR 48.4%, avg +$0.27/trade
- F15 + ATR>1.8: 21% of fills remain, WR 45.8%, avg +$0.56/trade
- F15 + ATR + Conv>50: 5% of fills remain, WR 72.7%, avg +$3.23/trade (n=11 — too thin for reliable estimation, not actionable yet)
Optimal near-term target: F15+ATR at 60 trades/week, +$0.56/trade.

NOTE: The Phase B recovery projection must distinguish between F15 (DOWN_PROBE gate, $0 current impact) and Phase B1b (UP_PROBE+H4=DOWN gate, ~$105/week impact). F15 is the correct first step as a data collection gate. Phase B1b is the actual loss reduction gate and should follow in Week 8 after F15 wiring is confirmed. The "60 trades/week at +$0.56/trade" estimate applies to the post-Phase-B1b population (UP_PROBE+H4=UP only), not to the post-F15 population which is unchanged from W6.

TRENDING_DOWN+H4_UP is the highest-value regime combination observed: 66.7% WR at +$2.27/trade (n=6). This sample is too small for statistical reliability — it is noted as theoretically grounded and consistent with the mean-reversion thesis, but must not be used to calibrate Phase C component weights. Minimum n=50 per regime combination required before weight assignment. Ghost 202 performs best when macro regime is trending down but H4 has pushed up (fading a counter-trend push back into the dominant direction). This is the strategy's theoretical sweet spot.

**Ghost Grid W7 deep analysis findings (Sep 5 2026):**
W7 produced 168 Ghost 202 fills across 3 trading days (Sep 4–5 had zero fills — F6 (ST LONG on XAUUSDm) suppressed all arming for 2 days [UNVERIFIED Oct 4 2026 — D2: a stale thesis produces the identical signature]). 165 fills were matched to MT5 closed outcomes; 13 unmatched (open at extraction time).

**Critical: H4 direction signal inverted in W7.** The W6 dominant predictor — H4=DOWN worse, H4=UP better — completely reversed:
  W6: H4=DOWN avg=-$0.82/tr | H4=UP avg=+$0.18/tr
  W7: H4=DOWN avg=+$0.27/tr | H4=UP avg=-$0.72/tr
Combined W6+W7 (n=422): H4=DOWN avg=-$0.37/tr | H4=UP avg=-$0.19/tr.
All-time (595 matched, W4–W7): H4=DOWN n=328 avg=-$0.50 | H4=UP n=267
avg=-$0.29. Neither cohort is positive expectancy all-time.
This is the same class of single-week inversion that retired F2, F4, F7.
B1b (UP_PROBE gate when H4=DOWN) is deferred — the W6 evidence basis
that justified its pre-approval has been contradicted. B1b would have
worsened W7 Ghost P&L by approximately $27.

**New signal: session dimension.** Independent verification identified
Ghost W7 session breakdown as a stronger and potentially more stable
signal than H4 direction:
  ASIAN:      n=85, avg=+$0.36/tr, P&L=+$30.26  (profitable)
  LONDON:     n=38, avg=+$0.09/tr, P&L=+$3.24   (near-flat)
  NY_CLOSE:   n=24, avg=-$0.98/tr, P&L=-$23.57  (loss)
  NY_OVERLAP: n=18, avg=-$2.32/tr, P&L=-$41.71  (worst)
NY sessions account for -$65.28 of W7 Ghost loss; ASIAN+LONDON
account for +$33.50 profit. Worst cohort: NY_OVERLAP×H4=UP×RANGING,
n=11, avg=-$2.98/tr. This is directionally consistent with the retired
F2/F7 observations (NY sessions were the problem zone in W4 too), and
session tags are not regime-conditional — making this potentially more
stable than H4 direction as a predictor. Registered as H22. Data
collection for W8+W9 before any gate evaluation.

**ATR floor update (all-time H4=UP, n=267):**
Q1 (ATR<1.33): WR=28.8%, avg=-$0.74 — mechanically grounded (F8).
Q2 (1.33–1.74): WR=49.3%, avg=+$0.01 — near-zero ceiling.
Q3 (1.74–2.47): WR=46.3%, avg=+$0.00 — flat.
Q4 (>2.47): WR=40.3%, avg=-$0.44 — negative again.
ATR gate alone cannot create positive expectancy in H4=UP fills. ATR
floor gate deferred pending W8 regime clarity.

**F6 quantified as W7's sole effective Ghost drag-reducer.** Sep 4–5
Ghost produced zero fills because F6 suppressed UP_PROBE arming while
ST held a LONG thesis on XAUUSDm (2,354 GHOST_ARM_BLOCKED_ST_LONG
events). At W7's H4=UP average (-$0.72/tr), the ~118 blocked fills
avoided approximately $85 of Ghost drag. [SUPERSEDED Oct 4 2026 — see D2;
magnitude UNVERIFIED.] F6 is currently the only
operational mechanism reducing Ghost loss. [SUPERSEDED Oct 4 2026 — see D2;
mechanism stands, magnitude UNVERIFIED.]

**F15 confirmed as effective dead code.** In 832 all-time ARMED events,
DOWN_PROBE has armed once. The GHOST_ARM_BLOCKED_H4_DOWN counter cannot
serve as a B1b readiness signal — it will never accumulate meaningfully
while market conditions remain bullish. The original monitoring rule
('count > 10 events in W7') is falsified. B1b readiness rests
exclusively on multi-week H4 direction data consistency, which W7 does
not provide.

**Sep 9 2026 — Audit supplement findings affecting trend interpretation:**

Two findings from the independent audit supplement materially affect how prior
weekly data should be read:

1. **h4_direction_at_arm in fill rows is fill-time, not arm-time (F-A2):** Every
   H4 direction cohort analysis in W6 and W7 (the basis for F15, B1b pre-approval,
   and the B1b deferral) was measured at the moment the order was sent, not the
   moment the probe was armed. A probe can track across an H4 bar close. The H4
   direction at arming and at fill can differ. The W6/W7 cohort numbers should be
   treated as fill-time approximations until the arm-time cohort is computed from
   ARMED rows. This does not invalidate the session signal (H22) because session
   boundaries are hour-scale, not minute-scale.

2. **The adaptive ADX gate may not be running (F-A1):** The 30-day distribution
   of adx_at_fill (avg 19.26, max 39.43) and conviction at fill (max 59.75) is
   consistent with static thresholds (ADX<40, conviction<60), not with an adaptive
   P70 gate that would have blocked fills with ADX 33–39. If confirmed, the
   adaptive mechanism described in the architecture has been dormant throughout the
   observation period. All fill data was collected under a static gate, which is
   actually preferable for consistent analysis — but the documented mechanism and
   the running mechanism may differ.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## Section 3 — Revised Forward Phase Plan

### 3.1 Phase A — Stabilize Foundation (Week 6, current)

**Status: ✅ COMPLETED AND CONFIRMED (Aug 31 2026)**
MPE confirmed publishing live data. See Section 2.3 for details.
- **MarketPulseEngine Fix:** Add startup verification logging in _update_symbol_timeframe() that logs first successful publish per symbol/timeframe. Add watchdog in main thread heartbeat checking KR snapshot age for XAUUSDm H4 — log WARNING if snapshot is older than 15 minutes or None. This makes the failure visible without changing the core logic.

### 3.2 Phase B — Statistical Gate Implementation (Weeks 7–10)

ONE GATE PER WEEK. Minimum one week of isolated measurement between each implementation. No stacking. One variable changes at a time.

#### GATE SEQUENCING RATIONALE
H4 direction (F15) must be implemented first because it is the dominant predictor — all other findings (ATR, conviction, session) were measured without controlling for H4 direction, which inflated their apparent effect sizes. Once F15 filters H4=DOWN fills, the remaining H4=UP population must be re-analyzed to derive correct thresholds for secondary gates. The sequence below reflects this.

#### Track B1: Ghost Grid Gates (in sequence)

1. **F15 — H4 Direction Gate** ✅ IMPLEMENTED Week 7 (Sep 1 2026)
   - Blocks DOWN_PROBE arming when H4 structural direction is DOWN
   - Logs: GHOST_ARM_BLOCKED_H4_DOWN
   - Evidence: n=229, H4=UP 48.4% WR vs H4=DOWN 38.3% WR, 10.1pp gap
   - Test: T20 added, 20/20 passing
   - Measurement: one full week of isolated data required before next gate
   - W7 outcome: GHOST_ARM_BLOCKED_H4_DOWN count = 0. Gate wiring confirmed
     in code but condition never reached (DOWN_PROBE armed once in 832
     all-time events). Zero fires is expected, not a wiring failure.
   - IMPORTANT — F15 SCOPE: F15 gates DOWN_PROBE (BUY side) when H4=DOWN. The entire current dataset is UP_PROBE (SELL reversals) — zero DOWN_PROBE fills exist. F15 reduces current Ghost drag by $0.00. It is a PREVENTIVE gate for the future BUY side, not a current loss reduction gate. F15 is also a data collection gate: GHOST_ARM_BLOCKED_H4_DOWN events count how often DOWN_PROBE wants to arm. When DOWN_PROBE is activated at Week 11+, H4=DOWN becomes the ACTIVATION trigger (the gate inverts from blocking to enabling). This dual nature must be understood before any parameter tuning based on W7 fill counts.

1b. **Phase B1b — PERMANENTLY CLOSED Sep 12 2026**
    H4 direction signal inverted in W6, W7, and W8 under three distinct
    macro Gold regimes. All-time arm-time cohort (n=834, F-A2 resolved):
    H4=DOWN avg -$0.372/tr, H4=UP avg -$0.389/tr. Neither cohort is
    positive-expectancy. The W8 arm-time data actively contradicts the
    hypothesis (DOWN +$0.877/tr, UP -$0.156/tr in W8).
    Do not re-evaluate at any future week without a structural explanation
    for the three-regime inversion.

2. **F1 — ATR Floor Gate** ⚠️ DEFERRED — NOT Week 9, data-dependent
   - Status: W7 H4 inversion must be understood before secondary gating.
   - All-time H4=UP data (n=267): best ATR bucket (Q2, 1.33–1.74)
     reaches only avg=+$0.01/tr. ATR alone cannot create positive
     expectancy within the H4=UP population. ATR Q1 gate (<1.33)
     remains mechanically grounded (F8) but is a noise-reduction tool,
     not a profit-generation gate.
   - Implementation trigger: two consecutive weeks of W8+W9 Ghost data
     showing H4=UP fills with WR > 42% and avg > $0.00/tr (confirming
     the H4=UP population can produce positive expectancy). Only then
     derive the ATR threshold from the combined post-inversion dataset.
   - Previous threshold of 1.8 is retired — derived from W6 pooled
     data before the W7 inversion. New threshold must come from
     post-inversion data.

3. **H22-revised — NY_OVERLAP Session Gate ✅ IMPLEMENTED Week 10 (Sep 22 2026)**
   Evidence: three consecutive weeks avg P&L < −$0.30/tr, n≥10.
   Gate blocks probe arming 12:00–15:59 UTC in ghost_hunter_thread
   (unified_runner.py) and run_hunter() (ghost_sniper.py).
   Logs GHOST_ARM_BLOCKED_SESSION. Verify: check count in
   logs/unified_runner.log during 12-16 UTC window.

4. **Phase 3 Liquidity Gate ✅ IMPLEMENTED W10 (Sep 23 2026)**
   Evidence: ghost_liquidity_map_results.txt Step 3 Table D.
   Gap 1.0-2.0 ATR: n=60, WR 53.3%, avg +$0.503.
   Gate fires only when liquidity_class == REVERSAL_LIKELY AND
   pool distance gap between 1.0 and 2.0 ATR.
   New functions in ghost_sniper.py: _get_liquidity_gap(),
   _evaluate_liquidity_gate(), _get_m15_liquidity_target().
   Dynamic M15 TP: nearest M15 swing low below entry set as
   broker-side TP instead of fixed fluid TP.
   Tests: T22 BLOCK + T23 PASS added, 23/23 passing.
   Monitor W11: GHOST_LIQ_GATE_PASS count and avg_pnl.

5. **Conviction Gate** DEFERRED to Phase C
   - F3 is non-monotonic in W6. Conv>50 is directionally valid (52.1% WR) but conv 40-50 is WORSE than <40. Gate threshold of >40 is unreliable. Conviction metric needs regime-conditional interpretation before it becomes a reliable gate.
   - Action: collect Conv>50 fills across W7-W8. Requires n≥80 in the Conv>50 bucket before evaluating as a gate.

PERMANENTLY RETIRED (do not re-evaluate):
- F2 (NY_OVERLAP+H4_DOWN): Inverted completely W4→W6. Regime artifact.
- F4 (ADX 20-25 dead zone): Inverted completely W4→W6. Regime artifact.
- F7 (NY_CLOSE+H4_UP): Inverted completely W4→W6. Regime artifact.

#### Track B2: CAB Gates

1. **F5 — London Open Gate (CAB)** ✅ IMPLEMENTED Week 7 (Sep 1 2026)
   - Blocks CAB entries 07:00-11:59 UTC
   - Evidence: LONDON negative across all 3 parallel CAB systems (standalone cab n=259, cab_multi_pair negative, cab_super F5). Cross-system confirmation cleared single-system n=170 threshold.
   - Implementation: blocked_hours_utc extended to (0,1,2,3,4,5,6,7,8,9,10,11)
   - Test: T19 added, 19/19 passing
   - Entry gate only — open positions managed normally during London

2. **H14 — H4 EMA50 Bias Filter** PLANNED Phase B2 (Week 9+)
   - Description: Block bearish CAB inversions when price > H4 EMA50; block bullish inversions when price < H4 EMA50
   - Source: standalone cab strat_inversion.py (confirmed in code)
   - Evidence: would have suppressed SELL trades in W4+W5 trending Gold period that drove the 27.9% SELL WR
   - Action required first: add EMA50 at entry as a logged field in cab_watcher.log for 2 weeks. No gate until data confirmed.
   - H9 CAB H4 direction gate: REFUTED Aug 30. Gap narrowed to 7.5pp in ranging week. Effect regime-specific. No gate. Archived.

3. **Track A Exit Reframe ✅ IMPLEMENTED W10 (Sep 23 2026)**
   - XAUUSDm atr_multiplier 2.5→3.5 (config.json cab_entry section).
   - Evidence: cab_sweep_results.txt Step 3 — SL_HIT cohort WR 90.7%
     avg +$21.13 is the profitable exit path. Wider SL gives trades
     room to reach PROTECTOR activation at R>=1.2.
   - WARNING: dollar risk +40% at current equity due to
     0.01 lot floor. Releases at ~$9.9k equity.
   - Tests: 19/19 passing.
   - Monitor W11: IMMEDIATE_EXIT sl_dist_r field in cab_watcher.log.

4. **Track B Order Block Shadow ACTIVE W11**
   - New file: cab_super/cab_ob_shadow.py (OrderBlockDetector +
     CABOrderBlockShadow). Shadow mode only — no real orders.
   - Magic 999666 reserved (config.json global_settings).
   - Wired into unified_runner.py cab_entry_thread (try/except
     wrapped, never affects existing CABEntryRunner).
   - Activation: 30+ virtual fills + positive avg hypothetical P&L
     confirmed by research/cab_ob_shadow_analysis.py.

#### Track B3: Ghost DOWN_PROBE (BUY side) Research

The entire matched dataset (229 fills) is UP_PROBE. Zero matched DOWN_PROBE fills exist. F15 will log GHOST_ARM_BLOCKED_H4_DOWN events showing how often DOWN_PROBE wanted to arm. After 4 weeks of F15 data:
- If GHOST_ARM_BLOCKED_H4_DOWN count > 100: BUY side has abundant opportunity. Evaluate DOWN_PROBE activation when H4=DOWN (BUY reversals fading counter-trend pushes in a downtrend — symmetric thesis to SELL side).
- If count < 30: Market has not produced DOWN_PROBE conditions. Continue monitoring. Do not activate.
BUY side evaluation: earliest Week 11, contingent on F15 block count.

### 3.3 Phase C — Adaptive Intelligence (Weeks 10–14)

Adaptive intelligence replaces binary threshold gates with continuous regime-aware scoring. The hard filter path (Phase B) has a known ceiling: F15+ATR at 60 trades/week, approximately +$0.56/trade. Phase C extends this by making the system responsive to changing market conditions rather than calibrated to a specific regime.

**C1 — Entry Quality Score (Ghost)**
Replace binary arm/don't-arm with a continuous composite score:
  - H4 direction alignment weight (primary, ~40%)
  - ATR percentile weight (secondary, ~25%)
  - Regime alignment weight (TRENDING_DOWN+H4_UP = peak, ~20%)
  - Session quality weight (~15%)
Arm only when composite score exceeds threshold.
Implementation: shadow mode first (log score at every arm event, do not gate). Calibrate weights from 200+ post-F15 filtered fills. This is the same architecture as Market Exit Score, applied to entry.

**C2 — Market Exit Score v1 (all bots)**
Five-component continuous exit signal: regime alignment 30%, conviction trend 25%, ATR trajectory 20%, directional momentum 15%, opposite signal quality 10%.
MES < 0.30 for two consecutive cycles = exit regardless of R level.
Wire to CAB first (H4 timeframe = fewer spurious triggers). Validate two weeks before adding to SuperTrend.
Ghost exits: watcher already has BE-lock and personality TP. MES for Ghost targets the REAPER decision specifically.

**C3 — KR Layer 2/3 Shadow Activation**
RAW_LOGGING_MODE = True has been correct during edge validation.
Phase C begins shadow mode: log what Layer 2/3 would have blocked without actually blocking. One week shadow before activation.
Activation requires confirmed positive expectancy in at least two of three bots with gates in place.

**C4 — Gate 5 Lock (Bot-Instrument Fit Matrix)**
LOCK_CANDIDATEs confirmed Sep 12 2026: XAUUSDm and BTCUSDm. Formal lock pending W9 regression check. DISABLE_CANDIDATEs: EURUSDm, AUDNZDm, EURGBPm, USOILm. XAGUSDm: ESCALATED_WATCH — W9 outcome determines disable decision.

**C5 — Ghost ATR Position Sizing**
Replace fixed LOT_SIZE = 0.01 with risk-based sizing using the existing CAB _calculate_lot() pattern. max_lot_demo_cap = 0.01 remains. Prerequisite: Gate 3 Ghost must pass first.

**C6 — DOWN_PROBE Activation (BUY side)**
Contingent on F15 block count analysis at Week 11.
Apply symmetric H4 filter: arm DOWN_PROBE only when H4=DOWN.
Same entry quality score as SELL side, symmetric thesis.

### 3.4 Phase D — Live Deployment (Weeks 12–14)

Account recovery pre-condition: Do not begin Phase D until account equity > $7,500. Current equity $6,977. Phase B gates should recover this ground via reduced Ghost 202 drag and sustained SuperTrend positive expectancy.

1. **SuperTrend First**
   - **Go-live condition:** Gate 3 ST passed.
   - **Lot size:** Micro-lot (0.01)
   - **Monitoring period:** 2 weeks
   - **Scale condition:** Positive expectancy on live execution costs.
2. **CAB Watcher Second**
   - **Go-live condition:** Gate 3 CAB passed. CAB direction bias addressed — either H14 (EMA50 bias filter) validated from 2 weeks of logged data and confirmed positive, or BUY/SELL WR gap sustained below 5pp across two different market regimes.
   - **Lot size:** Micro-lot (0.01)
   - **Monitoring period:** 2 weeks
   - **Scale condition:** Synergy and proper regime synchronization with ST.
3. **Ghost Grid Third**
   - **Go-live condition:** Gate 3 Ghost passed, 50+ grids with stop firing < 20%.
   - **Lot size:** Micro-lot (0.01)
   - **Monitoring period:** 2 weeks
   - **Scale condition:** Expected risk parameters hold live.

### 3.5 Items Formally Removed from Plan

| Item | Reason for Deferral/Removal | Status |
|------|-----------------------------|--------|
| Controlled grid-sizing / martingale | Deferred until 50+ grids at current scale with confirmed positive avg grid P&L. | DEFERRED |
| Model divergence confluence scaling | Deferred until KR Portfolio Ledger is validated and active. | DEFERRED |
| SuperTrend continuation signals | Deferred — strips SI protection. | DEFERRED |
| V2 parallel build alignment mid-week | V2 receives validated V1 changes after confirmation, not in parallel. | DEFERRED |
| CAB Tri-vector ADX framework | Rejected — unvalidated strategy expansion, not enhancement. | REMOVED |
| Vol_Expansion_Ratio gate | Deferred — no threshold derivation from data. | DEFERRED |
| H5 CAB SL tightness hypothesis | REVISED — not removed. 97.6% of CAB losses close via OSI before reaching full 2.5×ATR SL. Original hypothesis superseded by F11. No SL parameter changes needed. | REVISED |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## Section 4 — Confirmed Findings Registry

**CONFIRMED FINDINGS (implemented or statistically validated)**

| ID | Description | Evidence | Status | Gate |
|----|-------------|----------|--------|------|
| F6 | ST LONG on XAUUSDm at Ghost 202 fire = 32.4% WR vs 40.3% baseline | n=34, W4 | IMPLEMENTED Aug 16 (mechanism stands; all "drag avoided" dollar magnitudes UNVERIFIED Oct 4 2026 — D2) | GHOST_ARM_BLOCKED_ST_LONG |
| F8 | Q1 ATR produces elevated SL hit rate (66.2% W4, 58.6% W6) | n=229 combined | CONFIRMED both weeks | Theoretical basis for ATR floor gate |
| F11 | OSI is primary CAB exit (59% of losses via OSI, 97.6% close before full SL) | n=83 losses W5 | CONFIRMED | No action — architecture working |
| F13 | SuperTrend positive expectancy 4 consecutive weeks | W3-W6 data | CONFIRMED | Gate 3 ST PASSED |
| F15 | Ghost DOWN_PROBE+H4=DOWN gate. Implemented Sep 1. F15 is a preventive gate for the future BUY side — DOWN_PROBE armed once in 832 total events; the gate fires 0 times under current market conditions. Not a current loss-reduction gate. | n=229 W5+W6 (basis); W7 confirmed gate as effective dead code — 0 fires in 178 fills | IMPLEMENTED Sep 1; ZERO FIRES W7; monitoring NOTE (Sep 9 audit): h4_direction_at_arm in fill rows is fill-time, not arm-time (F-A2). The evidence basis for F15 used fill-time H4. F15 gates DOWN_PROBE at arm time — these can differ if H4 bar closes during probe tracking. F15 has zero fires regardless, so this does not affect its current operational status, but the measurement methodology is noted. | GHOST_ARM_BLOCKED_H4_DOWN |
| F5 | LONDON session structurally negative across 3 independent CAB systems | cab n=259, cab_super n=82, cab_multi_pair negative | IMPLEMENTED Sep 1 (CAB) | blocked_hours_utc 07-11 UTC |

**FINDINGS WITH DIRECTIONAL SUPPORT (not yet gate-ready)**

| ID | Description | Evidence | Status | Next action |
|----|-------------|----------|--------|-------------|
| F1 | ATR Q1 (<1.33) mechanically grounded negative: WR=28.8%, avg=-$0.74/tr (all-time H4=UP, n=267). Best ATR bucket (Q2, 1.33–1.74) reaches only avg=+$0.01/tr. ATR alone cannot create positive expectancy in H4=UP fills. | n=267 all-time H4=UP (W4–W7) | DEFERRED — W7 H4 inversion means B1b population undefined. Re-derive threshold after 2 stable weeks. | Accumulate W8+W9 H4=UP data before threshold derivation. |
| F3 | Conviction>50 produces 52.1% WR. Non-monotonic — 40-50 bucket is worst in W6 | n=229 | PARTIALLY VALID. >50 threshold only. Not monotonic. | Collect n≥80 in Conv>50 bucket before gate |
| F5 | London Open negative for Ghost (direction held W6, not worst session) | n=23 W6 London fills | DIRECTIONALLY VALID. Ghost London gate sequenced after ATR floor. | Ghost London gate Week 9 |
| F14 | ST bot-instrument fit: BTCUSDm+XAUUSDm confirmed positive. XAGUSDm ESCALATED_WATCH (all-time -$80.85, -$2.38/tr; prior positive label overturned by W8 data). EURGBPm+USDJPYm+USOILm negative. DISABLE_CANDIDATEs: EURUSDm, AUDNZDm, EURGBPm, USOILm (3–5 consecutive negative weeks each). | n sufficient per symbol | EMERGING PATTERN → LOCK_CANDIDATEs confirmed | Gate 5 LOCK: XAUUSDm + BTCUSDm. XAGUSDm: W9 disable decision. |
| F16 | USTECm SuperTrend three consecutive negative weeks (W6 16.7% WR, W8 mixed negative, W9 28.6% WR n=7). Disable trigger met. | W6/W8/W9 data | IMPLEMENTED W10 — removed from config.json symbols | No restart required once positions close; config hot-reloads only entry decisions. |

**FINDINGS PERMANENTLY RETIRED (inverted between regimes)**

| ID | Description | Reason for retirement |
|----|-------------|----------------------|
| F2 | NY_OVERLAP+H4_DOWN best combo (W4: 64.5% WR) | INVERTED in W6: 21.7% WR. Regime artifact from W4 Gold uptrend. |
| F4 | ADX 20-25 dead zone (W4: 32.1% WR worst) | INVERTED in W6: 41.9% WR best bucket. ADX is regime-sensitive. |
| F7 | NY_CLOSE+H4_UP worst combo (W4: 27.8% WR) | INVERTED in W6: 41.2% WR above average. Regime artifact. |
| F9 | CAB SELL underperforms BUY by 17.2pp | REFUTED in ranging week: gap narrowed to 7.5pp. Regime-specific. |
| F10 | SELL losses on trending symbols | REFUTED — consequence of F9, same regime-specific root cause. |

**HYPOTHESIS REGISTRY (registered observations, not yet actionable)**

| ID | Hypothesis | Source | Required before action |
|----|-----------|--------|------------------------|
| H14 | H4 EMA50 bias filter for CAB entries | standalone cab strat_inversion.py | Log EMA50 at every CAB entry for 2 weeks. Requires n≥60 with EMA50 logged before gate evaluation. |

| H17 | Intra-ASIAN time-of-day effect (02:00-04:00 better than 00:00-01:00) | Ghost audit CSV sub-bucket | Too thin to evaluate — register for future multi-week accumulation |
| H18 | Early R-velocity (negative within 30 min) as Ghost loss predictor | Theoretical, KR computes it | Add 30-minute outcome checkpoint to audit log. Not implementable until logged. |
| H22-revised | NY_OVERLAP is worst Ghost session (avg -$0.685/tr, negative 3/3 measured weeks). Gate candidate: block 12:00–15:59 UTC. W8 = confirmation week 1. W9 confirmation required. | W9 data collection | Gate evaluation end of W9. |
| H19 | Trend Exhaustion Reversal Module (M4 candidate): H4 counter-trend push entry during TRENDING_DOWN+H4_UP window, structural SL, H4-close target. Differentiated from CAB by entering during the push rather than after inversion completes. | Ghost data TRENDING_DOWN+H4_UP 66.7% WR (n=6) | REGISTERED Aug 31 | Log M4 conditions alongside 50+ CAB entries. Compare hypothetical entry price vs CAB entry price. |
| H20 | London Open Range-Break Fade (M5 candidate): fade the London Open spike above/below Asian session range with structural SL and range midpoint target. All current modules gate London Open — this module would be active only during that window. | London Open universally negative for all current modules across 3 independent systems — uncovered regime opportunity | REGISTERED Aug 31 | Log Asian session range high/low and London Open price action for 4+ weeks. Pure observation, no code. |
| H21 | M5 structure at CAB H4 inversion entry as outcome predictor. Fields: m5_close_direction, m5_atr, m5_body_ratio, m5_bars_in_direction. If M5 micro-alignment predicts trade outcome, enables: (1) CAB entry quality gate, (2) Ghost pre-arm ahead of H4 inversion, (3) new dedicated module in M5-H4 cross-timeframe window. | REGISTERED Aug 31 | Add 4 M5 fields to cab_watcher.log at every new entry detection. Collect n≥50 before analysis. |

**AUDIT SUPPLEMENT FINDINGS — Sep 9 2026**

| ID | Description | Evidence | Status | Next action |
|----|-------------|----------|--------|-------------|
| F-A1 | Adaptive ADX gate likely inert — max adx_at_fill=39.43 and max conviction=59.75 sit just under static thresholds (40/60) | W4–W8 fill distribution | CLOSED Sep 12 2026 — adaptive gate static throughout observation | No action |
| F-A2 | h4_direction_at_arm in fill rows is fill-time, not arm-time | send_order() code review | CLOSED Sep 12 2026 — 99.7% agreement, harmlessly approximate | No action |

**PRE-W10 CRITICAL FIXES — Sep 22 2026**

| ID | Description | Evidence | Status | Gate |
|----|-------------|----------|--------|------|
| F-A3 | Session taxonomy mismatch — three definitions coexisted (ghost_sniper, MPE/KR, supertrend). H22 gate used ghost_sniper hours; KR published different hours; downstream joins silently misfiled ~17% of clock. | Sep 9 audit | FIXED Sep 22 2026 — shared_intelligence.py and supertrend_bot._get_session() aligned to ghost_sniper.get_session() canonical hours | N/A — data integrity fix |
| S3 | cab_entry._get_h4_atr() returned 1.0 on KR outage. Real H4 ATR ~8 → fallback silently produced ~8x intended lot size and 8x tighter SL. | Real H4 ATR ≈8 vs fallback 1.0 | FIXED Sep 22 2026 — Returns None; run_cycle() blocks the entry instead of proceeding with wrong sizing | N/A — fail-safe fix |

**W10 AUDIT FINDINGS — Sep 26 2026 (post-week review)**

W10-AUDIT-1 | Liquidity gate: debug-only fail-open logging |
  _get_liquidity_gap exceptions logged at DEBUG only;
  _evaluate_liquidity_gate None path logged at DEBUG only.
  367 W10 fills taken with zero gate log lines — gate ran but
  was unobservable. Fixed pre-W11: exception path now WARNING,
  fail-open path now WARNING. Gate logic and wiring confirmed
  correct; logging was the only defect.

W10-AUDIT-2 | CAB Track A: atr_multiplier not measured in W10 |
  Running process used 2.5× (baked at thread start before config
  edit took effect). config.json corrected to 3.5 pre-W11.
  W11 is first confirmed measurement of Track A wider SL.

W10-AUDIT-3 | sl_dist_r divide-by-self |
  IMMEDIATE_EXIT sl_dist_r field was abs(SL_dist)/abs(SL_dist)=1.0
  always. Fixed to sl_dist_pts = SL distance in price points.
  W11 IMMEDIATE_EXIT fires will produce meaningful width data.

W10-AUDIT-4 | H22 session signal inverted in W10 |
  ASIAN: −$0.20/tr (was +$0.36/tr in W7). LONDON: −$0.52/tr
  (was near-flat). NY_CLOSE: −$0.44/tr (less negative than prior
  weeks). All sessions negative for first time. H22 gate is
  mechanically working (0 fills in NY_OVERLAP vs 6,306 blocks)
  but the premise that blocking NY_OVERLAP restores account to
  net-positive is invalidated until liquidity gate can be properly
  observed. Do not modify H22 gate — gather W11 session data first.

W10-AUDIT-5 | CAB direction gap closed |
  BUY 25.0% WR, SELL 26.7% WR — gap 1.7pp, near-parity.
  The persistent BUY/SELL gap from prior weeks is no longer
  a pattern. Both directions losing equally suggests entry
  signal quality (H4 inversion timing) rather than directional
  bias as the primary CAB problem.

W10-AUDIT-6 | M5_CONTEXT finding (H21 early signal) |
  68% of CAB entries (28/41) had zero consecutive M5 bars in
  the entry direction at fire time — H4 inverted but M5 still
  opposing. This is a directional early signal for H21 analysis.
  n=41 insufficient to gate; continue accumulating through W11.

**W11 DEFECTS REGISTER — Oct 4 2026 (D1–D7)**

| ID | Defect | Evidence | Status |
|----|--------|----------|--------|
| D1 | ST DECAYING counter incremented every ~30 s cycle, not per M30 bar (tolerance 3 ≈ 90 s). The /3 log line proved the value loaded, not the fix. W10/W11 ST exit-fix data is VOID for the exit-duration question. | supertrend_bot.py code review; 17/21 timeouts at 61.5–71.8 min | FIXED Oct 3–4 (T1: bar-gated on M30, timeout on 4th distinct bar; earliest timeout now ~2.5 h) |
| D2 | Stale F6 thesis: ST XAUUSDm BUY ticket 2474021632 (opened Sep 30 12:29 UTC, closed 13:43 UTC at −$10.79 with no ledger EXIT row, thesis never unregistered) kept GHOST_ARM_BLOCKED_ST_LONG firing 07:49–20:57 UTC Oct 2 (641 lines) with no live XAU ST long. [INFERRED — the KR cannot be dumped from a running process.] Likely cause of earlier silences (W7 Sep 4–5, W9 Sep 16–19): those weeks' F6 "drag avoided" figures downgraded to UNVERIFIED. | 641 ARM_BLOCKED lines in retained logs; HTML close with no ledger row | FIXED (T2 reconcile + two-channel watcher rule) |
| D3 | M15 dynamic TP never applied: 20/20 W11 fills carry exactly 2.00R TP; send_order Phase 2 recomputes TP as fill ± 2R when caller TP is non-zero; sniper_watcher._set_leg_tp then moves 202 to 1.5R [by code reading; no LEG_TP SET log exists]. GHOST_TP_DECISION=M15_POOL logged a decision that was discarded. | 20/20 fills at 2.00R TP | NOT fixed (deliberate, one-variable rule); test_known_issue_m15_tp_overwritten documents it |
| D4 | trade_excursions.csv logs only watcher-closed trades. CAB runners (broker closes) are missing, so MAE/MFE stats are losers-only. | CSV vs HTML close comparison | OPEN — deferred item |
| D5 | Track B dedupe is in-memory (restart re-logs zones); 27/75 fills have no price data; activation count must use unique zones, decided fills, and two weeks of Track A measurement. | cab_ob_shadow.log (75 lines) | OPEN — deferred item (persist zone keys) |
| D6 | Ghost watcher KR cleanup used one positions_get read; an empty read (also the IPC-failure shape; gateway returns () never None) would have unregistered every Ghost thesis. | unified_runner.py code review | FIXED (two-channel confirmation) |
| D7 | CAB PROTECTOR lacked a tighten-only guard; a restart (processed_actions wiped) could move an already-trailed SL back toward entry. | cab_watcher.py code review | FIXED (T6 guard + T13 test) |

Design notes (not defects): IMMEDIATE_EXIT triggers at −0.2R of the SL, so
the XAU 3.5x SL widens the trigger distance only 40% (0.7 vs 0.5 ATR) and
scales dollar loss with the lot floor. cab_watcher uses thesis.entry_atr
(H4 ATR) where the variable is named m15_atr for PROTECTOR/LOCK_GATE/
CONT_TIGHTEN/HARVESTER_TRAIL, and falls back to M15 ATR when no thesis
exists (restart effect) — report-only, verified in Phase 3E, not changed.

**W12 FINDINGS — Oct 11 2026**

| ID | Description | Evidence | Status |
|----|-------------|----------|--------|
| W12-F1 | Ghost 202 shadow-only since Oct 3 (switch false; already recorded in WEEK12 plan). Oct 11: Ghost 201 switched off (no outcome data, #1000200 log noise). 204 stays on. Rule adopted: every switches/config flip logged in todo_tracker the same day (SWITCH_CHANGE lines exist to verify). | config switches + session log (0 FIRE_202 since Oct 5) + pre_w13_patch_report.txt Step 1 | CLOSED |
| W12-F2 | ST sell-side continuation branch dead in deployed code (tests cur_trend == -1; trend is {0,1}). 559 BUY / 24 SELL entries since Aug 17. | core/supertrend_bot.py generate_signal (probe E12) + ST log census | DEFERRED per D5 (V1 parity; enabling fires new live SELLs) |
| W12-F3 | Symbol regressions: BTCUSDm 4 negative weeks in a row; XAUUSDm negative W11+W12 (both Gate 5 LOCK_CANDIDATEs → lock ON HOLD); EURGBPm ST disable candidate 0/7 W11–W12, flagged per D3. | W12 ST closes | MONITORING; no W13 action (D3/D4) |
| W12-F4 | Log retention failure: unified_runner.log + cab_watcher.log (+ .1–.5) covered only ~17–21 h. By bytes: MPE published 42.5%, KR_SYNC_NOTICE 18.4% (all virtual #1000200), CAB R= lines ~15%, ARM_BLOCKED_SESSION ~14,000/day. Test runs wrote #888 tickets into logs/cab_watcher.log (9 lines, Oct 10 00:51). | Oct 9 rotations; w12_probe_2026-10-11.txt | FIXED Oct 11 (pre-W13 patch P1–P5; projected 26.4 → 8.9 MB/17h, ~22 d retention) |
| W12-F5 | Code drift: deployed unified_runner.py, ghost_sniper.py, knowledge_register.py, supertrend_bot.py, cab_watcher.py differed from project copies (Oct 3–4 mtimes); Oct 10 file relocations; config/ untracked in git. | pre_w13_inventory.txt fingerprints + deployed_snapshot_2026-10-11.zip | RULE ADOPTED: project copies refreshed from the deployed tree at each weekly handoff |
| W12-F6 | CAB Track A 3.5x confirmed live (Oct 9 XAUUSDm inversions, sl_dist/atr = 3.50, n=2). | cab_watcher.log Oct 9 (probe D11) | CONFIRMED LIVE |

**W13 FINDINGS — Oct 17 2026** (research / W13 close-out; documentation-only)

| ID | Description | Evidence | Status |
|----|-------------|----------|--------|
| W13-F1 | W13 closed P&L (+$83.74) reconciled to the full equity change (+$45.62, W12 close $6,326.92 → report $6,372.54). The "+$38 gap" is NOT floating P&L alone: it is the Sun Oct 11 weekend crypto closes (−$35.88, CAB) plus floating P&L (Δ open −$2.24). Balance identity holds exactly: +83.74 − 35.88 = +47.86 = kpi Δbalance. | ReportHistory-474167713.html + logs/kpi_ledger.csv (research/w13_close/partA_checks.txt A2) | CLOSED (errata in docs/system_changelog.md) |
| W13-F2 | R3 status through W13 (formal window W12–W14, ends Oct 23): CAB n=140 mean +$1.272/trade, 95% one-sided lower bound −$0.337 (i.i.d.) but +$0.643 (weekly-block); ST n=105 mean −$1.275, LB −$2.307. Neither passes as written; the CAB verdict is sensitive to the bootstrap definition (only 2 weekly blocks exist). | partA_checks.txt A3; W12 plan §4 R3 text | OPEN (formal test ends W14; bootstrap method to be fixed before verdict) |
| W13-F3 | Ghost 202 shadow writer silent since Oct 9: logs/ghost_shadow_fills.csv last row 2026-10-09 20:55:59, zero W13 rows, despite liquidity-gate PASSes (61 across Oct 12–16). 201-off did not cause this (it was already silent). Root cause unknown. | ghost_shadow_fills.csv + unified_runner.log gate counters (open_items_W13.md §C) | OPEN (code investigation; not a W13 action) |
| W13-F4 | Errata: retract previous "ST losses were DEAD-state exits" narrative. ST own-exits are net positive; the bleed is broker stop-outs (−$852.48 across 236 trades since Aug 17) plus whipsaw (54.7%). Confirmed by MFE/MAE + counterfactual replay (probe 1–3). | research/w13_st_probe*/ SUMMARY + st_stopout_anatomy.md | CLOSED (docs errata) |
| W13-F5 | ST pct_over_2h not measured in this close-out (no extract run this session; retention is now healthy so it is measurable). Trigger 20% not adjudicated for W13. | open_items_W13.md §E (log span now ≥ 24 h) | OPEN (run extract; carry to W14) |
| W13-F6 | CAB W13 +$126.68 is concentrated: ex-top-3 trades = −$3.62. The week is carried by three trades; the CAB edge is not broad-based this week. | partA_checks (HTML by-bot) | MONITORING (no action; watch W14) |
| W13-F7 | Deployed-tree drift check vs research/deployed_snapshot_2026-10-11.zip: 11 of 12 compared sources MATCH; the only drift is extract_bot_logs.py (working sha256 398d2232… vs snapshot 04a5ab4f…, edited Oct 11 18:32 UTC after snapshot). No bot-logic file drifted. | zip member hashes + working-tree sha256 | NOTED (rule from W12-F5 stands; no code change — doc-only task) |
| W13-F8 | Outage/host record. Every MT5 terminal stop G1–G3 is a **clean close** (EA removed → exit 0 → shutdown 0); no Kernel-Power 41, no 1074/6005–6008, no sleep, no Windows Update near any gap, no terminal64/python app errors, no Task Scheduler or Startup launcher (restart is **manual**). G1 2026-10-09 21:11:52 → 10-11 07:00:38 (33.8 h), G2 10-11 07:09:05 → 20:31:21 (13.4 h), G3 10-16 22:27:16 → 10-17 09:10:02 (10.7 h), G3b 10-17 10:11:43 → restart. Several closes/reopens fall inside **Chrome Remote Desktop** sessions of the owner account; others have no remote session (actor unknown). Runner stopped 2026-10-17 10:11:43 UTC (last Heartbeat OK equity 6369.78); the terminal reopened afterwards without the runner relaunched; v2 shadow also stopped 10-17 17:56:20 UTC. R3-window unmanaged market-open exposure: crypto 47.2 h, FX/metals/indices 0 h (both outages wholly inside the weekend closure) — verdicts unchanged. **Operating rule:** closing the terminal window stops the bot (IPC loss); the runner needs an explicit relaunch after every terminal start; disconnect remote desktop, do not close the terminal or console. | research/w14_prep/host_evidence.md, fix5_restarts.md, outage_exposure.md | OPEN (owner operating rule recorded; no code change) |


Ghost module status W13: 202 off, 201 off, 204 on. No part of this plan
describes 201/202 as active measurement — 201/202 appear only as shadow/off.

Findings from independent second-pass audit. All code-verified or data-consistent.
Status column uses the standard registry vocabulary.

| ID | Description | Evidence | Status | Action |
|----|-------------|----------|--------|--------|
| F-A1 | Adaptive ADX gate likely inert — static thresholds (ADX<40, conv<60) appear to be the operational gates based on 30-day fill distribution. `is_adaptive` flag in adaptive_thresholds_live.csv likely reads 0. If confirmed, Ambiguity D (self-loosening paradox) is theoretical, not operational. | 30-day log_extract: adx_at_fill max=39.43, conviction max=59.75 — both just under static thresholds. Adaptive gate would have blocked ADX 33–39 if operational. | VERIFICATION REQUIRED | Check is_adaptive at W8 extraction. If 0 → record as CONFIRMED STATIC. If 1 → design review item for W9. |
| F-A2 | h4_direction_at_arm fill rows contain fill-time H4, not arm-time. _get_h4_direction() called inside send_order() at trigger time. True arm-time H4 on ARMED rows only, not joined to outcomes. W6/W7 H4 cohort numbers that justified B1b are fill-time measurements. Gate fires at arm-time. These are different points in time. | Code-verified: send_order() calls _get_h4_direction() at lines ~539 and ~615 (inside ORDER_ERROR and ORDER_FILL_V51 paths). | VERIFIED — affects B1b trigger | Recompute W6/W7 H4 cohorts from ARMED rows before wiring B1b. Prerequisite for W9 B1b decision. |
| F-A3 | Three session definitions coexist with different UTC hour boundaries. H22 evidence uses get_session() hours. Any permutation-test backbone (A016/A018) used different hours. Gate implementation and evidence base must use the same definition. | Code-verified: three independent session definitions in ghost_sniper.py (get_session), shared_intelligence.py (MPE SessionTag), and research documentation. | VERIFIED | Standardise to get_session() for all future analysis. Re-run permutation under those hours before H22 gate is designed. |
| F-A4 | BE-lock threshold raised 0.5R→1.0R (sniper_watcher.py BE_LOCK_R=1.0) without re-measuring against clean data at new parameters. W1 cohort (n=2,458, 41.5% died before +0.5R) is the only historical measurement and was collected at BE_LOCK_R=0.5, SL=0.2×ATR — both now changed. No equivalent measurement at 1.0R/0.35×ATR exists. Highest-value unvalidated parameter in the system. | Code-verified: BE_LOCK_R=1.0 in sniper_watcher.py:151. W1 dataset documented in UNIFIED_BOT_CONTEXT.md used different parameters. | OPEN — unvalidated parameter change | Two-month retrospective: extract BE-lock cohort at current parameters. Compare fraction dying before +1.0R to W1's 41.5% dying before +0.5R. If substantially higher, parameter review needed. |
| F-A5 | MDP incorrectly states "204 fires under the same conditions as 202." Ghost Cache fires from GhostCache.update() loop before trigger check, without spread guard, without fresh brain state, using arming-time context. Architecturally different from 202. | Code-verified: GhostCache.update() in ghost_hunter_thread runs before the trigger block. No spread gate, no apply_gates() call at 204 fire time. | DOCUMENTATION ERROR — no code defect | Correct all MDP and roadmap references. 204's architecture is correct by design; only the description was wrong. |
| F-A6 | F6 single-week drag estimate ("$85 avoided in W7") is overstated. F6 suppressed arming Sep 4–5 — Ghost's worst days — but V2 without F6 earned +$63.68 on the same days. F6 is mechanistically valid (n=34, 8pp WR drop) but quantified drag reduction requires multi-week series. | Single-week measurement. V2 counterfactual partially contradicts the estimate. n=34 causal evidence remains valid. | OVERSTATED — reduce confidence on magnitude | Replace drag-estimate language across docs. Keep mechanistic validation language. |
| F-A1 | Adaptive ADX gate CONFIRMED STATIC. adaptive_thresholds_live.csv absent from deployed system. All W4–W8 fills (n=834) collected under static ADX<40, conv<60. Ambiguity D (self-loosening paradox) is theoretical, not operational. | n=834 | CLOSED Sep 12 2026 | No action |
| F-A2 | Arm-time vs fill-time H4 discrepancy harmless. 99.7% agreement across 712 matched ARMED→FILL pairs. B1b closure is not a measurement error. | n=712 | CLOSED Sep 12 2026 | No corrective action |

**W11 — measurement that was not (Oct 4 2026):** W11 closed $6,325.63
(−$115.20, −36.7% from inception). Three of five W10 changes were inert:
D1 ST exit fix counted per-cycle (pct_over_2h 9.8% is VOID for the duration
question), D2 stale F6 thesis silenced Ghost most of Oct 2 (19 fills only),
D3 M15 TP discarded by send_order Phase 2 (20/20 fills at 2.00R). CAB split
managed-exits −$331 (IE −$214 + OSI −$117) vs runners +$221 [INFERRED broker
closes] — momentum continuation, not reversal. Oct 2 12:30 UTC cohort: six IE
exits in ~1–2 min (−$73.0, one USD move, seven 12:00 UTC entries one USD bet).
Ghost silence cause = D2 (641 ARM_BLOCKED lines, no live ST long). W12
restores measurement (T1/T2/T6a/T6b) and decides R1–R4. Full W11 tables:
docs/WEEK12_TRADING_PLAN.md §8.

**W12 — first bar-gated week (Oct 11 2026):** W12 closed $6,326.92 (P&L
−$4.76, low $6,199.55 Oct 8, DD −36.7%). Ghost 202: 0 fills (switch off
since Oct 3); 201 switched off Oct 11 (no outcome data, #1000200 log noise);
204 on (1 fire +$1.60 Oct 8). ST: 50 closes, 26.0% WR, −$93.69 (49 BUY/1 SELL;
559 BUY/24 SELL entries since Aug 17 — sell-side continuation branch dead in
deployed code, deferred per D5). Over-2h 14.0% (20% trigger not met; 2–6h
cohort n=7, 71% WR). BTCUSDm 4th negative week, XAUUSDm negative W11+W12 —
Gate 5 lock ON HOLD; EURGBPm flagged per D3 (0/7 W11–W12). CAB: 68 closes,
44.1% WR, +$87.33 (BUY 36.7%, SELL 50.0%; ex top-3 −$58.24). Track A 3.5x
confirmed live (Oct 9 XAUUSDm ratio 3.50). Track B: 60 fills W12 (135 since
Sep 26), hypothetical P&L PENDING. Liquidity gate: Oct 9 only (PASS 11 /
BLOCK 53, TP 11/11 M15_POOL); full-week counts lost to rotation (see W12-F4).
Circuit breaker 0. Value this week is measurement + logging infrastructure
(D6 — no live date implied). W12 is the first week with bar-gated tolerance;
W12-vs-W11 comparisons for ST exits, CAB and F6 blocks are CONFOUNDED by the
Oct 3–4 behaviour changes (T1 bar-gate, T6b protector skip, T2/T6a reconcile)
— read them as new-regime baselines, not trend continuations. Over-2h series:
8.5% baseline, 9.6% W11 (old per-cycle counter), 14.0% W12; trigger 20% not
met, tolerance stays 3 (D4).

**W13 — first full-retention week (Oct 17 2026 close-out):** W13 closed
$6,372.54 (closed P&L +$83.74, low $6,267.18 Oct 13, DD −36.3%). Ghost 202
off, 201 off, 204 on (2 fires, −$2.75; Gate 2 now 6 all-time). ST: 55 closes,
34.5% WR, −$40.19 — BTCUSDm 5th consecutive negative week (−$22.97); XAUUSDm
negative W11–W13 (−$24.06); USOILm best (+$27.33); EURGBPm n=3 +$1.98 (first
positive week; D3 flag reviewed, stays enabled). CAB: 60 closes, 45.0% WR,
+$126.68 (BUY 41.4%/SELL 48.4%; ex-top-3 −$3.62 — the week is carried by three
trades). Track B: 0 fills W13 — the 202 shadow writer has been silent since
Oct 9 despite liquidity-gate PASSes (W13-F3). Liquidity gate Oct 12–16:
PASS 61 / BLOCK 431 / FAILOPEN 0 / EXCEPTION 0; FIRE_201_VIRTUAL 0. Circuit
breaker 0. Measurement integrity: W13 closed P&L (+$83.74) reconciles to the
full equity change (+$45.62, W12 close $6,326.92 → report $6,372.54) as the
Sun Oct 11 weekend crypto closes (−$35.88) plus floating P&L (Δ open −$2.24) —
NOT "floating P&L" alone (W13-F1 errata; balance identity 83.74 − 35.88 = +47.86
= kpi Δbalance). R4 min equity $6,267.18, room $267.18, breaker NOT triggered.
R3 through W13 (formal window ends W14): CAB n=140 mean +$1.272, 95% lower bound
−$0.337 (i.i.d.) but +$0.643 (weekly-block); ST n=105 mean −$1.275, LB −$2.307 —
neither passes; the CAB verdict is bootstrap-definition-sensitive (W13-F2). New
pre-registered H-ST-2 (ST BUY minute-in-bar 5–15 vs 15–30) frozen Oct 17
(research/prereg/PREREG_H-ST-2.md; script sha256 771709de… SUPERSEDED by v2
093658fc… per PREREG AMENDMENT 1), decided when the sample threshold is met
(expected about 8 weeks; the end of W14 produces INSUFFICIENT SAMPLE by design).
Full W13 tables: docs/WEEK13_TRADING_PLAN.md.

**AMENDMENT A1 (owner, 2026-10-17, before the W14 window opens).** R3 verdict
method: i.i.d. trade-level bootstrap, 10,000 resamples, one-sided 95% lower bound
of mean net $/trade, seed 20261023; weekly-block bootstrap is sensitivity only and
cannot change the verdict. R3 window: all trades CLOSED 2026-10-05 00:00 to
2026-10-23 23:59:59 UTC, weekends included. R3 fallback REPLACED: if no bot passes
there is NO symbol cut and NO automatic switch-off — ST keeps running on all
currently enabled pairs (no per-symbol edge is validated); the result is recorded
FAILED/PASSED per bot only. R4 unchanged ($6,000 hard stop); the W12_CUT_RUNBOOK
R4 cut procedure is NOT amended and is listed as an open owner question. No other
pre-committed rule changes. NOTE: this corrects W13-F2's open "bootstrap method to
be fixed before verdict" — the method is now fixed (seed 20261023). Amended R3
through the latest close (2026-10-16 20:04:44 UTC, weekends included): CAB n=140
mean +$1.2724 (i.i.d. LB −$0.3184; weekly-block +$0.6431) FAIL; ST n=105 mean
−$1.2750 (i.i.d. LB −$2.3441) FAIL. See research/w14_prep/r3_amended_status.md.

**AMENDMENT A2 (owner, 2026-10-17).** (a) Ghost 201 stays **FALSE**; **R1 CLOSED
as unreachable** (shadow collection discontinued); 202 and 201 off; 204 on;
**W13-F3 closed as by design** (the shadow writer is reachable only when switch
`ghost_grid.201` is on — research/w14_prep/fix4_shadow_writer_rootcause.md).
(b) AMENDMENT A1(d) resolved: the R4 cut procedure in **docs/W12_CUT_RUNBOOK.md
is KEPT unchanged** (capital-preservation cut); the A1(d) open owner question is
closed. (c) Verified state (read-only; config mtime 2026-10-10 21:57:45 UTC):
`st_symbol_allowlist = null` (dormant; key absent from config), **USTECm
disabled** (absent from `symbols`), switches **unchanged** (`supertrend_enabled=
true`, `cab_enabled=true`, `201=false`, `202=false`, `204=true`). (d) No other
pre-committed rule changed. Host/outage record for W13-F8 in the W13 findings
table above.

**HYPOTHESES REFUTED AND ARCHIVED**

| ID | Hypothesis | Refutation date | Reason |
|----|-----------|-----------------|--------|
| H9 | CAB H4 direction gate (block SELL when H4=UP) | Aug 30 2026 | Gap narrowed from 17.2pp to 7.5pp in ranging week. Regime-specific, not structural. |
| H13 | H1 structural breach as faster CAB exit than OSI | Aug 31 2026 | cab_multi_pair's H1_STRUCT_BREACH is a trailing SL label, not an active signal. Architecturally incomparable. |
| H15 | Stagnation decay: CAB trade open 24h+ at R<0.5 close on timeout | Sep 5 2026 | 0.9% of W6+W7 CAB losses qualify (1 of 115). Far below 30% threshold. No stagnation pattern exists. |
| H16 | Rollover gate for CAB entries 22:00-23:59 UTC | Sep 5 2026 | 0 CAB entries in that window across W6+W7. Gate not needed — pattern does not exist. |
| B1b | UP_PROBE gate when H4=DOWN | PERMANENTLY CLOSED Sep 12 2026 | H4 direction inverted in W6, W7, W8. No stable directional advantage all-time. |
| H22-original | "ASIAN is profitable" | REFUTED Sep 12 2026 | ASIAN avg -$0.314/tr, negative 4/5 weeks. Superseded by H22-revised (NY_OVERLAP is worst session). |

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## Section 5 — Active Task Board

### COMPLETED (Week 7, Sep 1–5 2026)

**Code changes deployed before W7:**
- [x] F15 Ghost H4 direction gate: wired in both unified_runner.py and
  ghost_sniper.py. Zero fires (DOWN_PROBE never armed). Gate is
  structurally correct — the arm condition was simply never met.
- [x] F5 CAB London Open gate: blocked_hours_utc (0..11). Zero CAB
  entries 07:00–11:59 UTC confirmed. Doc discrepancy noted: code blocks
  00:00–11:59, docs say 07:00–11:59 — correct docs, keep code as-is.

**End-of-week evaluations — outcomes:**
- [x] F15 effect: H4=DOWN avg +$0.27/tr, H4=UP avg -$0.72/tr. INVERTED
  vs W6. B1b deferred. 'Block count > 10' rule FALSIFIED and retired.
- [x] ATR threshold: all-time H4=UP Q2 ceiling only +$0.01/tr. ATR
  gate deferred — cannot produce positive expectancy without stable H4
  population.
- [x] F5 London gate (CAB): confirmed zero entries in window. ✅
- [x] H15 stagnation: 0.9% qualify. CLOSED — no pattern.
- [x] H16 rollover: 0 entries in window. CLOSED — no pattern.
- [x] 204 Gate 2: 3 all-time fires. Need 27 more.
- [x] ST Gate 5: XAUUSDm +$2.73/tr, ETHUSDm +$1.51/tr, USTECm +$1.44/tr
  positive. XAGUSDm -$6.09/tr, USOILm -$1.97/tr negative. Accumulating.
- [x] F15 block count: 0. Readiness rule retired (see B1b deferral).
- [x] B1b readiness: H4 inversion observed. B1b deferred. New criterion
  established (see Section 3.2).
- [x] H22 registered: Ghost NY session signal (see Hypothesis Registry).

### WEEK 8 (Sep 8–12 2026) — COMPLETED

**Code changes deployed entering W8:**
- [x] H21 M5 logging — cab_watcher.py manage_fluid_logic(). 29 lines
      confirmed, all fields present.
- [x] CAB IMMEDIATE_EXIT rule (cab_watcher.py): exits losing trades
      within first 2 hours when R ≤ −0.20 and no prior actions taken.
      Logs: IMMEDIATE_EXIT|R{x}|held_{n}min
- [x] CAB REAPER simplified (cab_watcher.py): removed 7-condition
      triple gate. New: R ≤ −0.50 AND last closed H4 bar against
      position direction. Bar-gated. Logs: REAPER|H4_AGAINST|R{x}
- [x] SuperTrend ENTRY_QUALITY logging (supertrend_bot.py):
      cluster_spread, cluster_consensus, er_at_entry logged at every
      entry. Stored in TradeContext and trade_history for classifier.
- [x] CAB_ENTRY_QUALITY logging (cab_entry.py): h4_bar_position,
      m15_aligned_bars, nearest_swing_atr logged at every H4 inversion.
- [x] GHOST_FIRE_QUALITY logging (ghost_sniper.py, unified_runner.py):
      committed_reversal_bars, trigger_bar_body_ratio logged at every
      Ghost trigger (before spread guard in unified_runner.py).

**W8 outcomes:**
- [x] H21 M5 logging confirmed active (29 lines, all fields present)
- [x] Audit CSV unified-mode write path confirmed (141 W8 rows)
- [x] F-A1 closed: adaptive gate static throughout W4–W8
- [x] F-A2 closed: arm-time H4 discrepancy harmless (99.7% agreement)
- [x] B1b permanently closed: three-regime inversion confirmed
- [x] H22 redefined: NY_OVERLAP worst session, ASIAN not profitable
- [x] Gate 5 LOCK_CANDIDATEs confirmed: XAUUSDm + BTCUSDm
- [x] F14 XAGUSDm overturned: -$80.85 all-time
- [x] Two-month retrospective completed: 7 targets, all produced

### WEEK 9 — Data Collection + W8 Implementation Verification

**Code changes deployed entering W9:**
- [x] CAB IMMEDIATE_EXIT rule (cab_watcher.py) — live W9
- [x] CAB REAPER simplified (cab_watcher.py) — live W9
- [x] SuperTrend ENTRY_QUALITY logging (supertrend_bot.py) — live W9
- [x] CAB_ENTRY_QUALITY logging (cab_entry.py) — live W9
- [x] GHOST_FIRE_QUALITY logging (ghost_sniper.py, unified_runner.py) — live W9

**Daily monitoring W9:**
- [ ] IMMEDIATE_EXIT fires: grep -c "IMMEDIATE_EXIT" logs/cab_watcher.log
      Expected: nonzero within first trading day.
- [ ] REAPER fires: grep -c "REAPER|H4_AGAINST" logs/cab_watcher.log
      Expected: nonzero within first week. If zero after 5 days,
      investigate — the H4 bar condition should trigger regularly.
- [ ] ENTRY_QUALITY logging: grep -c "ENTRY_QUALITY" logs/supertrend_XAUUSDm.log
      Expected: one line per ST entry on XAUUSDm.
- [ ] CAB_ENTRY_QUALITY: grep -c "CAB_ENTRY_QUALITY" logs/cab_watcher.log
      Expected: one line per CAB inversion fire.
- [ ] GHOST_FIRE_QUALITY: grep -c "GHOST_FIRE_QUALITY" logs/sniper_hunter.log
      Expected: one line per Ghost probe trigger (including blocked fires).
- [ ] Thread health: grep "Heartbeat OK" logs/unified_runner.log | tail -3
- [ ] XAGUSDm ST P&L: track daily. If ≥5 trades, net < −$20 → disable.

**End-of-week W9 evaluations:**
- [x] H22-revised: CONFIRMED — gate implemented entering W10
- [x] XAGUSDm disable decision: NOT DISABLED — W9 strongly positive (+$40.60)
- [x] Gate 5 formal lock: XAUUSDm + BTCUSDm confirmed, no regression
- [x] IMMEDIATE_EXIT vs full-loss comparison: conditions not met in W9, code confirmed deployed
- [x] REAPER fires: conditions not met in W9, code confirmed deployed
- [x] Entry quality data: GHOST_FIRE_QUALITY and CAB_ENTRY_QUALITY confirmed in correct log files; code deployed correctly
- [x] Probe investigation: all Sep 12 features confirmed deployed; all zero-count results explained

### WEEK 10 (Sep 22–26 2026)

**Code changes deployed entering W10:**
- [x] H22 NY_OVERLAP gate: wired in unified_runner.py ghost_hunter_thread
      and ghost_sniper.py run_hunter(). Logs GHOST_ARM_BLOCKED_SESSION.
      Test T21 added, 21/21 passing.
- [x] USTECm disabled: removed from config/config.json symbols section.
      Requires restart to take effect.

**Daily monitoring W10:**
- [x] H22 gate firing: grep -c "GHOST_ARM_BLOCKED_SESSION" logs/unified_runner.log → OUTCOME W10: 6,306 blocks (UTC 12/13/14/15), gate operational
      Expected: nonzero on first day with fills during 12-16 UTC.
      If zero after Day 3 with normal Ghost activity: wiring broken.
- [x] Ghost 202 fills: 367 fills @ 41.7% WR, avg -$0.33/tr — OUTCOME: no improvement vs W9; gate not measurable (process predated code). NY_OVERLAP held to 1 fill by H22 (was ~22% of fills).
- [x] USTECm absent: 0 fills magic 404213 in W10 MT5 deals — OUTCOME: disable confirmed, no restart issue for entries (config exclusion effective)
- [x] M5_CONTEXT: 41 entries in retained logs — OUTCOME: logging active (m5_bars_in_dir=0 on 28/41: H21 early signal)
- [x] IMMEDIATE_EXIT: 6 fires @ avg R -0.21 — OUTCOME: fires confirmed; sl_dist_r field empty (pre-fix code; fixed pre-W11)
- [x] Thread health: 5 threads alive, 0 CB, 0 dead threads (retained logs) — OUTCOME: healthy
- [x] XAGUSDm: +$37.85 on 2 trades (100% WR) — OUTCOME: volatile outlier, watch continues into W11

**End-of-week W10 evaluations:**
- [x] Ghost 202: 367 fills @ 41.7% WR, avg -$0.33/tr — OUTCOME: worse than W9 (-$0.26); NY_OVERLAP held to 1 fill; ASIAN+LONDON not net positive (all sessions negative)
- [x] Gate 5 lock: XAUUSDm 0 closes (hold — cannot regress); BTCUSDm n=2 negative (insufficient to reverse LOCK)
- [x] CAB trajectory: BUY 25.0% / SELL 26.7% (near-parity — directional bias closed); IMMEDIATE_EXIT fired 6× @ avg R -0.21; REAPER 0 fires
- [x] H22 gate count: 6,306 blocks (UTC 12/13/14/15) vs 437 ARMED — OUTCOME: ~93.5% of probe outcomes suppressed at arming; 1 pre-armed probe triggered through at 12:00:09 UTC boundary
- [x] Account equity direction: DOWN to $6,440.83 (KPI Fri close) vs $6,563.54 W9 — OUTCOME: below $6,500 soft floor

**B1b trigger for W9 consideration (both required):**
  - W8 H4=DOWN avg P&L < -$0.50/tr AND H4=UP avg P&L > +$0.10/tr
  - W9 H4=DOWN avg P&L < -$0.50/tr AND H4=UP avg P&L > +$0.10/tr
  If both met: prepare B1b for W9. If not: extend observation to W10.

**NEXT (Week 10):**
- [x] Fix S3: cab_entry._get_h4_atr() fail-dangerous fallback — changed return 1.0 to return None; run_cycle() blocks on None. Evidence: real H4 ATR ~8 vs fallback 1.0 → ~8x lot and 8x tighter SL on any KR snapshot outage.
- [x] Fix F-A3: session taxonomy — shared_intelligence.py and supertrend_bot._get_session() aligned to ghost_sniper.get_session() canonical hours. SessionTag.OFF_HOURS deprecated.

**NEXT (Week 11 — conditional):**
| Task | Status | Trigger |
|------|--------|---------|
| Phase B1b — UP_PROBE H4=DOWN Gate | DEFERRED — evaluate at W9 | Both W8+W9 H4 trigger conditions met (see above) |
| ATR Floor Gate (Ghost) | DEFERRED — data-dependent | W8+W9 H4=UP fills show avg > $0.00/tr before deriving threshold |
| Ghost NY Session Gate (H22) | RESEARCH | W8+W9 NY session data confirms pattern before any gate |
| H14 EMA50 logging (CAB) | PLANNED | Add EMA50 at every CAB entry — data collection only |

**BACKLOG (Phase C, Weeks 10–14):**
| Task | Status | Trigger |
|------|--------|---------|
| Entry Quality Score (Ghost) | PLANNED | 200+ post-gate filtered fills accumulated |
| Market Exit Score v1 | PLANNED | Phase C start, confirmed B-phase positive expectancy |
| KR Layer 2/3 Shadow Mode | PLANNED | Two bots confirmed positive expectancy with gates |
| Gate 5 Lock | PLANNED | 20+ trades per active ST symbol |
| Ghost ATR Position Sizing | PLANNED | Gate 3 Ghost passed |
| DOWN_PROBE Activation | PLANNED | F15 block count >100 over 4 weeks |
| Magic 201 shadow pipeline fix | PLANNED | Fix is_shadow send_order() to write audit CSV rows |
| SuperTrend Live Deployment | PLANNED | Account >$7,500, Phase D start |
| CAB Live Deployment | PLANNED | Account >$7,500, H14 evaluated |
| Ghost Live Deployment | PLANNED | Account >$7,500, Gate 3 Ghost passed |
| M5 data collection (H21) | ACTIVE Week 8 | Logging implemented — accumulate n≥50 before analysis |
| H19 Trend Exhaustion Module | MONITORING | 50+ comparable events logged |
| H20 London Open Fade | MONITORING | 4+ weeks of pattern observation |
| H22 Ghost NY Session | MONITORING | W8+W9 data before gate evaluation |

### WEEK 11 (Sep 29 – Oct 3 2026) — MEASUREMENT ONLY, NO CODE

**COMPLETED (W10 research session, Sep 22-23 2026) — true status Oct 4 2026:**
- [x] Ghost Phase 3 liquidity gate (ghost_sniper.py + unified_runner.py,
      23/23 tests: T22 BLOCK + T23 PASS added) — STATUS: LIVE (pass rate est.
      7–13%, "working" trigger NOT met)
- [x] Ghost M15 dynamic TP (_get_m15_liquidity_target, GHOST_TP_DECISION log)
      — STATUS: NEVER APPLIED (D3: send_order Phase 2 discards caller TP;
      20/20 W11 fills at 2.00R). NOT fixed (one-variable rule).
- [x] SuperTrend decaying_tolerance_bars 1→3 (supertrend_bot.py +
      config.json XAUUSDm/BTCUSDm overrides + STConfig plumbing,
      12/12 tests) — STATUS: INERT until Oct 4 fix (D1: counted per-cycle;
      W10/W11 duration data VOID). Fixed by T1 bar gate.
- [x] CAB Track A atr_multiplier 2.5→3.5 XAUUSDm only (config.json,
      19/19 tests) — STATUS: LIVE (first confirmed measurement W11)
- [x] CAB Track B shadow runner created and wired
      (cab_super/cab_ob_shadow.py, magic 999666, try/except wrapped)
      — STATUS: SHADOW (38 raw / 36 unique window fills)

**ACTIVE W11 (measurement only — no code):**
- [ ] Confirm GHOST_LIQ_GATE lines appear in logs/unified_runner.log
      within 30 minutes of W11 start (Day 1 critical check)
- [ ] Monitor GHOST_LIQ_GATE_PASS count daily (target ≥5 full week)
- [ ] Monitor GHOST_LIQ_GATE_FAILOPEN count (must be 0)
- [ ] Monitor DECAYING log format — must show /3 not /1 (ST fix)
- [ ] Monitor IMMEDIATE_EXIT sl_dist_pts (target ≈420 for XAUUSDm)
- [ ] Run st_weekly_symbol_monitor.py Friday Oct 3
- [ ] Run cab_ob_shadow_analysis.py Friday Oct 3
- [ ] Pull MT5 HTML export Oct 3 (Sep 29–Oct 3, all magic numbers)

**PENDING W12 (conditional on W11 data):**
- [ ] Widen liquidity gap to 0.8-2.5 ATR if PASS count < 5
      — DROPPED: pass est. 7–13%, trigger not met (E4)
- [ ] Disable EURGBPm via config switch if W11 negative (n≥5)
      — NOT MET (n=2)
- [ ] Raise ST tolerance to 4 if pct_over_2h still ≤ 20%
      — SUPERSEDED: pct_over_2h was VOID (D1); re-evaluate end of W12
- [ ] CAB Track B live activation if ≥30 fills + positive avg R
      — NOT MET (activation needs unique zones + decided fills + two
      weeks Track A; earliest W13 per R1-style bar)

### WEEK 12 (Oct 5–9 2026) — RESTORE MEASUREMENT, DECIDE R1–R4

**Code changes entering W12 (Oct 3–4, one restart):**
- [x] T1 ST bar gate (M30) — timeout on 4th distinct DECAYING bar
- [x] T2 KR reconcile (60 s) + F6 ticket/age log + two-channel watcher rule
- [x] T6a ghost watcher two-channel cleanup; T6b CAB PROTECTOR tighten-only
- [x] T3 ghost_shadow_fills.csv + research/ghost_shadow_resolver.py
- [x] T4 cab_immediate_exit_enabled flag (default true); T5 allowlist (dormant)
- Tests 19+13+14+23+21, import smoke OK

**W12 tasks:** restart verification (checklist §5 of W12 plan) · K1 daily
kill-check · Phase 4 IE replay + R2 verdict same day · shadow logging check ·
Phase 3 A–E · Ghost 202 shadow R1 tracking · R1–R4 end-of-week statuses.
Plan: docs/WEEK12_TRADING_PLAN.md. Cut procedure: docs/W12_CUT_RUNBOOK.md.

### WEEK 13 (Oct 12–16 2026) — FIRST FULL-RETENTION WEEK, MEASURE ONLY

**Code changes entering W13:** NONE (pre-W13 patch P1–P7 deployed Oct 11 at the
10:00:38 UTC restart; logging/config/tests only). Ghost 201=false (D2), 202=false
(D1), 204 on; ST 10 symbols, decaying_tolerance_bars=3 (D4).

**W13 tasks / outcome:**
- [x] Retention health verified (all families ≥ 24 h; logs span Oct 9–17).
- [x] Gate/switch counters per day captured (open_items_W13.md §C).
- [x] ST evidence probes 1–3 (MFE/MAE, stop-out anatomy, entry replay, post-stop).
- [x] W13 close-out verification (A1–A3) + pre-registration (C1–C2).
- [ ] ST pct_over_2h extraction (W13-F5) — carry to W14.
- [ ] 202 shadow-writer silence investigation (W13-F3) — code task, not W13.
- [ ] R2 IMMEDIATE_EXIT replay — still NOT run (open_items_W13.md §D).
- [ ] Track B hypothetical P&L (cab_ob_shadow_analysis.py) — PENDING.

Plan: docs/WEEK13_TRADING_PLAN.md. Next plan: docs/WEEK14_TRADING_PLAN.md.


━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## Section 6 — Non-Negotiable Principles

- Position management gates can never block open trade management — only entry creation is gatable.
- R-multiples measure outcomes. They must not mechanically trigger exits. Market state drives exit decisions.
- The Knowledge Register informs but does not command — except Layer 2 invalidation and Layer 3 portfolio exposure hard blocks, which require multi-week data validation before activation.
- One variable changes at a time. Evidence before action.
- Ghost Grid MAX_LEGS=4 is non-negotiable during demo. Evaluate statistically after 50+ grids.
- The hypothesis registry exists so no observation is lost. Observations are stored and tested, not acted on immediately.
- Statistical gates are implemented only after data confirms the pattern across sufficient combined sample (see triggers above). Week 4 findings are registered. Week 6 is the extended confirmation window.
- Bots inform each other; they do not command each other's exits. Cross-bot signals gate entry arming only.
- CAB architecture changes require multi-regime data confirmation. H9 was refuted (Aug 30 2026). CAB direction bias (H14 EMA50 filter) requires 2 weeks of logged EMA50 data before evaluation. No CAB entry-filter changes until H14 data is available.
- MarketPulseEngine is the single highest architectural priority. Every bot is running on hardcoded fallbacks for regime, ADX, and ATR. Fixing Layer 0 data publication unlocks all downstream KR value.
- Account recovery is a precondition for live deployment. Do not begin Phase D while account equity is below $7,500.
- Cross-system confirmation from parallel standalone models running the same entry signal accelerates gate evidence thresholds. A finding confirmed independently across three systems with different exit architectures is treated as stronger evidence than single-system n alone. Applied first to F5 London gate (n=82 in-system confirmed by n=259 standalone cab + cab_multi_pair negative direction).
- W4 statistical findings must not be implemented based on W4 data alone. F2, F4, and F7 were confirmed findings that completely inverted in W6. Multi-regime confirmation (minimum two distinct market regimes) is required before any session×H4 combination gate is implemented.
- The hard filter path (Phase B gates) has a known ceiling at approximately +$0.56/trade at 60 trades/week (F15+ATR combination). Adaptive intelligence (Phase C entry quality score) is the path beyond that ceiling and must be built from filtered Phase B data, not from the unfiltered baseline.
- H4 direction is a regime-conditional predictor, not a structural one.
  W6 showed H4=DOWN as the loss driver; W7 showed H4=UP as the loss
  driver. All-time, neither cohort is positive-expectancy. Any H4-based
  gate (B1b) requires confirmation across a minimum of two consecutive
  weeks showing the same directional advantage before implementation.
  Single-week evidence that contradicts a prior week's finding is
  sufficient to defer the gate.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

## Section 7 — Document Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| v2.4 | Oct 18 2026 | Muse Spark | W14 docs close-out (documentation only; no code/config/switch/process change): AMENDMENT A2 recorded (R1 CLOSED as unreachable; 201 stays FALSE; 202/201 off, 204 on; W13-F3 closed by design; A1(d) resolved — W12_CUT_RUNBOOK R4 procedure KEPT unchanged; allowlist null / USTECm disabled / switches verified); W13-F8 outage/host record added; H-ST-2 outcome test (Amendment 1) + H-ST-3 REGISTERED; WEEK14 plan daily checks + pre-Sunday-open checklist + RESTART_TIME placeholder. |
| v2.3 | Oct 17 2026 | Muse Spark | W13 integration: W13 KPI column, W13 paragraph, W13-F1–F7, W13 task board, pre-registered H-ST-2 decided next week. W13 close-out (documentation only; deployed tree verified: single drift = extract_bot_logs.py). |
| v2.2 | Oct 12 2026 | Muse Spark | W12-F1 wording corrected (202-off was already documented); confounded-comparison warning + over-2h series; D6 outlook recorded. |
| v2.1 | Oct 11 2026 | Muse Spark | W12 integration: W12 KPI column (also W11-window footnote), W12 paragraph, W12-F1–F6, Ghost 202/201-off status, pre-W13 patch + retention fix, drift rule, D1–D6 recorded. |
| v2.0 | Oct 4 2026 | Muse Spark | W11 analysis integration: W11 KPI actuals (both bases labelled), "measurement that was not" paragraph (D1/D2/D3 inert), defects register D1–D7, F6 magnitudes downgraded to UNVERIFIED (W7/W9 statements tagged), W10-change true statuses, W12 task board, R1–R4 recorded, W12 plan + cut runbook linked. |
| v1.8 | Sep 22 2026 | Claude | Pre-W10 critical fixes: S3 (ATR fallback), F-A3 (session taxonomy). H22 gate and USTECm disable documented. Audit findings S1/S2/S4/S6/S7/S8 registered as Phase C items. |
| v1.7 | Sep 19 2026 | Claude + IDE Agent | W9 analysis integration: W9 KPI actuals, ST best week (+$95.36), Ghost silence explained (F6 gate Sep 16–19), H22 NY_OVERLAP gate implemented (T21 added, 21/21 passing), USTECm disabled (F16), XAGUSDm ESCALATED_WATCH removed (+$40.60 W9), Gate 5 LOCK_CANDIDATEs confirmed (XAUUSDm + BTCUSDm), W10 task board with H22 monitoring and USTECm verification. |
| v1.6 | Sep 12 2026 | Claude + IDE Agent | W8 two-month retrospective integration. B1b permanently closed (three-regime H4 inversion confirmed). H22 redefined (NY_OVERLAP worst session, not ASIAN profitable). F14 XAGUSDm label overturned (-$80.85 all-time). Gate 5 LOCK_CANDIDATEs: XAUUSDm + BTCUSDm. DISABLE_CANDIDATEs: EURUSDm/AUDNZDm/EURGBPm/USOILm. F-A1 and F-A2 closed. CAB IMMEDIATE_EXIT and simplified REAPER deployed. Entry quality logging scaffold deployed across all three bots. |
| v1.5 | Sep 9 2026 | Claude + IDE Agent | Audit supplement integration: six F-A findings added to findings registry (F-A1 through F-A6); two doc corrections (F-A5 204 description, F-A6 F6 drag estimate); pre-W9 verification tasks added; two-month retrospective analysis scheduled for Sep 12; h4_direction_at_arm measurement methodology correction (F-A2) applied to B1b and H22 preconditions; session boundary standardisation requirement (F-A3) added to H22; BE-lock parameter question (F-A4) added to retrospective scope; L2 integration assessment recorded (Ghost Phase C, ST Phase D, CAB Phase C). |
| v1.4 | Sep 5 2026 | Claude + IDE Agent | W7 analysis integration: W7 KPI actuals, H4 direction inversion documented, B1b deferred with new trigger criteria, ATR floor deferred, H22 registered (Ghost NY session), H15/H16 refuted and archived, F6 quantified as sole Ghost drag-reducer, F15 confirmed as zero-fire dead code with readiness rule retired, 201 shadow pipeline broken confirmed, W8 task board, updated B1b and ATR gate sequencing. |
| v1.0 | Aug 26 2026 | IDE Agent | Initial creation consolidating roadmap.md, todo_tracker.md, W5/W6 plans, and revised plan from session Aug 26 2026 |
| v1.1 | Aug 26 2026 | IDE Agent | Correction pass per Claude review Aug 26 2026 |
| v1.2 | Aug 31 2026 | Claude + IDE Agent | Full W6 analysis integration: W6 KPI actuals, W7 KPI targets, W4 findings scorecard (F2/F4/F7 permanently retired), F15+F5 implementation records, Phase B gate sequence revised with B1b UP_PROBE gate added, Phase C adaptive intelligence roadmap, Section 4 findings registry rebuilt with confirmed/directional/retired/hypothesis tiers, permanently retired F2/F4/F7/H9/H13, added H14-H18, F15 scope clarified as DOWN_PROBE preventive gate (not current loss reduction). |
| v1.3 | Aug 31 2026 | Claude + IDE Agent | Added Section 0 (System Vision and Architecture Philosophy): core vision, module portfolio framework, current module registry, candidate pipeline (M4/M5), M5 research agenda (H21). Registered H19 (Trend Exhaustion Reversal), H20 (London Open Fade), H21 (M5 structure predictor). Added M5 logging, H19/H20 research items to backlog. |

