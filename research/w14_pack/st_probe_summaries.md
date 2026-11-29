# ST probe summaries (w13_st_probe, w13_st_probe2, w13_st_probe3)

Concatenation of the three W13 SuperTrend probe SUMMARY.md files, for the W14
analysis pack. Each section is verbatim from the source file; the only added text
is the file-header line before each section. Window Aug 17 → Oct 16 2026; times UTC.

---

# SOURCE FILE: research/w13_st_probe/SUMMARY.md

# w13_st_probe — SuperTrend (ST) forensic summary
Window Aug 17 → Oct 16 2026. Times UTC (MT5 report = true UTC; bot logs UTC+3, converted −3h).
ST = MT5 comment `SuperTrend Bot v2.2`. Report positions 632. Basis/sources: `INPUTS.txt`.
Hypothesis under test: *ST loses because it enters RANGING/EXHAUSTION and its fast DEAD-state exit (<1h) cuts trades.*

| Q | finding | n | confidence | caveat |
|---|---|---|---|---|
| Overall | WR 39%, net **+$89.16** over the 2-month window, but collapsing recently (Oct4+ **−$133**, W13 −$40.19) | 632 | med (report) | net only to Oct 16; floating excluded |
| 1 exit reasons | ST's **own** exits are net **positive**: DECAYING_TIMEOUT +485.81, DEAD\|ER_CHURN +163.18; DEAD\|ST_LINE_FLIPPED −20.98, DEAD\|SI_COLLAPSED −4.29. Dominant loss = **broker SL** −852.48 (236 tr, 11% WR, med 0.73h); broker TP +367.09 | 632 | med | "broker SL/TP" **`[INFERRED]`** from close≈final-SL/TP; 273 closes (43%) have no log line |
| 1 vs hypothesis | **NOT supported**: fast DEAD exits are not the bleed; stop-outs are. ST's exit logic nets ≈ +623 vs broker SL+TP −485 | 632 | med | depends on the SL/TP inference above |
| 2 DEAD timing | Only **18/101 (18%)** DEAD exits fire within 1 M30 bar; modal Bars=3 (58). Not "immediate flip" behaviour | 101 | med-high | Bars field present on 101 only |
| 3 entry quality | **No field separates winners from losers** — every top−bottom quartile $ diff has a 95% CI spanning 0 (best: cluster_consensus +1.46 [−2.23,2.09]) | 289–603 | med | eq_* only from Sep 14; descriptive, no gate claimed |
| 4 regime | RANGING loses (a −133.88 / ex-top3 −276.58; b −41.65 / −183.68). TRENDING looks positive but **flips negative ex-top3** (b +124.89 → −60.21). Two definitions (kpi M15 forming vs ST H4 closed) **disagree heavily** | 632 | low-med | separation is not robust — driven by top-3 trades (mostly XAUUSDm) |
| 5 symbol×regime | Only **XAUUSDm TRENDING** is large-positive (+150); most symbols are negative in every regime | 603 | low | `USTECm` absent; cells n<10 flagged |
| 6 direction | Execution is **BUY-dominated** (603 BUY vs 29 SELL). Oct4+ BUY −134.54. SELL *signal* counts **NOT AVAILABLE** (no flip/cur_trend lines in logs) | 632 | med / n/a | dead sell-branch cannot be evidenced |
| 7 session | LONDON worst (−56.30); ASIAN +68, NY_OVERLAP +58; hours 01 (−61) and 11 (−48.5, 12% WR) weak | 603 | low | session tag from ENTRY line |
| 8 MFE/MAE | Losers rarely worked: MFE_R mean 0.34; only **30%** of losers ever reached +0.5R, **3%** +1.0R. Winners give back 0.45R | 141 | low-med | only 372/632 have excursion rows; 141 computable, point-size `[INFERRED]` |
| 9 counterfactual | **NOT RUN** — needs M1 bars; terminal down, no restart allowed. UNANSWERED | — | n/a | blocks fixed-hold / SL-TP-only / line-flip comparison |
| 10 costs | commission+swap = **$0.00** on all 632 report rows | 632 | high | spread not quantified (no tick data) |
| 11 overlap | 144 30-min buckets hold ≥2 ST opens; cluster mean **$0.02** vs single-trade $0.32 — clusters unprofitable | 632 | low-med | 30-min bucketing heuristic |
| 12 sizing | Contract size / tick value **not in config.json**; $ risk not computable (terminal down). All min-lot 0.01 except ETHUSDm 0.10, USTECm 0.05 | 632 | med | proxy = vol × SL-distance only |

## Bottom line
The lead-architect hypothesis (fast DEAD exits on RANGING/EXHAUSTION entries) is **not** borne out by the exit-reason split: ST's own dead/decay logic is net-positive and rarely fires in <1h; the money is lost to **stop-outs** on entries that never worked (MFE<0.5R for 70% of losers). No entry-quality field cleanly separates winners from losers. The apparent "trending is good" signal is **not robust** (collapses when the top-3 trades / XAUUSDm are removed, and the two regime definitions disagree). No parameter or gate is proposed here — measurement only, per task scope.

## Not done / open (see `open_items_W13.md`)
- Q4c independent ADX/KER, Q8 M1 MFE/MAE, Q9 counterfactual, Part 3 independent ADX share: **all blocked** (MT5 terminal down; restart forbidden). Part 3 uses an ST-regime *substitute*.
- 43% of ST closes have no log line (broker-side exits) → exit-reason join capped ≈57%; only 289 trades carry ENTRY_QUALITY (from Sep 14).
- R2 IMMEDIATE_EXIT replay artifact does not exist (never run).
- 202 ghost-shadow writer silent since Oct 9 (`ghost_shadow_fills.csv` frozen; no W13 rows).

---

# SOURCE FILE: research/w13_st_probe2/SUMMARY.md

# w13_st_probe2 — SuperTrend (ST) bar-level follow-up
Window Aug 17 → Oct 16 2026. Times UTC. MT5 terminal 474167713 was **already up/logged in**; all data pulled read-only (no orders, no restart). Input: `research/w13_st_probe/st_trades.csv` (632 trades). Math basis: true `symbol_info` point/tick sizes (NOT inferred). sha256 of inputs in `INPUTS.txt`.

| Topic | finding | n | confidence | caveat |
|---|---|---|---|---|
| 1 M1 coverage | 100% of trades have M1 bars over entry→close+60min; none missing | 632 | high | terminal M1 history begins ~2026-08-16 22:01 UTC (covers all) |
| 2 MFE/MAE | winners MFE_R 1.50 / med 1.19, MAE_R 0.44; losers MFE_R 0.43 / med 0.23, MAE_R 0.94 / med 0.97 | 632 (247W/385L) | high | entry M1 bar included (≤1 min pre-entry price) |
| 2 losers worked? | losers reaching **≥+0.5R = 25.7%**, **≥+1.0R = 8.1%**; winners reaching ≥+1.0R = 59.9% | 385 / 247 | high | — |
| 2 timing | losers' time-to-MFE median **9 min** (early spike, then reversed); winners 56 min | 632 | med | bar-resolution |
| 3 fidelity | simulated "actual" R within ±0.25R of real R = **93.4% → counterfactual RELIABLE** | 632 | high | M1 bid close vs broker fill |
| 3 (a) old D1 decaying | mean ΔR **+0.07**, Δ$ +0.03; CI crosses 0 (except Sep23_Oct3 +0.21R) | 248 | low-med | only trades still open at open+60–72min; n small |
| 3 (b) new 2.5h gate | mean ΔR **+0.05**, Δ$ +0.58; CI crosses 0 | 36 | low | very small n |
| 3 (c) SL/TP-only | mean ΔR **−0.10** (Oct4+ **−0.28**, CI excl 0); worse than actual | 632 | med | SL-first tie-break on same-bar SL&TP; 3 unresolved |
| 3 verdict | ST's discretionary exits **add value vs pure SL/TP**; earlier timeouts ≈ neutral | 632 | med | (a)/(b) subsets are survivors (censored) |
| 4 stop-outs | 236 "broker SL" trades; deal history confirms **235 SL + 1 EXPERT**; report close == deal price | 236 | high | label reproduced from w13_st_probe rule |
| 4 original vs trailed | **183 closed at ORIGINAL SL**, **53 at a moved (trailed/BE) SL**, 0 ambiguous | 236 | high | "moved" = |final SL−orig SL|>5% risk |
| 4 timing/ATR | time-to-stop mean 0.86h / med 0.73h; SL = **2.15×ATR(M15)** / **1.58×ATR(M30)** at entry | 236 | high | Wilder(14) on last closed bar before entry |
| 4 whipsaw | **54.7%** touched the original entry price in the 30 min *before* stopping | 236 | med-high | M1 range touch |
| 5 independent ADX | only **ADX 25–35 profitable** (+285.69; ex-top3 +90.14; ex-XAU +80.02); 20–25 (−83.80) and >35 (−101.57) lose; <20 ≈flat | 632 | med | non-monotonic → fragile; hot bucket ≈ XAUUSDm trend trades |
| 5 independent ER | ER<0.2 gross +224.21 but **ex-top3 −7.59** (fragile); other buckets negative | 632 | low | secondary metric |
| 5 vs H4 label | ST's own "RANGING"+ADX<20 nets **+140** (n=184) — independent ADX does NOT confirm the H4 label's RANGING-loss story | 632 | med | two definitions disagree |
| 6 weekly ADX>25 vs $ | pooled Spearman **rho +0.16**; per-symbol mixed (BTC +0.74, EURGBPm +0.72, USDJPYm −0.71) | n=9/symbol (pooled 99) | low | **thin** — 9 weekly points, one 2-month window |

## Bottom line
With true bar data and broker deal history the ST picture is sharpened, not reversed: **losers mostly never work** (only ~26% ever reach +0.5R, 8% +1.0R) and stop out fast (median 0.73h) at a stop placed ~2 ATR(M15) away, very often after already returning to entry (54.7% whipsaw). The bot's own exits **beat** a pure SL/TP hold (ΔR −0.10 to −0.28 for SL/TP-only), and the old vs new timeout change is roughly neutral on survivors. The independent H1 ADX does **not** reproduce the "RANGING loses / trending wins" split — the only hot bucket (25–35) is essentially the XAUUSDm trend cluster and collapses ex-top3. No parameter/gate/config proposal is made here (scope: measurement only).

## Not done / limits
- Counterfactual (a)/(b) are conditional on surviving to the simulated exit; they are **censored** subsets (n=248 / 36), not whole-portfolio replays.
- Spread is not modelled (sim uses M1 bid OHLC; commission+swap were $0 on all 632).
- Weekly regime analysis is thin (9 weekly obs/symbol).
- 3 SL/TP-only sims unresolved within the 7-day cap; 1 of 236 "broker SL" deals closed by EXPERT not SL.

---

# SOURCE FILE: research/w13_st_probe3/SUMMARY.md

# w13-st-probe-3 SUMMARY — revealing *how* SuperTrend enters (FLIP vs CONTINUATION)

Task: classify each of the 632 `SuperTrend Bot v2.2` entries in the Aug 17 – Oct 16 2026 window as a
FLIP or a CONTINUATION by **replaying the bot's own signal code** on historically reconstructed M30 bars,
then measure whether the two entry types behave differently in outcome (whipsaw / MFE / P&L / timing).
**READ-ONLY.** No bot/config/process change, no restart, no `order_send`/trading call, no parameter or gate proposal.

All times are **UTC** (terminal/report basis).

---

## Method

- `st_engine.py` copies the signal code **verbatim** from `core/supertrend_bot.py`
  (sha256 `b0519e1d21f1…` == 2026-10-11 deployed snapshot): `calculate_supertrends` / `perform_clustering` /
  `check_volume_condition` / `generate_signal` / `_compute_efficiency_ratio`, plus a numpy re-implementation of
  the SuperTrend loop used for speed. `replay.py` asserts the numpy loop == the verbatim pandas loop
  (**equivalence max trend diff = 0, max output diff = 0.0**). No `SuperTrendBot` is instantiated, so the
  production logger / `logs/supertrend_*.log` is never opened by the probe.
- M30 history + a synthetic *forming* bar built from M1 (`research/w13_st_probe2/raw.pkl`) feed the engine.
- Two timing conventions were replayed and the more faithful selected:
  - **Variant A** — SuperTrend trend from the first ~30 s of the bar (faithful to the bot's per-bar cache), gate & close from the entry minute.
  - **Variant B** — everything from the entry minute.
- A signal is considered *reproduced* when the engine returns the same direction as the real trade at the entry minute.

## Step 2 — fidelity gate

| variant | reproduced | rate |
|---|---|---|
| **A (chosen)** | **547 / 632** | **86.6 %** |
| B | 543 / 632 | 85.9 % |

Best variant **≥ 85 % → the study is NOT labelled UNRELIABLE**. All 85 non-reproduced tickets are
CONTINUATION that did not fire at the entry minute (breakout high not exceeded) or were stopped by the volume
gate — **the engine never returned the opposite direction (0 opposite-direction cases)**. Weakest symbols:
USTECm 55 %, XAUUSDm 80 %. By era: pre_Sep23 85.3 %, Sep23-Oct3 89.2 %, Oct4+ 89.7 %.

**Effective-config confirmation.** Because `unified_runner.supertrend_thread` does *not* pass the factor /
KMeans / volume fields, the dataclass defaults apply. Re-running variant A with the per-symbol factors taken
from `config/config.json` reproduced only **463/632 = 73.3 %** (vs **86.6 %** with the defaults) — empirical
confirmation that the live bot used the **defaults** and that `config.json` ST-factor fields are dead config.

## Step 3/4 — FLIP vs CONTINUATION

Among the 547 reproduced trades: **CONTINUATION = 510, FLIP = 26, BOTH = 11**.
CONTINUATION is **BUY-only** (the `cur_trend == -1` sell branch is unreachable in the code); FLIP carries
both BUY (7) and SELL (19).

**Headline difference (weekly-block bootstrap, 2000 resamples):**

- mean R: FLIP −0.156 vs CONTINUATION −0.074 → diff **−0.082**, 95 % CI **[−0.195, +0.075]**
- mean $: FLIP −0.30 vs CONTINUATION −0.06 → diff **−0.24**, 95 % CI **[−2.75, +5.28]**
- Mann-Whitney U = 6607, z = −0.03, **p = 0.976**

→ **No statistically distinguishable outcome difference between FLIP and CONTINUATION.** Both are mildly
negative. The full type × era / × symbol / × session / × minutes-in-bar / × trend-age tables are in
`st_flip_vs_continuation.md`; no split is cherry-picked.

**Where trades lose (both types):** the dominant bleed remains the broker stop-out (probe 1/2), not the entry
branch — of reproduced trades, broker-SL/inferred exits are 10/26 FLIP and 219/510 CONTINUATION; DECAYING_TIMEOUT
makes up the rest (8 FLIP, 214 CONTINUATION). Whipsaw (price back through entry within 30 min of close):
**65 % FLIP vs 49 % CONTINUATION**. Original-vs-trailed stop split: FLIP 4/5, CONTINUATION 148/41.

## Step 5 — entry timing, extension, frequency

- **Timing (`st_entry_timing_extension.md`):** CONTINUATION enters *late* in the bar — 86 % in the last 15 min,
  median 22.6 min into the M30 bar; FLIP is spread out (median 13.6 min, 35 % in the first 5 min).
- **Extension at entry (ATR units from the ST line):** no monotonic relationship with outcome for either type
  (CONTINUATION quartile means −0.02 … −0.15 R); distance above the previous 3-bar extreme likewise flat.
- **Frequency (`st_signal_frequency.md`, bar-level proxy):** 481 FLIP + 1269 CONTINUATION = **1750 signals** vs
  **632 trades taken** (implied take-rate ≈ 36 %; the rest blocked by `max_positions=1`, the session gate and
  intra-bar repeats not counted here).

## Interpretation (no change proposed)

Reading the bot's own logic shows the 632 "ST entries" are **not one strategy**: ~93 % are BUY-only
CONTINUATION breakout add-ons, ~5 % are FLIPs (the only source of SELLs), and neither subtype is profitable
on its own in this window. The result is consistent with probe-1/probe-2: the loss lives in **what happens
after entry** (broker stop-outs, whipsaw), not in *which branch* produced the entry. **No parameter, gate,
config or code change is proposed.**

## Caveats / limits

- FLIP sample is small (n = 26) and trades are clustered (multiple entries per symbol/day); CIs are wide —
  the null result should be read as "not distinguishable", not "proven equal".
- Fidelity is 86.6 %, below 100 %: entry-minute bar-close vs live tick, volume-gate approximation
  (Σ M1 tick volume for the forming bar), and bar alignment account for the gap; all mismatches are
  non-firing, never wrong-direction.
- Frequency is a one-evaluation-per-closed-bar proxy; live re-checks every 30 s, so real signal counts are higher.
- K-Means in `perform_clustering` is seeded (`random_state=42, n_init=10`); no nondeterminism observed.

## Files produced (this folder)

`st_replay_fidelity.md`, `st_entry_types.csv` (632 rows), `st_flip_vs_continuation.md`,
`st_entry_timing_extension.md`, `st_signal_frequency.md`, plus scripts `st_engine.py`, `replay.py`,
`cfgtest.py`, `tables.py`, `timing_ext.py`, `freq.py`, and artefacts `st_replay_raw.csv`,
`prod_log_mtimes_before.txt`, `prod_log_mtimes_after.txt`.

## Compliance

- No production file was modified by this probe. All `logs/supertrend_*.log` were **append-only** during the run
  (size before → after grew; **0 shrink**; USTECm unchanged/stale since 2026-09-19). Any growth is the live bot's own.
- No trading call (`order_send`) and no MT5 mutation was issued; the engine only reads pandas/numpy frames.
- No credential was printed; `config.json` accounts block untouched.
