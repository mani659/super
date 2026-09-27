# Research Session — Sep 22 2026
**Type:** Strategic Review + Forward Plan
**Status:** Confirmed — pending implementation
**Relates to:** MASTER_DEVELOPMENT_PLAN.md, roadmap.md, todo_tracker.md
**Next action:** Align Section 6 items with todo_tracker.md and MASTER_DEVELOPMENT_PLAN.md task board

---

## 1. Context — What Triggered This Session

After 9 weeks of live demo data collection (W1–W9), a dedicated backtest parameter sweep was run across all three bots using logged audit data and MT5 HTML exports. The sweep produced the following output files:

- backtest_results/ghost_sweep_results.txt
- backtest_results/ghost_regime_table.csv  
- backtest_results/cab_sweep_results.txt
- backtest_results/cab_regime_table.csv
- backtest_results/supertrend_sweep_results.txt
- backtest_results/supertrend_regime_table.csv
- backtest_results/supertrend_symbol_matrix.csv

The analysis of these results triggered a deeper strategic discussion about signal quality, data limitations, and whether the current approach has a genuine causal edge or is primarily lagging indicator pattern matching. That discussion produced the forward plan documented in this file.

---

## 2. Critical Backtest Findings — One Per Bot

### 2.1 Ghost 202

The session filter is the dominant driver, not ATR. Removing NY_OVERLAP and NY_CLOSE moves avg P&L from -$0.249 to -$0.087 and is consistent across all regime sub-samples. The best observed combination is ATR≥2.0 plus session filter removing both NY sessions: n=180, WR 52.8%, avg +$0.265.

H4 direction stability test (Step 7) produced a critical finding that contradicts prior planning. Week by week:
- Week Aug-24: UP +$0.14, DOWN -$0.82
- Week Aug-31: UP -$0.62, DOWN -$0.09
- Week Sep-07: UP -$0.60, DOWN +$0.11
- Week Sep-14: UP -$0.29, DOWN +$0.32

DOWN outperforms UP in 3 of 4 weeks. All-time: DOWN avg -$0.177 vs UP avg -$0.350. This directly contradicts the B1b planning assumption. The gate if implemented should block UP_PROBE when H4=DOWN (current direction), not the reverse. This requires one more week of confirmation before wiring.

Conviction ≥55 is the cleanest positive signal in the dataset: n=89, WR 56.2%, avg +$0.480. Below 45 the signal is flat to negative. The relationship is non-monotonic below 45 and consistently positive above 55.

ATR sweep shows a shallow hump peaking near 1.6-1.8 but never crosses zero on its own. ATR is a modulator of the session filter, not an independent signal.

### 2.2 SuperTrend

Regime stratification reveals a structural contradiction. SuperTrend performs worse in trending Gold weeks than in mixed weeks:
- TRENDING_GOLD: WR 34.8%, avg -$0.935
- MIXED: WR 48.0%, avg +$1.914

A trend-following strategy is losing money when the trend is strongest. Root cause hypothesis: K-Means factor selection on 100-bar historical performance is too slow to adapt to Gold's current volatility profile. By the time it identifies the optimal factor for a trending regime, the regime has already partially resolved.

Cluster agreement sweep is counter-intuitive and important:
- Agreement ≥0.3: avg +$0.099
- Agreement ≥0.9: avg -$1.239

Higher cluster consensus = worse performance. The system fires its most confident entries into the worst conditions, likely because high consensus occurs when Gold has already made a sustained move and M30 SuperTrend has finally caught up — entering at exhaustion not at inception.

Hold time analysis is the most actionable finding:
- 0-2h: 327 trades, WR 36.1%, avg -$0.410 (dominant cohort)
- 2-6h: 31 trades, WR 74.2%, avg +$5.021

327 of 358 trades close within 2 hours via DECAYING_TIMEOUT (163) and SL (131). The strategy has genuine edge in trades that survive past 2 hours but the exit architecture kills them before they get there.

Symbol matrix Gate 5 outcome:
- BTCUSDm: positive 4 of 5 weeks, avg +$1.48 → LOCK_CANDIDATE confirmed
- XAUUSDm: positive 3 of 5 weeks, avg +$3.18 → high variance, watch
- XAGUSDm: avg -$2.15, one week -$13.28 → primary W8 drawdown driver
- EURGBPm, EURUSDm, GBPUSDm: negative majority of weeks → DISABLE_CANDIDATE
- ETHUSDm, USDJPYm, USOILm: negative majority → DISABLE_CANDIDATE

Decision on symbol retirement: do NOT retire suggested symbols yet. The decaying_tolerance_bars fix must be measured first. The exit architecture may be the culprit rather than the symbol. Retire only after the exit fix produces clean data. USTECm already disabled entering W10 — that stands.

### 2.3 CAB

The BUY/SELL gap has a +0.93 correlation with Gold's weekly net directional move. CAB is not functioning as a reversal strategy. It is functioning as a momentum continuation strategy that occasionally catches large trending moves.

Exit mechanism analysis:
- SL_HIT: WR 90.7%, avg +$21.13 — the profitable path (trailing stop)
- MANAGED_WATCHER: WR 24.9%, avg -$1.942 — the loss factory
- REVERSAL: WR 27.1%, avg -$3.479 — directional whipsaws

The profitable exit is the trailing stop walked into profit (PROTECTOR → HARVESTER chain). The losing path is positions that never reach the trailing stop activation.

ATR sweep is inverted relative to Ghost: CAB performs worse at higher ATR. Low volatility H4 inversions are better entries. This makes structural sense for a reversal thesis.

Session window analysis: the 12-16 UTC window (NY_OVERLAP) is the best CAB session at avg +$1.219. This is directly opposite to Ghost where NY_OVERLAP is the worst session. The two strategies are session-complementary.

CAB decision: pursue both Option A and Option B in parallel on demo account. Option A reframes current CAB as a trend continuation entry managed with momentum exits. Option B is a new magic number implementing a proper SMC order block / FVG entry strategy. Both run simultaneously — demo account, no harm, more data.

---

## 3. The Core Strategic Question Raised

The backtest analysis raised a fundamental question that goes beyond parameter tuning: does Ghost 202 have a genuine causal mechanism or is it lagging indicator pattern matching?

The conclusion reached: the thesis is correct but the implementation does not capture it precisely enough.

Ghost 202 is structurally an SMC liquidity sweep detector. The causal mechanism is:
1. Price sweeps a level where stop losses are clustered (liquidity pool — swing highs/lows, equal highs/lows)
2. The stops are triggered, creating a temporary flush move
3. With no more forced sellers/buyers, price reverts
4. The 202 reversal entry captures the reversion

This is a real market phenomenon with a causal explanation. The problem is the implementation gaps:

Gap 1 — The 5-bar lookback is arbitrary with no empirical basis. A genuine swing high may form after 3 bars or after 10 bars. The lookback should be adaptive, not fixed. This directly contradicts the nth exhaustion philosophy embedded in Ghost 204.

Gap 2 — No evaluation of whether the liquidity was actually taken. A genuine sweep candle has a long wick and small body — it swept the stops and rejected. A trend continuation candle has a large body. The current code cannot distinguish between these.

Gap 3 — No awareness of the structural significance of the level being swept. Equal highs, previous session highs, order block zones carry different liquidity concentrations than random 5-bar highs.

Gap 4 — No FVG destination check. Without a structural destination for the reversal, the reversion has no logical reason to hold to any specific target.

---

## 4. Data and Platform Assessment

### 4.1 Current Data Limitations (Exness MT5 CFD)

- tick_volume is quote update frequency, not real traded volume
- market_book_get returns synthetic data, not real L2 depth
- No true aggressor-tagged trade data (buyer/seller initiated)
- No cross-asset correlated data from the same feed

These are structural limitations of OTC CFD markets and cannot be resolved within the Exness MT5 environment.

### 4.2 What Is Available Without Platform Change

Tier 2 microstructure proxies computable from existing MT5 data:
- Tick frequency delta during sweep candle (rate of price updates)
- Intrabar displacement speed (how fast price moved through the level)
- Sweep candle body/wick ratio (already partially captured in GHOST_FIRE_QUALITY logging)
- Cross-asset tick correlation with DXY (fetchable in MT5)

These are not true order flow but they are causally motivated approximations and require no platform change.

### 4.3 Platform Options If True Order Flow Is Required

If the strategy thesis ultimately requires genuine L2 data:
- Binance/Bybit Futures testnet: full L2 depth, real CVD, aggressor-tagged trades, free testnet, Python WebSocket native
- AMP Futures demo (CME Gold GC): real CME order book via MT5 market_book_get, 14-day free trial
- Databento/Rithmic: institutional CME data feeds, Python API

Decision: remain on Exness MT5 for now. Explore Tier 2 proxies first. Platform migration is a contingency plan if the rebuilt signal layer does not produce positive expectancy after Phase 3.

### 4.4 SMC and Retail Chart Analysis

The session recognized that SMC principles — order blocks, FVGs, liquidity sweeps, equal highs/lows, supply and demand zones — represent a legitimate framework for reading market structure from price data alone. Chart patterns are the footprint of completed auctions. Wick sweeps of levels are direct evidence of stop cascade activity. This is visible without L2 data.

The task is translating visual SMC pattern recognition into precise, testable, automatable code conditions.

---

## 5. Live Code vs Research Protocol

To protect the weekly logging system and running bot stability, the following protocol governs all work from this session forward.

Phase 1 (validation) and Phase 3 onwards (rebuild) use standalone research scripts only. No live code touched. All research scripts save to backtest_results/ or research/. No imports from running bot modules.

Phase 2 (defensive gates) involves surgical changes to live code only for low-risk config-level or single-line parameter changes. Each change is isolated, one at a time, with one week of measurement between changes.

Phase 4 and 5 new features (CAB Option B, new Ghost swing detector) get dedicated new magic numbers. They run in shadow mode alongside existing bots. Never modifies existing bot logic.

The weekly session handoff document (session_handoff.md) and MASTER_DEVELOPMENT_PLAN.md are updated after each phase produces results, not during research.

---

## 6. Full Forward Action Plan

### Phase 1 — Validate the Causal Mechanism (Research Only)

Step 1.1 — GHOST_FIRE_QUALITY Split Analysis
  Type: standalone research script
  Input: logs/unified_runner.log (GHOST_FIRE_QUALITY lines) + MT5 HTML export
  Output: research/ghost_fire_quality_analysis.txt
  Question: does committed_reversal_bars and trigger_bar_body_ratio predict outcome?
  Gate: if high sweep quality fills show materially better WR and avg P&L than low quality fills, the causal mechanism is confirmed and Phase 3 is justified

Step 1.2 — Swing Level Audit
  Type: standalone research script  
  Input: audit CSV + MT5 price data
  Output: research/swing_level_audit.txt
  Question: what percentage of Ghost 202 probes swept an actual swing high/low vs a random 5-bar excursion?
  Method: reconstruct genuine swing points (local max/min with N bars of lower highs/higher lows on both sides) and compare to probe arm prices

Step 1.3 — Conviction ≥55 Deep Dive
  Type: analysis of existing backtest data
  Input: ghost_sweep_results.txt + audit CSV
  Output: research/conviction_deep_dive.txt
  Question: what market conditions produce conviction ≥55? Does it correlate with sweep quality from Step 1.1?

### Phase 2 — Defensive Gates (Live Bot, Surgical Changes)

Step 2.1 — Ghost Session Filter
  Change: block probe arming during NY_OVERLAP (12-16 UTC) and NY_CLOSE (16-21 UTC)
  Already partially implemented as H22 gate entering W10
  Verify: GHOST_ARM_BLOCKED_SESSION count in unified_runner.log

Step 2.2 — Ghost ATR Floor
  Change: add ATR ≥ 2.0 check before probe arming
  Location: ghost_hunter_thread in unified_runner.py and ghost_sniper.py run_hunter()
  One change at a time after session filter is confirmed working

Step 2.3 — Ghost Conviction Gate
  Change: add conviction ≥ 45 check at 202 trigger evaluation
  After ATR floor is measured for one week

Step 2.4 — SuperTrend Symbol Management
  Decision: do NOT disable any additional symbols yet
  Reason: decaying_tolerance_bars fix must be measured first
  Monitor: per-symbol P&L weekly, retire only with conviction after exit fix data is clean

Step 2.5 — SuperTrend Exit Fix
  Change: raise decaying_tolerance_bars from 1 to 3
  Location: Config dataclass in supertrend_bot.py or per-symbol in config.json if configurable
  Expected impact: reduces DECAYING_TIMEOUT exits in the 0-2h cohort, allows more trades to reach the 2-6h window where WR is 74.2%
  Priority: highest priority live code change in Phase 2

### Phase 3 — Rebuild Ghost Signal Layer (After Phase 1 Validates)

Step 3.1 — Adaptive Swing Level Detector
  Replace: 5-bar fixed lookback in ghost_hunter_thread and ghost_sniper.py
  Replace with: genuine swing point detection where N is adaptive not fixed
  Philosophy: directly implements nth exhaustion concept already proven in Ghost 204 design
  New field logged: swing_level_type, swing_level_age_bars

Step 3.2 — Equal High/Low Detection
  Add: detection of equal highs and equal lows at arm time
  Definition: two swing highs within configurable distance
  Logic: probe sweeping equal high = higher probability liquidity pool
  New field logged: is_equal_high, is_equal_low

Step 3.3 — Sweep Candle Quality Gate
  Add: body/wick ratio check on the candle that broke the swing level
  Gate: body/range ratio below threshold = genuine wick sweep; body/range ratio above threshold = trend continuation candle
  Log first, gate after 30+ fills with field logged

Step 3.4 — FVG Destination Check
  Add: check for Fair Value Gap in reversal direction before firing 202
  Definition: 3-candle pattern where middle candle range does not overlap first or third candle
  Log first, gate after 30+ fills

### Phase 4 — CAB Parallel Tracks

Track A (Option A) — Reframe as Trend Continuation
  Keep existing CAB entry logic unchanged
  Modify exit management to emphasize trailing stop path (SL_HIT cohort at 90.7% WR is the profitable exit)
  Widen initial SL to give trades room to reach PROTECTOR activation before adverse moves close them
  New field logged: trend_direction_at_entry vs entry_direction

Track B (Option B) — SMC Order Block Entry
  New magic number (propose: 999666)
  Entry signal: H4 order block identification
  Definition: last bearish candle before an impulsive bullish move (for BUY) or last bullish candle before impulsive bearish move (SELL)
  Entry: price returning to the order block zone
  Exit: same fluid matrix as current CAB watcher
  Shadow mode: virtual fills first (30+ fills before live)

### Phase 5 — Ghost 204 Realignment

After Phase 3 swing level detector is stable, revisit Ghost 204. The nth virtual exhaustion layer concept maps directly to the SMC idea of extended liquidity runs — price overshoots first swing, takes next equal high, then exhausts at nth layer. Feed the new swing level detector into the GhostCache probe origin rather than the current fixed 5-bar level. Evaluate separately from 202 with independent metrics.

### Phase 6 — Microstructure Proxies (After Phase 3 Stable)

Proxy 1 — Tick Frequency Delta
  Compute rate of bid/ask updates per second in 30 seconds before probe arm event
  A spike during the sweep candle is a microstructure signature of stop cascade activity
  Log field: pre_arm_tick_rate
  No gate until 50+ fills with field logged

Proxy 2 — DXY Cross-Asset Correlation
  At arm time fetch last 5 DXY ticks
  Compute net direction vs Gold probe direction
  Ghost SELL probe with DXY ticking up = corroborating signal
  Ghost SELL probe with DXY ticking down = counter-signal
  Log field: dxy_tick_direction_at_arm
  No gate until 50+ fills with field logged

---

## 7. Open Questions Carried Forward

Q1: Does committed_reversal_bars ≥ 2 AND trigger_bar_body_ratio > 0.6 produce materially better outcomes than the baseline?
    Answer: pending Step 1.1 analysis

Q2: What percentage of Ghost 202 probes actually sweep a genuine swing level vs a random 5-bar excursion?
    Answer: pending Step 1.2 analysis

Q3: Does the decaying_tolerance_bars fix alone resolve the SuperTrend underperformance in trending weeks?
    Answer: pending 2 weeks of live data after Step 2.5

Q4: Is the CAB session complementarity finding (NY_OVERLAP best for CAB, worst for Ghost) stable or regime-conditional?
    Answer: pending W10 data

Q5: Does H4 direction (DOWN outperforms UP in 3 of 4 weeks) hold in W10 for Ghost?
    Answer: pending W10 data — one more confirmation week before wiring the gate

---

## 8. What Is NOT Changing

The weekly session cycle and logging system remain unchanged.
The KnowledgeRegister architecture remains unchanged.
The MT5Gateway and thread architecture remain unchanged.
The SharedState and circuit breaker remain unchanged.
RAW_LOGGING_MODE stays True — still in edge validation phase.
All running magic numbers (202, 204, 999555, SuperTrend magics) remain active and unmodified through Phase 2.
No new magic numbers go live until shadow validation produces 30+ fills with positive avg P&L.

---

## 9. Update Instructions for Master Documents

After this document is confirmed by the user, the following updates are required in the master documents. These are listed here for the next agent session — do not make them now.

MASTER_DEVELOPMENT_PLAN.md:
- Add Phase 1 steps 1.1, 1.2, 1.3 to Section 5 active task board
- Add Phase 3 steps 3.1-3.4 to backlog
- Add CAB Track A and Track B to backlog
- Update Section 3.2 Phase B with corrected H4 direction finding
- Update Section 4 findings registry with backtest results

roadmap.md:
- Add backtest session findings to Section 3 confirmed findings
- Update H4 direction finding with corrected all-time direction (DOWN outperforms UP 3 of 4 weeks)
- Add SMC thesis section to architecture notes
- Register CAB Option B as new hypothesis with magic 999666

todo_tracker.md:
- Add Phase 2 items as Week 10 active tasks
- Add Phase 1 research items as immediate next steps
- Update SuperTrend symbol retirement decision (deferred pending exit fix)

session_handoff.md:
- Full update with this session's decisions and plan
- Reference this document for full detail

---

*This document is the authoritative record of the Sep 22 2026 strategic session. All implementation decisions reference this document. Do not modify — append a dated addendum if updates are required.*
