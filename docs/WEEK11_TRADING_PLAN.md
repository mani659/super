---
# Week 11 Trading Plan
**Period:** Sep 29 – Oct 3 2026
**Account:** 474167713 · Exness-MT5Trial15
**Phase:** Phase 2 Demo Testing — First Clean Measurement Week
**Last Updated:** Sep 25 2026


---


## 1. Objective


Week 11 is a pure measurement week. No code changes.
No parameter changes. No new gates.


Five changes went live in W10 (Sep 23). W11 is the first
full week where all five run from session open to close.
The sole objective is collecting clean baseline data for
each change so W12 decisions are evidence-based.


---


## 2. What Is Running This Week


### Ghost Grid (XAUUSDm)
- Magic 202: live SELL reversals.
  Active gates in order of evaluation:
  1. Regime gate: TRENDING_UP/DOWN/UNKNOWN blocks arming
  2. F6 gate: ST LONG thesis blocks UP_PROBE
  3. F15 gate: H4=DOWN blocks DOWN_PROBE (still near zero fires)
  4. H22 gate: NY_OVERLAP (12-16 UTC) blocks all arming
  5. Liquidity gate (NEW W10): REVERSAL_LIKELY + gap 1.0-2.0 ATR
- Magic 201: shadow mode, unchanged.
- Magic 204: N_LAYERS=2, unchanged.
- Dynamic M15 TP (NEW W10): broker TP set to next M15 swing low.


### SuperTrend (10 symbols — USTECm disabled)
- decaying_tolerance_bars = 3 (raised from 1, NEW W10)
- All other parameters unchanged.
- No symbol retirements this week regardless of performance.
  First post-fix week is not sufficient evidence.


### CAB Watcher (all symbols)
- Track A: XAUUSDm atr_multiplier = 3.5 (raised from 2.5, NEW W10)
  All other symbols unchanged at their existing multipliers.
- Track B: Order block shadow runner active (NEW W10)
  Logging virtual fills to logs/cab_ob_shadow.log.
  No real orders from Track B.
- All fluid matrix thresholds unchanged:
  PROTECTOR 1.2R, HARVESTER 2.0R, REAPER H4-structure-based.
- IMMEDIATE_EXIT at -0.20R within 2h unchanged.


---


## 3. Daily Monitoring Checklist


Run these checks each morning. Takes 5 minutes.


### Check 1 — Threads alive
```
grep "Heartbeat OK" logs/unified_runner.log | tail -3
```
Expected: 5 threads alive.


### Check 2 — Ghost liquidity gate active (most important W11 check)
```
grep -c "GHOST_LIQ_GATE_BLOCK" logs/unified_runner.log
grep -c "GHOST_LIQ_GATE_PASS"  logs/unified_runner.log
```
Expected: BLOCK count substantially higher than PASS count.
Gate passes only the 1.0-2.0 ATR gap bucket (roughly 11%
of qualifying fires in research data).
If GHOST_LIQ_GATE_PASS is zero after Day 2 with normal
Gold market activity: gate may be too strict or wiring
has a silent exception. Check for error lines from
_get_liquidity_gap in unified_runner.log.


### Check 3 — Ghost M15 TP routing
```
grep "GHOST_TP_DECISION" logs/unified_runner.log | tail -5
grep "M15_TP_TARGET" logs/unified_runner.log | tail -5
```
Expected: at least some GHOST_TP_DECISION lines with
using=M15_POOL (not all FLUID_OOB). If all decisions
show FLUID_OOB, M15 swing lows are not being found —
check _get_m15_liquidity_target for silent exceptions.


### Check 4 — CAB Track B firing
```
grep -c "CAB_OB_VIRTUAL_FILL" logs/cab_ob_shadow.log
```
Expected: nonzero by Day 3. If zero after Day 5,
the OB detection conditions may be too strict for
current Gold market structure. Do not change parameters
mid-week — register as a finding and evaluate in
next session.


### Check 5 — SuperTrend exit duration
```
grep "DECAYING_TIMEOUT" logs/supertrend_XAUUSDm.log | wc -l
```
Monitor daily count. In W10 transition data DECAYING_TIMEOUT
was still the dominant exit reason. W11 should show this
count decreasing relative to total trades as the 3-bar
tolerance gives more trades time to develop.


### Check 6 — CAB IMMEDIATE_EXIT with sl_dist_r
```
grep "IMMEDIATE_EXIT" logs/cab_watcher.log | tail -10
```
The sl_dist_r field added in W10 shows how wide the SL
was at exit time. If sl_dist_r values are consistently
near 0.20 despite the wider 3.5x ATR multiplier, trades
are still being stopped early — directional problem
dominates, not SL width. If sl_dist_r values are higher
(0.30+), the wider SL is giving more room before IMMEDIATE_EXIT.


### Check 7 — No naked trades
```
grep "FILL_NO_SL" logs/sniper_hunter.log | wc -l
```
Expected: 0.


### Check 8 — Circuit breaker
```
grep "CIRCUIT BREAKER" logs/unified_runner.log | tail -3
```
Expected: nothing or RESET only.


---


## 4. End-of-Week Data Collection


Run on Friday Sep 30 before reviewing results:


```
python extract_bot_logs.py --days 7
python research/st_weekly_symbol_monitor.py
python research/cab_ob_shadow_analysis.py
```


Collect and upload for analysis:
1. Output of st_weekly_symbol_monitor.py
   (research/st_weekly_monitor_20260930.txt)
2. Output of cab_ob_shadow_analysis.py
   (research/cab_ob_shadow_results.txt)
3. logs/unified_runner.log (check GHOST_LIQ_GATE_PASS count
   and GHOST_TP_DECISION using=M15_POOL count)
4. MT5 ReportHistory HTML export — full account,
   all magic numbers, Sep 29 – Oct 3 2026
5. logs/cab_ob_shadow.log (virtual fill count)


---


## 5. End-of-Week Decision Triggers


These are go/no-go gates for W12 changes.
Each is a specific measurable condition, not a judgment call.


| Trigger | Condition | Action if Met | Action if Not Met |
|---------|-----------|---------------|-------------------|
| Ghost gate too strict | GHOST_LIQ_GATE_PASS < 5 for full week | Widen gap range to 0.8-2.5 ATR in W12 | Keep 1.0-2.0 ATR |
| Ghost gate working | GHOST_LIQ_GATE_PASS >= 5 AND avg_pnl > 0 on those fires | Register as confirmed, keep unchanged | Investigate M15 TP or session split |
| ST exit fix confirmed | pct_over_2h > 20% in W11 (vs 8.7% pre-fix baseline) | Exit fix working, keep tolerance=3 | Raise to 4 bars in W12 |
| ST symbol retire | Any symbol negative W11 AND negative 2+ weeks post Sep 23 | Disable via config switch in W12 | Keep running |
| CAB Track B signal | cab_ob_shadow.log has >= 10 virtual fills | Continue shadow, check hypothetical P&L | Loosen OB detection (impulse_atr_mult 1.5→1.2) |
| CAB Track A SL effect | IMMEDIATE_EXIT sl_dist_r consistently > 0.25 | Wider SL is working, keep 3.5x | Consider reverting to 2.5x |
| Account equity | > $6,600 | Recovery trajectory positive | No change — continue plan |


---


## 6. What Is Explicitly Off the Table This Week


- No session filter changes
- No liquidity gate parameter changes mid-week
- No SuperTrend symbol disables
- No CAB Track B live orders (shadow only until 30+ fills)
- No lot size changes
- No KR Layer 2/3 hard block activation
- No changes to PROTECTOR, HARVESTER, REAPER thresholds


---


## 7. Account Risk Context


W10 close: $6,515.29 (-34.8% from $10,000 inception).
W10 was a transition week with mixed results.


The account is in meaningful drawdown. The correct response
is not to stop the measurement — the measurement is what
produces the evidence needed to implement improvements.
The liquidity gate and exit fix are the two highest-conviction
changes in the project's history. W11 is the first opportunity
to see if they work.


Ghost liquidity gate reduces fire frequency substantially —
only the 1.0-2.0 ATR gap bucket qualifies. This means
Ghost 202 will fire much less often in W11 than prior weeks.
That is correct and expected. Fewer fires at positive
expectancy is better than many fires at negative expectancy.


No discretionary intervention in open positions.
No manual closes. No lot size changes mid-week.
The system runs the plan.


---


## 8. SMC Thesis Status


The research session Sep 22-23 established that Ghost 202
implements an SMC liquidity sweep thesis:
  1. Price sweeps a level where stops are clustered
  2. Stops triggered, liquidity absorbed
  3. Price reverts after exhaustion


The liquidity gate operationalises this by requiring that
the nearest sell-side pool is measurably closer than the
nearest buy-side pool before firing a SELL reversal.


Key finding: the liquidity direction alone (REVERSAL_LIKELY
vs CONTINUATION_RISK) did not predict outcome. The pool
distance gap in the 1.0-2.0 ATR range was the predictive
condition. This means structural clarity of the liquidity
map — not just direction — determines outcome.


CAB Track B (order block detection) is the next SMC
implementation. The order block is the candle where
institutional orders were placed before an impulsive move.
Price returning to that candle's range is a high-probability
re-entry point. Track B runs in shadow for W11 and W12
before any live consideration.


---


*This document governs W11 decisions. No code changes this week.
Measurement only. Evidence before action.*
---
