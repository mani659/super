# CAB MASTER: Feature History & Decision Ledger

> **Purpose:** This file acts as the official institutional memory for the CAB Master trading system. It logs every active mechanism, every failed/scrapped experiment (and why it failed), and key architectural decisions to prevent repeating past mistakes.

---

## 🟢 1. Active & Proven Mechanisms (What We Keep & Why)

### 1. Data-Informed Regime Filters & Time-Gated Structural Breaches (`COMPRESSION_LOW` Optimizations)
* **Mechanism:** Enforcing a 6-hour age filter on `H1_STRUCT_BREACH` exits to prevent whipsaw chop kills, and integrating an intelligencia check to drop entries when `Macro_Risk_Sentiment == "RISK_OFF"` and `H1_ATR_State == "COMPRESSION_LOW"`.
* **Why It Works:** Empirical post-analysis of 257 ledger trades revealed that 79.7% of low-compression losses stemmed from premature structural exits under 6 hours, and hostile `RISK_OFF` low-volatility entries drained -14.62 R. Aligning code with these findings replaces rigid incubation restrictions with data-backed survival rules.

### 2. Completed Candle Sampling
* **Mechanism:** Entry signals in `signals.py` query strictly completed H4/H1 bars (`index 1` and `index 2`).
* **Why It Works:** Completely eliminates indicator repainting and mid-bar signal shifting. 

### 3. Multi-Module Decoupled Architecture
* **Mechanism:** Split monolithic execution into 9 core modules (`main`, `config`, `connection`, `utils`, `signals`, `execution`, `trade_manager`, `ledger`, and `analytics/intelligencia`).
* **Why It Works:** Eliminates circular dependency risks, allows isolated module debugging, and enables smooth feature additions without breaking order execution.

### 4. Immortal Python Watchdog Loop (`run.bat`)
* **Mechanism:** An external batch script runs `main.py` inside an infinite loop that auto-restarts the script instantly if an unhandled crash or network drop occurs.
* **Why It Works:** Guarantees 24/5 uptime without risking execution race conditions between Python and MetaTrader.

### 5. Market Intelligencia Logging (Enhanced – 30 Aug 2026)
* **Mechanism:** Captures ADX trend strength, H1 ATR volatility states (absolute + % of price), active session tags, Macro DXY/Risk proxies, **EntrySpreadPoints**, **EntryATR**, **EntryATR_Pct**, **ActiveSameDirection**, **ActiveCorrelated**, **TimeToMFE_Hours**, **TimeToMAE_Hours**, **BE_Hit**, and **Lock_Hit** flags at the exact second a trade is initiated / managed.
* **Why It Works:** Builds a rich dataset to replace speculative guesswork with data-driven optimization in Phase 2. The new fields specifically enable R-velocity analysis, true cost-of-spread measurement, trailing-gate effectiveness studies, and cluster-risk evaluation.

### 6. Pure Visual Dashboard Sentinel (`CAB_Engine_Dashboard.mq5`)
* **Mechanism:** MQL5 script attached to a single chart that strictly reads `cab_heartbeat.txt` and displays a clean GUI (`✅ ONLINE` / `❌ OFFLINE`).
* **Why It Works:** Gives instant visual confirmation of Python's health without risking order modification conflicts.

### 7. Config-Tethered Execution & Management
* **Mechanism:** Integration of a hard `MAX_SPREAD` liquidity filter in `execution.py` and dynamic, pair-specific `BE_GATE_R` and `LOCK_GATE_R` management targets in `trade_manager.py`.
* **Why It Works:** Prevents massive negative slippage by outright rejecting entries during toxic liquidity events (rollover, news). Additionally, rather than a static 1.0R trail for every asset, the engine dynamically secures break-even earlier on high-volatility pairs (like Gold/Crypto), preventing unnecessary full `-1.0 R` drawdowns on fast-moving assets.

---

## 🔴 2. Scrapped Experiments & Lessons Learned (What We Discarded & Why)

### ❌ Experiment 1: MQL5 Active Failover Trailing (`CAB_Global_Sentinel.mq5`)
* **Concept:** MQL5 would automatically take over trailing stops if Python missed a heartbeat for 60 seconds.
* **Result:** **Scrapped.** Failed miserably in live trading.
* **Why It Failed:** Caused severe race conditions and double-modification errors with the broker. When Python rebooted via `run.bat` while MQL5 was actively modifying stops, both engines fought over the same position ticket.
* **Rule Moving Forward:** MQL5 must **NEVER** handle order execution or stop modifications while Python is active. Python handles 100% of the trading lifecycle, while `run.bat` handles crash recovery.

### ❌ Experiment 2: Monolithic Script Architecture (`cab_master.py`)
* **Concept:** Running connection, execution, state memory, and logging inside a single 1000+ line Python file.
* **Result:** **Scrapped.**
* **Why It Failed:** Highly fragile. Modifying a single utility function carried a high risk of breaking position modification or trade closing logic.

### ❌ Experiment 3: Fixed-Pips / Rigid Profit Targets
* **Concept:** Setting hard stop-loss and take-profit values in fixed pips across all pairs.
* **Result:** **Scrapped.**
* **Why It Failed:** Ignored pair-specific volatility (e.g., Gold vs. EURUSD) and market regime shifts. Replaced with ATR-normalized risk distances and dynamic MFE/MAE trailing stops.

---

## 🏛️ 3. Architectural Decision Records (ADRs)

* **ADR-001 (Zero-Division Shields):** Every math utility (`calculate_lot`, `realized_r`) must feature hardcoded fallbacks to prevent runtime `ZeroDivisionError` crashes during illiquid market gaps.
* **ADR-002 (Offline Health Diagnostics):** Any structural or analytics code change must pass `python test_health.py` with zero errors before being deployed to a live environment.
* **ADR-003 (The Incubation Mandate):** Code logic must remain locked during incubation phases (50–100 trades). Strategy tweaks based on short-term winning/losing streaks are strictly prohibited until statistically validated via `ledger.csv`.
* **ADR-004 (Enhanced Logging – 30 Aug 2026):** Logging enhancements that do not alter trading decisions are permitted even during incubation, because richer data accelerates Phase 2 discovery without introducing look-ahead or curve-fitting risk.

---

## 🔧 Planned / Future Mechanisms

### 1. Partial-Close at R-Target (`PARTIAL_R`)
* **Status:** Config defined, not yet implemented.
* **Mechanism:** `PARTIAL_R` is defined per pair in `config.py` (e.g., 1.5 R for forex, 2.0 R for crypto). When implemented, the trade manager will close a configurable percentage of the position once the running R-multiple reaches this threshold, securing partial profit while leaving the remainder to run.
* **Why It's Deferred:** Requires a statistically validated R-threshold determined from MFE/MAE data collected during Week 4 enhanced logging. Premature implementation risks locking in sub-optimal partial-close levels. The `PARTIAL_R` values in `config.py` are placeholders pending that analysis.
* **Dependency:** Week 4 `TimeToMFE_Hours` data will reveal the optimal R-level at which partial closes add the most value across pair types.

---

## 🔬 Week 2 / Week 3 Empirical Observations (Locked)

**Status:** Observed in live forward-testing. Code remains locked pending further data accumulation with the new logging fields.

**1. The Directional Disparity:**
* Long positions demonstrated a heavy statistical edge (64.5% win rate in strong week), while Short positions dragged system performance (33.3% win rate overall).
* Hypothesis: The macro environment may be heavily skewed, or the `H4_MACRO_SELL` inversion logic requires a stricter structural confirmation than the buy side.

**2. Asset Friction on GBP Pairs:**
* High-volatility pairs (BTCUSDm, XAUUSDm, USTECm) thrived under the dynamic trailing lock. Traditional GBP pairs (GBPUSDm, EURGBPm) accounted for the heaviest systemic bleed.
* Hypothesis: Current `BE_GATE_R` or H4 entry parameters may be incompatible with the intraday chop characteristics of the British Pound in the current regime.

**3. The ADX Momentum Bands:**
* ADX < 20 remains a consistent trap.
* ADX 30–50 carried most of the positive expectancy in the strong week.
* ADX > 50 was less reliable than previously believed once outliers were examined.

**4. Week-over-Week Variance (Critical):**
* W33 (17–21 Aug): 61.5% WR, +35.8 R (heavily outlier-driven by one USTECm +17.2 R and one BTC +10.8 R).
* W34 (25–28 Aug): 38.1% WR, –2.5 R.
* Conclusion: The 55–61% “breakthrough” was not a new baseline; the system reverts toward mid-30s / low-40s win rate when large outliers are absent.

---

## v18.7 — Vol-Group Management + Path Logging (5 Sep 2026)

**Classification:** Demo experiment — management threshold split + observation-layer path clocks.

**What changed:**

Management thresholds (BE_GATE_R, LOCK_GATE_R, H1_MIN_HOURS) are
now split by volatility group. Entry logic, signals, pair list, risk %,
and trailing formula are unchanged.

| Pair | VolGroup | BE_GATE_R | LOCK_GATE_R | H1_MIN_HOURS |
|------|----------|-----------|-------------|--------------|
| XAUUSDm | HIGH | 0.5 | 1.0 | 6.0 |
| BTCUSDm | HIGH | 0.5 | 1.5 | 6.0 |
| ETHUSDm | HIGH | 0.5 | 1.5 | 6.0 |
| USTECm | HIGH | 0.5 | 1.0 | 6.0 |
| USOILm | HIGH | 0.5 | 1.0 | 6.0 |
| XAGUSDm | HIGH | 0.5 | 1.2 | 6.0 |
| EURUSDm | LOW | 0.5 | 0.8 | 12.0 |
| GBPUSDm | LOW | 0.5 | 0.8 | 12.0 |
| USDJPYm | LOW | 0.5 | 0.8 | 12.0 |
| EURGBPm | LOW | 0.5 | 0.8 | 12.0 |
| AUDNZDm | LOW | 0.5 | 0.8 | 12.0 |

**Path clock columns added to ledger CSV:**

- TimeTo0_3R_Hours — hours from open when peak_r first reached 0.3
- TimeTo0_5R_Hours — hours from open when peak_r first reached 0.5
- TimeToMAE_0_5_Hours — hours from open when MAE first hit –0.5R
- VolGroup — HIGH or LOW
- H1_MinHours_Config — pair\'s H1_MIN_HOURS value

Path clocks are pure observation. They do not trigger any trade action.
The objective is to measure winner vs loser path characteristics after
entry and identify early-differentiation signals.

**Rationale:** See decision_log_2026-09-05.md. LOW-vol pairs rarely
reached the old 1.0R lock gate. Lowering BE to 0.5R and lock to 0.8R
for LOW-vol gives them a faster path to break-even and trailing. HIGH-vol
lock values are unchanged; only BE is lowered to 0.5R.

**Files touched:** config.py (VOL_GROUPS dict, get_vol_group helper,
per-pair H1_MIN_HOURS, updated BE/LOCK values), 	rade_manager.py
(path clock logic, H1_MIN_HOURS read), ledger.py (3 state dicts, 5
CSV columns, cleanup). Zero entry logic changes.

## [observation] - 2026-09-19 (LTF Research Logging Segment 1: Sep 13–19)

### Runtime Behaviour — No Code Changes
- LTF structure research logging active since ~13 Sep 2026 (Phase 1–2).
- Three M15 flags (liq_swept_prior, fvg_with_signal, dist_next_pool_atr) wired into ledger.py and intelligencia.py.
- All 11 pairs active. No entry logic changes.

### Segment 1 Results (MT5 account 260714012, magic 999555)
- 45 closed trades, net ≈ –$324 (20W/25L). Improved from –$929 prior week.
- BROKER_SL cohort: n=12, –$584, avgR –0.75R. BE never armed on these trades.
- BE_Hit=True trades: net +$504. BE_Hit=False trades: net –$791. Management split dominates.
- Exit mix: H1_STRUCT_BREACH 13, BROKER_TP 12, BROKER_SL 12, OPP_H4_SIGNAL 6, STAGNATION_DECAY 2.

### LTF Flag Outcomes
- **LiqSweptPrior:** All-zero on every row. No information. Telemetry issue — diagnose before using.
- **FvgWithSignal:** Fvg=1 worse in $ than Fvg=0 on this sample. No live filter justified.
- **DistNextPoolAtr:** <0.1 ATR bucket least bad / slightly green; farther buckets weaker. Hint only — n too small for statistical significance.
- **Phase 3 threshold NOT met** (need ≥80 closes with valid LTF fields or 4 weeks from 13 Sep).

### Key Observation
Logging pipeline works — all three LTF columns populate on new entries. No proof for promoting any flag to a live gate. LiqSweptPrior all-zero is a telemetry issue, not a trading signal.

## [observation] - 2026-09-26 (Post-gate Segment 2: Sep 20–25)

### Runtime Behaviour — No Code Changes
- Segment 2: 51 positions closed in window, net ≈ +$22 (Seg 2 stopped
  the bleeding; ~flat). Count basis: 50 opened in window + 1 EURGBPm
  carry-over opened pre-window (+$33.25, closed Sep 21).
- No entry-logic changes. No live filters from LTF flags. No ZR,
  no flip, no ATR-breakout live, no standalone Grid copy.

### LTF Flag Outcomes (descriptive only)
- LiqSweptPrior still all-zero → treat as broken telemetry.
- FVG/Dist: no bin shows a promotable edge → nothing promoted.

### Key Observation
[observation] 2026-09-26 — Post-gate multi_pair n=96, net ≈ −$302
(Seg2 ≈ +$22). BROKER_SL primary drag. LTF flags: Liq still 0;
FVG=1 not better; no live filters.

## [observation] - 2026-10-03 (Week 27 Sep–3 Oct)

### Runtime Behaviour — No Code Changes
- This week: n=57 closes, net ≈ −$371 (29W/28L approx, WR ≈ 53%).
  Full post-gate: n≈153, net ≈ −$0.67k.
- BROKER_SL primary drag (n=16, ≈ −$845). BE_Hit split persists
  (True +$650 vs False −$1,022).
- No entry-logic changes. No live LTF filters. No ZR, no flip,
  no ATR-breakout live, no standalone Grid copy.

### Key Observation
[observation] 2026-10-03 — Week 27 Sep–3 Oct: n=57, net ≈ −$371.
BROKER_SL primary drag; BE_Hit split persists. Full post-gate
≈ −$0.67k. LTF: Liq still 0; no live filters. Next week status quo.

### Key Observation
[observation] 2026-10-10 — Week 4–9 Oct: n=42, net ≈ +$444. Post-gate ≈ −$0.23k. BE_Hit split persists. Pair drag: GBP/EURGBP/USOIL; carry: BTC/USTEC. Weekday: Thu best / Fri worst on sample — not a live filter. LTF: Liq still 0. Next week status quo; after week graded options A–D (no automatic full retire).

## v18.8 — Competition Week 1: Pair Pause + Half-Risk (17 Oct 2026)

**Classification:** Universe + risk policy change. **Zero entry-signal change.**

**What changed**

| Item | Action |
|------|--------|
| GBPUSDm (post-gate ≈ −$239) | `PAUSED_SYMBOLS` — no new entries, open tickets still managed |
| XAUUSDm (post-gate ≈ −$223) | `PAUSED_SYMBOLS` — no new entries, open tickets still managed |
| USOILm (post-gate ≈ −$149) | `RISK_MULTIPLIER = 0.5` — half risk, rules otherwise identical |
| EURUSDm, BTCUSDm, ETHUSDm, USTECm, XAGUSDm, AUDNZDm, USDJPYm, EURGBPm | Unchanged, full current rules |

**Rationale:** post-gate is only ≈ +$295 after two green weeks and the process is
still BE_Hit-driven (BE_Hit True pays, BE_Hit False / BROKER_SL bleeds). The first
competition move is to remove the tax (worst pairs) and shrink the third-worst
instead of rewriting the signal. Same class of decision as the standalone bot's
pair retirement: universe policy, not curve-fit entry math. Full brief in
`docs/competition_week1_multipair.md`.

**Unchanged:** entry signal (`check_h4_inversion`), BE_GATE_R / LOCK_GATE_R /
H1_MIN_HOURS vol-group split, HALF_RISK_AFTER_HOURS, SYMBOL/PORTFOLIO loss caps,
MAGIC_NUMBER 999555, LTF log-only flags, single-leg inversion (no CAB grid copy).

**Files touched:** `config.py` (PAUSED_SYMBOLS, RISK_MULTIPLIER, `is_paused()`,
`get_risk_percent()`), `execution.py` (`[PAUSE]` gate after the signal check;
`[HALF_RISK]` sizing), `main.py` (`[POLICY]` startup line). `trade_manager.py`,
`ledger.py`, `signals.py` untouched.

**Frozen** for the trading week after deploy — no mid-week second change.

## v18.9 — Competition Week 2: frozen Week 1 policy (24 Oct 2026)

**Classification:** Documentation / observation update. **No code or policy change.**

**Week 1 result (17–23 Oct):** 36 closes, ≈ −$358, 18W/18L. BE_Hit was 16 True / 20
False. Exit mix: H1_STRUCT_BREACH 11, BROKER_TP 10, BROKER_SL 8, OPP_H4_SIGNAL 7.
GBPUSDm and XAUUSDm remained paused with no closes. USOILm half-risk produced six
closes at ≈ −$72. EURGBPm ≈ −$240 and EURUSDm ≈ −$173; other active symbols were an
approximate +$127 residual in aggregate.

**Decision:** retain the Week 1 policy for Competition Week 2: GBPUSDm/XAUUSDm remain
paused, USOILm remains ×0.5 risk, and all other rules remain unchanged. The policy
contained the targeted universe and oil exposure; overall edge remains weak. No
mid-week code changes, no LTF live gates, and no CAB Smart Recovery copy.

**References:** `docs/week_Oct17_23_summary.md`, `docs/next_week_plan_multipair.md`,
and `docs/session_handoff.md`.

## v18.10 — Competition Week 2 result + Week 3 freeze (1 Nov 2026)

**Classification:** Documentation / observation update. **No code or policy change.**

**Week 2 result (25 Oct – 1 Nov):** 29 closes, ≈ +$435 (ledger: +$434.95), 18W/11L.
BE_Hit split persists: 15 True / +$708 vs 14 False / −$273. Exit mix: BROKER_TP 11
(≈ +$601), H1_STRUCT_BREACH 8 (≈ +$6), BROKER_SL 5 (≈ −$179), STAGNATION_DECAY 3,
OPP_H4_SIGNAL 2. GBPUSDm and XAUUSDm had zero closes — pause held two weeks running.
USOILm half-risk produced 3 small closes (vols 0.02–0.03) at ≈ −$32: the ×0.5
multiplier contained the drag. By-symbol: AUDNZDm ≈ +$521, EURUSDm ≈ +$54; mild drags
BTCUSDm ≈ −$73, ETHUSDm ≈ −$37, USOILm ≈ −$32, EURGBPm ≈ −$15.

**Outlier caveat:** the green week was driven in large part by one AUDNZDm BROKER_TP
of ≈ +$559 on 28 Oct. Same frozen policy as Week 1 (≈ −$358 / 36 closes) produced the
opposite sign — a single large outlier is not a new edge baseline, consistent with the
W33/W34 reversion lesson above. Post-gate running net since 13 Sep: ≈ +$372 (n=302).

**Decision:** retain the identical policy for Competition Week 3 — GBPUSDm/XAUUSDm
remain paused, USOILm remains ×0.5 risk, all other rules unchanged. No code changes,
no LTF live gates, and no CAB Smart Recovery copy (CAB is a separate book; it moves to
Smart Recovery v1.1 on its own tracker). End-of-week-only Week-4 candidate: if red and
BROKER_SL + H1_STRUCT_BREACH dominate, paper a manage-side path cut (earlier flatten
at MAE ≤ −0.5R with BE not armed within H1_MIN); no automatic implementation.

**References:** `docs/week_Oct25_Nov1_summary.md`, `docs/next_week_plan_multipair.md`,
and `docs/session_handoff.md`.

## v18.11 - Competition Week 3 result + early-flatten counterfactual verdict (7 Nov 2026)

**Classification:** Documentation / observation update. **No code, config, pause-list or
risk change. No CAB-repo change.**

**Week 3 result (2 - 7 Nov):** 25 closes, net **+$206.08**, WR 56.0% (14W/11L).
BE_Hit split persists: 13 True / **+$597.52** vs 12 False / **-$391.44**. Exit mix:
BROKER_TP 8, H1_STRUCT_BREACH 7, BROKER_SL 6 (**-$312.70**), OPP_H4_SIGNAL 4.
GBPUSDm and XAUUSDm had zero closes - pause held a third consecutive week. USOILm
x0.5 held: 3 closes (vols 0.01-0.03, avg entry risk ~$54.6 vs USTEC $76.6 / BTC $38.0
peers - consistent with the throttle), net **+$229.30**, the week's largest symbol
contributor. By-symbol: ETHUSDm +$78.35, XAGUSDm +$29.30, EURUSDm +$17.16 versus
EURGBPm **-$132.29**, USDJPYm -$19.39.

**Outlier caveat (non-evidence week):** top ticket USOILm 2696076298 (+$149.24,
+3.49R) = **72.4% of the week net**; strip it and the remaining 24 closes are
roughly -$56. Third week of the same frozen policy with alternating signs
(W1 -$358 / W2 +$435 / W3 +$206) - policy noise, not edge. Edge remains NOT claimed.
Post-gate running net since 13 Sep: **+$577.88** (n=327).

**Early-flatten counterfactual (pre-registered, 7 Nov 2026):**
`docs/research_early_flatten_counterfactual_2026-11-07.md` +
`research/early_flatten_cf.py` (read-only). "Hope dies -> flatten at -0.5R after
H1_min hours, BE never hit": eligible n=20 of 327, actual -$483.32 vs CF -$508.97,
delta **-$25.66**; sensitivity -0.4R +$56.36 / -0.6R -$50.91 (sign not stable);
1-of-9 week sign flips (would have killed the week-39 EURGBPm rescue). Structural
finding: BROKER_SL rows in the eligible set close at exactly -0.50R - the stop level
IS the flatten level, so the rule only re-times an existing cut.
**V2 verdict: do NOT propose live early-flatten. No live deploy.**

**Decision:** Competition Week 4 (Nov 8-14) runs the identical freeze: GBPUSDm/
XAUUSDm paused, USOILm x0.5, all other rules unchanged; no code, no new pauses
unless the operator later names one. Manage-side ideas are design-freeze-gated
only. Method note for future studies: the first CF draft had a sign error
(`-thresh x risk` produced a phantom +$992 delta); corrected per the owner's
formula `CF_USD = thresh x EntryRiskMoney` (negative).

**References:** `docs/week_Nov2_7_multipair_summary.md`, `docs/next_week_plan_multipair.md`,
`docs/session_handoff.md`, `docs/research_early_flatten_counterfactual_2026-11-07.md`.


## v18.12 - Competition Week 4 result + Week 5 freeze (14 Nov 2026)

**Classification:** Documentation / observation update. **No code, config, pause-list,
risk-multiplier or CAB-repo change.**

**Week 4 result (8 - 14 Nov):** 28 closes, net **+$935.18**, WR 46.4% (13W/15L).
BE_Hit split persists and widens: 13 True / **+$1,490.76** vs 15 False /
**-$555.58**. Exit mix: H1_STRUCT_BREACH 8, BROKER_SL 7, STAGNATION_DECAY 5,
BROKER_TP 5, OPP_H4_SIGNAL 3. GBPUSDm and XAUUSDm had zero closes - pause held a
**fourth** consecutive week. USOILm x0.5 held: 4 closes (vols 0.02-0.04), net
**+$8.30**. EURGBPm was the drag: 5 closes **-$254.79** (worst symbol). By-symbol
green: EURUSDm +$408.16, ETHUSDm +$273.32, AUDNZDm +$115.64, USDJPYm +$113.34,
BTCUSDm +$111.84, USTECm +$98.87, XAGUSDm +$60.50.

**Outlier caveat (milder, still non-evidence):** top ticket ETHUSDm 2722149097
+$298.15 = **31.9% of the week net** - below the W2/W3 ~72% concentration but above
the strict outlier rule; green spread over 8 positive symbols, yet WR < 50% means
BE/late management carried the week, not entry accuracy. Four weeks under the
identical frozen policy: W1 -$358 / W2 +$435 / W3 +$206.08 / W4 +$935.18 -
alternating-sign policy noise, not edge. Post-gate running net since 13 Sep:
**+$1,513.06** (n=355). Edge NOT claimed; no live deploy inferred from this green.

**Early-flatten:** still **V2 - not live**
(`docs/research_early_flatten_counterfactual_2026-11-07.md`; eligible n=20,
delta -$25.66 at -0.5R, threshold-sign unstable). No new study this pass.

**Watch item (paper-only):** EURGBPm repeat drag (-$254.79, W4 worst). A *named*
EURGBP pause or x0.5 candidate may be taken to the operator if the drag continues -
NOT auto-live, NOT this week, no algorithmic pause.

**Decision:** Competition Week 5 (15-21 Nov) runs the identical freeze: GBPUSDm/
XAUUSDm paused, USOILm x0.5, all other rules unchanged; no code, no new pauses
unless the operator later names one.

**References:** `docs/week_Nov8_14_multipair_summary.md`,
`docs/next_week_plan_multipair.md`, `docs/session_handoff.md`, and the CAB twin
week `Super/docs/week_Nov8_14_v11_measurement.md`.


## v18.13 - Competition Week 5 result + Week 6 USTEC/EURGBP x0.5 (21 Nov 2026)

**Classification:** Week 5 = documentation / observation. Week 6 = **owner-named
universe/risk pass** (code + config + tests this pass). No CAB-repo change.

**Week 5 result (15 - 21 Nov):** 21 closes, net **-$329.79**, WR 42.9% (9W/12L).
BE_Hit split: 9 True / **+$279.54** vs 12 False / **-$609.33**. Exit mix:
H1_STRUCT_BREACH 8, BROKER_SL 6 (**-$404.19**, 4 at -1.00R, 2 at ~-0.50R),
BROKER_TP 4, OPP_H4_SIGNAL 3. GBPUSDm and XAUUSDm had zero closes - pause held a
**fifth** consecutive week. USOILm x0.5 held: 2 closes (vol 0.03), net **+$3.84**.
USTECm was the week's drag: 3 closes, 3/3 BE_False, **-$183.00**. By-symbol:
XAGUSDm +$94.60, ETHUSDm +$14.07, USOILm +$3.84, BTCUSDm -$9.58, AUDNZDm -$17.99,
EURUSDm -$99.53, USDJPYm -$132.20; EURGBPm no closes. Broad loss, not one accident:
best ticket XAG +$140.80 covers 42.7% of the loss, ex-it **-$470.59**. No EDGE read
in either direction - a red week is as uninformative as a green one. Post-gate
running net since 13 Sep: **+$1,183.27** (n=376).

**NON-EVIDENCE note:** the long-run positive is a BE-management spread, not entry
accuracy - all-time 194 BE_False closes lose **-$6,063.80 = 96.2% of gross losing
dollars**. Five weeks of one policy alternate sign: -358 / +435 / +206 / +935 / -330.

**Decision - Competition Week 6 (22-28 Nov), owner-named, NOT a pure freeze:**
- `config.py`: `RISK_MULTIPLIER = {"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`
  (USTECm + EURGBPm added); `PAUSED_SYMBOLS` unchanged - `["GBPUSDm", "XAUUSDm"]`.
- `main.py`: `policy_line()` derives and logs the exact live build at startup:
  `[POLICY] Competition W6 | paused=GBPUSDm,XAUUSDm | half-risk=USOILm,USTECm,EURGBPm x0.5`
- `execution.py`: comment/log-text only - pause gate, `get_risk_percent()` sizing for
  all symbols, `[HALF_RISK]` logging and order-request shape are unchanged.
- Rationale: EURGBPm is the competition-era worst (15 closes **-$642.32**; 13 BE_False
  **-$668.60**; dragged W1/W3/W4); USTECm was W5's worst (3/3 BE_False, -$183.00) and
  its all-time +$20.44 is smaller than its BE_False hole (-$582.46). Half risk contains
  a drag; it cannot turn a negative pair positive.
- **Kill / Week-7 candidate (end of week only):** if USTECm or EURGBPm still dominates
  BE_False after W6 (individually worse than -$150 BE_False, or still the top-2 BE_False
  drag in a red week) -> **named full-pause decision** at week close. No mid-week pause,
  no automatic rule.

**Verification:** new `test_competition_week6.py` **44/44** (universe/risk build,
exact POLICY line, zero GBP/XAU orders, USTEC/EURGBP/USOIL lots at 0.2 vs EURUSD 0.4,
BTC 0.17 base risk, spread/RISK_OFF/bar-lock gates, and a paused GBP ticket still
reaching its BE stop through `manage_open_trades()`); `test_competition_week1.py`
**30/30**; `test_health.py` green; `py_compile` clean on touched modules.

**Unchanged:** entry signal, SL distance, BE/LOCK/vol-group thresholds, spread gate,
RISK_OFF filter, loss caps, MAGIC_NUMBER, order-request shape. No early-flatten live
(V2 verdict stands), no ADX entry gate, LTF log-only, no CAB Smart Recovery copy.

**References:** `docs/week_Nov15_21_multipair_summary.md`,
`docs/next_week_plan_multipair.md`, `docs/session_handoff.md`, and the CAB twin week
`cab/docs/week_Nov15_21_v11_measurement.md`.

## v18.15 - Week close 30 Nov-5 Dec + W6 retain (6 Dec 2026)

**Classification:** Documentation / observation. **No code or policy constant
change.** Zero `.py` mtime or hash changes.

**Week result (30 Nov – 5 Dec, ledger):** 42 closes, net **+$175.02**, WR 59.5%
(25W/17L). BE_Hit split: 22 True / **+$662.18** vs 20 False / **−$487.16**.
Exit mix: BROKER_SL 9 (**−$381.78**), BROKER_TP 11 (+$319.16),
H1_STRUCT_BREACH 18 (+$303.11), OPP_H4_SIGNAL 4 (−$65.47). GBPUSDm and
XAUUSDm had zero closes — pause held. Half-risk: USOILm +$43.20 (6 closes,
0.02–0.04), USTECm −$100.17 (5 closes), EURGBPm −$9.51 (5 closes). By-symbol
drags: AUDNZDm −$168.54 (worst), USTECm −$100.17, USDJPYm −$49.76; helps:
XAGUSDm +$152.15, EURUSDm +$148.10, ETHUSDm +$129.17. Post-gate running net
since 13 Sep: **+$1,101.27** (n=456). Small green week; edge not claimed;
BE_False + SL = structural bleed.

**Decision — retain Competition W6 policy through next weekend close:**
- `PAUSED_SYMBOLS` unchanged: `["GBPUSDm", "XAUUSDm"]`.
- `RISK_MULTIPLIER` unchanged: `{"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`.
- No new pauses or half-risk names mid-week; all other rules frozen.
- Rationale: half-risk names still need more evidence (USTEC +$60.49 in W6 then
  −$100.17 this week; EURGBP contained at −$9.51); the GBP/XAU pause still
  holds; a small green week does not justify mid-sample churn while CAB runs D1
  separately. Kill/pause is **end-of-week only**: if a half-risk name or AUDNZDm
  still dominates BE_False (worse than −$150, or top-2 BE_False drag in a red
  week), the next step is a **named full pause**, not another re-size.

**Competition framing (honest):** CAB standalone led recent windows on raw $
(scrape+D1 book). multi_pair does **not** respond by copying CAB. Win criteria
for this book: contain BE_False bleed, hold pause discipline, improve
symbol-level drag — not weekly $ vs CAB.

**Kill / escalate only at week close:** if after next week a half-risk name
still dominates BE_False (e.g. worse than −$150 in-week or top-2 BE_False drag
in a red/flat week), owner candidate is a **named full pause** at the following
week close — not another resize, not a new strategy.

**No early-flatten / no new entry filters** from prior research (early-flatten
CF rejected, V2 verdict stands).

**Unchanged:** entry signal, SL distance, BE/LOCK manage, spread gate, RISK_OFF
filter, loss caps, magic, order-request shape. No CAB D1/CHOP_LOSS or Smart
Recovery copy.

**References:** `docs/week_Nov30_Dec5_multipair_summary.md`,
`docs/next_week_plan_multipair.md`, `docs/session_handoff.md`.

---

## v18.14 - Competition Week 6 result + policy retain (29 Nov 2026)

**Classification:** Documentation / observation. **No code or policy change this pass.**
Zero `.py` mtime or hash changes.

**Week 6 result (22 - 28 Nov, ledger):** 38 closes, net **-$257.02**, WR 52.6%
(20W/18L). BE_Hit split: 20 True / **+$398.77** vs 18 False / **-$655.79**. Exit mix:
BROKER_SL 9 (**-$483.05**, 7 at -1.00R, 2 at ~-0.50R), BROKER_TP 14 (+$223.78),
H1_STRUCT_BREACH 8 (+$106.74), OPP_H4_SIGNAL 7 (-$104.49). GBPUSDm and XAUUSDm had
zero closes - pause held a **sixth** consecutive week. Half-risk: USTECm **+$60.49**
with **0 BE_False** (3 closes, avg risk $38.70 vs $76.69 pre-W6); EURGBPm **-$39.46**
with 4 BE_False **-$121.10** (6 closes, avg risk $46.47 vs $85.46); USOILm -$8.83.
Broad red week: 6 of 9 symbols negative, worst AUDNZDm -$133.61, best EURUSDm +$99.00
(ex-best -$356.02). Ledger export ends **27 Nov**; statement stamp 2026.11.28 12:43
cross-checks **-$257.40** ($0.38 commission/swap gap). Post-gate running net since
13 Sep: **+$926.25** (n=414). No edge read in either direction.

**Decision - retain Competition W6 policy through ~Dec 5 / next weekend close:**
- `PAUSED_SYMBOLS` unchanged: `["GBPUSDm", "XAUUSDm"]`.
- `RISK_MULTIPLIER` unchanged: `{"USOILm": 0.5, "USTECm": 0.5, "EURGBPm": 0.5}`.
- No new pauses or half-risk names mid-week; all other rules frozen.
- Rationale: one week of half-risk evidence is not a verdict (USTEC improved,
  EURGBP contained not cured); the GBP/XAU pause still holds; two soft-red weeks
  (W5 -$329.79, W6 -$257.02) do not justify mid-sample churn while CAB runs D1
  separately. Kill/pause is **end-of-week only**: if a half-risk name still
  dominates BE_False (worse than -$150, or top-2 BE_False drag in a red week), the
  next step is a **named full pause**, not another re-size.

**Unchanged:** entry signal, SL distance, BE/LOCK manage, spread gate, RISK_OFF
filter, loss caps, magic, order-request shape. No CAB D1/CHOP_LOSS or Smart
Recovery copy.

**References:** `docs/week_Nov22_28_multipair_summary.md`,
`docs/next_week_plan_multipair.md`, `docs/session_handoff.md`, and the CAB twin
`cab/docs/d1_chop_loss_gate_design_freeze.md`.

---
### P0 — NEWS_BLOCK entry-only (19 Dec 2026)
- **Config:** `NEWS_BLOCK_ENABLED = True`, `NEWS_BLOCK_PAD_MIN = 45`,
  `NEWS_BLOCK_WINDOWS_UTC` (operator-maintained UTC windows; empty list = never
  blocks). Helpers `news_block_active(now_utc)` / `news_entry_blocked()`.
- **Scope:** new entries only — no flatten/close of open positions. Gated in
  `execution.execute_entries()` after the pause gate, before any `order_send`;
  `[NEWS_BLOCK] {sym} skip — news window active` logged once per symbol per
  window (throttled). `trade_manager.py` untouched — open tickets still managed.
- **Startup proof:** `[POLICY] Competition W6 | ... | NEWS_BLOCK=on`.
- **Non-goals:** no CAB airbag/D1/Smart Recovery copy, no auto calendar fetch,
  no pause/risk/signal/manage changes, no flatten of open risk.

---
### Observation — week close Dec 14–19 2026 (docs only, no code)
- **Window:** CloseTime ∈ `[2026-12-14, 2026-12-20)`, account 260714012,
  ledger `cab_performance_ledger.csv`.
- **Result:** n=38, net **+$423.04**, 22W/16L; BE True **+$932.52** (20) /
  BE False **−$509.48** (18).
- **Exit mix:** H1_STRUCT_BREACH 12 · BROKER_TP 11 · BROKER_SL 9 (**−$401.82**) ·
  OPP_H4_SIGNAL 6.
- **Pause held:** GBPUSDm **0** closes · XAUUSDm **0** closes.
- **Half-risk cohort:** USOILm n=7 **+$81.68** (avg risk ~$40) · USTECm n=5
  **+$8.69** · EURGBPm n=3 **−$18.22**.
- **By symbol (approx):** USDJPY +$233 · EURUSD +$88 · USOIL +$82 · ETH +$76 ·
  USTEC +$9 · XAG −$5 · AUDNZD −$14 · EURGBP −$18 · BTC −$28.
- **Daily:** 14 +$49 · 15 +$95 · 16 −$94 · 17 +$362 · 18 +$11.
- **Post-gate since 13 Sep (approx):** n≈509 · ~+$1,066.
- **NEWS_BLOCK:** live (entry-only, pad 45 min, `NEWS_BLOCK=on` on POLICY line);
  windows may still be empty until operator fills them — not yet combat-tested.
- **Honest framing:** BE_True pays; BE_False + BROKER_SL is the bleed.
  Green week = management + one strong day (17 Dec) — not a new entry edge.
  Edge not claimed; dual-book note: CAB standalone same window n=12 / +$1,907.97 /
  12W0L (separate book; dollar race is not the score).
- **Decision:** Retain W6; NEWS_BLOCK stays live; kill/pause at week close only.

