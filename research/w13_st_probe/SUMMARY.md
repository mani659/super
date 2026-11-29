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
