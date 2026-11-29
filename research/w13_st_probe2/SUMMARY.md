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
