# Counterfactual study - 'hope dies -> flatten early' (multi_pair, READ-ONLY)

**Date:** 2026-11-07. **Ledger:** `cab_performance_ledger.csv` (stamp 2026-11-07 06:59, n=327 rows, first close 2026-09-13 22:38:23). **No live code, config, pause-list or CAB-repo change** - read-only research.

## Rule freeze (exact, per owner prompt)

Eligible at first time T iff ALL hold: (1) `BE_Hit == False` for the whole life; (2) `MAE_Trough_R <= -0.5` (first -0.5R path touch); (3) hours since open >= `H1_MinHours_Config` (fallback HIGH=6h / LOW=12h). Counterfactual exit at **-0.5R**: `CF_USD = -0.5 x EntryRiskMoney` (`RiskSource` = ENTRY_TRACK for all 327 rows - reliable, so 0 rows skip on risk grounds). Control = `Realized_USD`. Delta = CF - actual (positive = early flatten would have helped).

## Verdict rules (pre-registered before interpreting)

- V1: post-gate eligible delta clearly positive AND same sign at -0.4R/-0.6R sensitivity -> candidate for a FUTURE design freeze (not auto-live). Operationalised BEFORE looking at results: 'clearly positive' = delta >= $250; '~0' = -$150 < delta < +$150.
- V2: delta ~0 or negative -> do NOT propose live early-flatten.
- V3: if most of the help is one symbol -> symbol tax, not a global rule.
- V4: this study alone does NOT authorize live deploy.

Window note: the whole ledger is already post-gate (first close 2026-09-13 22:38 >= 2026-09-13), so post-gate == full ledger (n=327); the secondary full-ledger view is identical.

## 1. Eligible set (threshold -0.5R)

- Eligible n = **20** of 327 post-gate trades; skipped = 307 (breakdown below; no risk-source skips).
- Actual net of eligible set vs counterfactual net:

| measure | value |
|---|---|
| actual net (control) | $-483.32 |
| CF net (flatten at -0.5R at T) | $-508.97 |
| delta CF-actual | **$-25.66** |
| avg per trade actual / CF / delta | $-24.17 / $-25.45 / $-1.28 |
| n / window label | post-gate n=327 (CloseTime >= 2026-09-13; also the full ledger), eligible n=20, skipped n=307 |

Skip breakdown (rule-wise, at -0.5R):

| skip reason | n |
|---|---|
| BE_Hit==True (rule 1) | 18 |
| no -R trough deep enough (rule 2) | 79 |
| closed before H1_MinHours (rule 3) | 68 |
| missing risk$/duration | 0 |
| total skipped | 307 |

Per-eligible detail:

| ticket | symbol | dir | open | close | hours | H1_MinHours | trough_R | actual_$ | actual_R | CF_-0.5R_$ | delta |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 2380578902 | BTCUSDm | BUY | 2026-09-16 15:00 | 2026-09-16 21:00 | 6.0 | 6.0 | -0.91 | $-15.31 | -0.50 | $-15.31 | $0.00 |
| 2382799949 | ETHUSDm | SELL | 2026-09-16 19:00 | 2026-09-17 02:23 | 7.4 | 6.0 | -0.82 | $-17.79 | -0.50 | $-17.79 | $0.00 |
| 2410956183 | XAGUSDm | BUY | 2026-09-21 15:00 | 2026-09-21 21:14 | 6.2 | 6.0 | -0.76 | $-30.75 | -0.50 | $-30.77 | $-0.02 |
| 2413164386 | EURGBPm | SELL | 2026-09-21 19:00 | 2026-09-22 10:00 | 15.0 | 12.0 | -0.56 | $4.41 | 0.06 | $-39.34 | $-43.75 |
| 2444043644 | ETHUSDm | BUY | 2026-09-25 15:00 | 2026-09-25 21:26 | 6.4 | 6.0 | -1.00 | $-18.06 | -0.50 | $-18.05 | $0.00 |
| 2446444571 | BTCUSDm | SELL | 2026-09-25 19:00 | 2026-09-27 23:02 | 52.0 | 6.0 | -0.59 | $-18.59 | -0.59 | $-15.80 | $2.79 |
| 2469523847 | XAGUSDm | BUY | 2026-09-29 23:00 | 2026-09-30 05:27 | 6.5 | 6.0 | -0.55 | $-24.05 | -0.50 | $-24.05 | $0.00 |
| 2471026196 | XAGUSDm | SELL | 2026-09-30 07:00 | 2026-09-30 15:31 | 8.5 | 6.0 | -0.58 | $-22.90 | -0.49 | $-23.48 | $-0.58 |
| 2483159418 | XAUUSDm | BUY | 2026-10-01 15:00 | 2026-10-01 21:05 | 6.1 | 6.0 | -0.86 | $-38.66 | -0.50 | $-38.66 | $0.00 |
| 2510609666 | BTCUSDm | SELL | 2026-10-06 07:00 | 2026-10-06 13:01 | 6.0 | 6.0 | -0.76 | $-18.13 | -0.50 | $-18.05 | $0.07 |
| 2510609996 | ETHUSDm | SELL | 2026-10-06 07:00 | 2026-10-06 13:10 | 6.2 | 6.0 | -0.64 | $-16.72 | -0.50 | $-16.72 | $0.00 |
| 2562883803 | BTCUSDm | BUY | 2026-10-14 07:00 | 2026-10-14 13:00 | 6.0 | 6.0 | -0.54 | $-19.30 | -0.50 | $-19.30 | $0.00 |
| 2562883862 | ETHUSDm | BUY | 2026-10-14 07:00 | 2026-10-14 13:01 | 6.0 | 6.0 | -0.51 | $-18.05 | -0.50 | $-18.05 | $0.00 |
| 2565569345 | USOILm | BUY | 2026-10-14 15:00 | 2026-10-14 21:01 | 6.0 | 6.0 | -0.98 | $-34.68 | -0.50 | $-34.71 | $-0.03 |
| 2609573978 | USTECm | BUY | 2026-10-21 19:00 | 2026-10-22 01:01 | 6.0 | 6.0 | -0.63 | $-36.58 | -0.50 | $-36.58 | $0.00 |
| 2609574122 | USOILm | SELL | 2026-10-21 19:00 | 2026-10-22 03:02 | 8.1 | 6.0 | -0.77 | $-20.74 | -0.50 | $-20.75 | $-0.01 |
| 2626493624 | AUDNZDm | SELL | 2026-10-23 19:00 | 2026-10-26 00:06 | 53.1 | 12.0 | -0.51 | $-37.51 | -0.51 | $-37.10 | $0.41 |
| 2636863284 | USOILm | BUY | 2026-10-26 19:00 | 2026-10-27 01:01 | 6.0 | 6.0 | -0.92 | $-34.10 | -0.92 | $-18.63 | $15.47 |
| 2638514964 | USTECm | BUY | 2026-10-27 03:00 | 2026-10-27 09:06 | 6.1 | 6.0 | -0.70 | $-35.66 | -0.50 | $-35.66 | $0.00 |
| 2654588950 | XAGUSDm | BUY | 2026-10-28 23:00 | 2026-10-29 05:10 | 6.2 | 6.0 | -0.86 | $-30.15 | -0.50 | $-30.18 | $-0.03 |

## 2. By ExitReason (among eligible)

| ExitReason | n | actual net | CF net | delta |
|---|---|---|---|---|
| BROKER_SL | 15 | $-374.63 | $-374.64 | $-0.01 |
| H1_STRUCT_BREACH | 4 | $-90.10 | $-118.54 | $-28.44 |
| STAGNATION_DECAY | 1 | $-18.59 | $-15.80 | $2.79 |

## 3. By Symbol (eligible only)

| symbol | n | actual $ | CF $ | delta |
|---|---|---|---|---|
| AUDNZDm | 1 | $-37.51 | $-37.10 | $0.41 |
| BTCUSDm | 4 | $-71.33 | $-68.47 | $2.86 |
| ETHUSDm | 4 | $-70.62 | $-70.61 | $0.01 |
| EURGBPm | 1 | $4.41 | $-39.34 | $-43.75 |
| USOILm | 3 | $-89.52 | $-74.09 | $15.43 |
| USTECm | 2 | $-72.24 | $-72.24 | $0.00 |
| XAGUSDm | 4 | $-107.85 | $-108.48 | $-0.63 |
| XAUUSDm | 1 | $-38.66 | $-38.66 | $0.00 |

## 4. By VolGroup (eligible only)

| VolGroup | n | actual $ | CF $ | delta |
|---|---|---|---|---|
| HIGH | 18 | $-450.22 | $-432.54 | $17.68 |
| LOW | 2 | $-33.10 | $-76.44 | $-43.34 |

## 5. Sensitivity (same rule, alternate MAE thresholds)

| threshold | eligible n | actual net | CF net | delta |
|---|---|---|---|---|
| -0.4R | 34 | $-722.71 | $-666.35 | **$56.36** |
| -0.5R | 20 | $-483.32 | $-508.97 | **$-25.66** |
| -0.6R | 13 | $-347.33 | $-398.24 | **$-50.91** |

## 6. Interaction with winners (sanity)

- CF rule applies to `BE_Hit==True` trades: **0** (must be 0 by rule 1).
- Net of all `BE_Hit==True` trades, unchanged by the counterfactual: **$5,476.77** on n=160 (sanity: CF only rewrites BE=False rows).
- BE=False population for scale: n=167, actual net $-4,898.89.

## 7. Week stability (post-gate)

| week (ISO) | n | actual net | CF net | sign flip? |
|---|---|---|---|---|
| 37/2026 | 1 | $-9.12 | $-9.12 | no |
| 38/2026 | 44 | $-283.22 | $-283.22 | no |
| 39/2026 | 52 | $39.85 | $-1.13 | YES |
| 40/2026 | 56 | $-353.39 | $-353.96 | no |
| 41/2026 | 42 | $459.80 | $459.88 | no |
| 42/2026 | 42 | $441.27 | $441.24 | no |
| 43/2026 | 36 | $-358.34 | $-358.35 | no |
| 44/2026 | 29 | $434.95 | $450.81 | no |
| 45/2026 | 25 | $206.08 | $206.08 | no |

Weeks whose sign flips under CF: **1** of 9.

## Verdict (against pre-registered rules)

Key structural note discovered by the reconcile: ledger `BROKER_SL` eligible rows close at exactly -0.50R, i.e. the exchange stop sits AT the flatten level - for those rows the counterfactual close is the same event as the actual close (delta ~ 0 by construction, subject to round-off). The rule only bites on rows that ultimately realized worse (H1_STRUCT_BREACH / STAGNATION_DECAY drift) or better (late scrape rescue) than -0.5R.

Post-gate eligible delta at -0.5R: **$-25.66** on n=20; sensitivity deltas: -0.4R $56.36 (n=34), -0.6R $-50.91 (n=13); same sign across thresholds: **NO**. V3 symbol test is MOOT (total delta is not a gain); largest positive contributor among symbols: USOILm $15.43 = 82% of the summed positive symbol-deltas ($18.71) - no one-symbol tax pattern. 

**Verdict: V2 branch: delta is negative/inconsistent or fails the pre-committed bar -> Do NOT propose live early-flatten. The observed help depends on a threshold or symbol mix rather than a stable rule; any residual benefit is already captured by the existing stop placement.**

### Implications for the competition (one paragraph)

For the competition the reading is: **stay on the freeze**. The counterfactual ('hope dies -> flatten at -0.5R once H1_min hours have passed') is worth only $-25.66 on the eligible set (20 of 327 post-gate trades) because the ledger's BROKER_SL trades already dead-stop at -0.50R - the flatten level IS the existing stop level, so the rule mostly re-times an existing cut instead of improving the losing tail. Sensitivity confirms it: -0.6R is $-50.91 (loosening hurts), and the weekly sign flips only 1 of 9 weeks - the one flip (week 39, $39.85 -> $-1.13) is the EURGBPm rescue trade the rule would have killed, i.e. the rule's cost is destroying late scrape recoveries. The honest loss-tail lever, if evidence later justifies it, is a manage-side design freeze around exact -0.5R-stop geometry and slippage - not the live 'hope dies' rule, and not entry-side changes. Neither this study nor any delta number authorizes a live deploy change.

Probe caveats (kept explicit): the counterfactual assumes a clean -0.5R fill at the first qualifying touch via R-space math (no intrabar path or spread/slippage model); `TimeToMAE_0_5_Hours` is populated on only 10 rows, so T is inferred from `MAE_Trough_R` + the hours rule rather than a timestamped path; crypto-swap-free flatten fills across weekends would likely be worse than modeled.

*Read-only regenerator: `research/early_flatten_cf.py` (no live import, no strategy/config/execution edits; CAB repo untouched).*
